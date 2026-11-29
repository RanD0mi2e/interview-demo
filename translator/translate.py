"""Main Translation Runner & CLI Entrypoint for Galgame & RPG Localization.
Supports both command-line execution and programmatic usage.

Usage Example:
    python translate.py -i "F:/games/MyGame/ManualTransFile.json" --model deepseek-chat
"""

import sys
import os
import json
import time
import argparse
import threading
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
from typing import Optional, List, Dict, Any

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Add parent directory to path to enable running as script
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from config import TranslatorConfig
from prompts import build_system_prompt, build_user_prompt
from core.api_client import APIClient
from core.text_filter import EngineFilter
from core.text_formatter import TextFormatter
from core.glossary_manager import GlossaryManager
from core.cache_manager import CacheManager


class GameTranslator:
    def __init__(self, config: Optional[TranslatorConfig] = None, custom_glossary_file: Optional[str] = None):
        self.config = config or TranslatorConfig.from_env()

        # Initialize core components
        self.glossary = GlossaryManager(
            common_menu_file=self.config.common_menu_file,
            neutralize_file=self.config.neutralize_file,
            custom_glossary_file=custom_glossary_file
        )

        self.client = APIClient(
            api_key=self.config.api_key,
            api_url=self.config.api_url,
            model=self.config.model,
            temperature=self.config.temperature,
            timeout=self.config.request_timeout,
            max_retries=self.config.max_retries
        )

    def translate_file(
        self,
        input_file: str,
        output_file: Optional[str] = None,
        cache_file: Optional[str] = None,
        create_backup: bool = True,
        game_title: Optional[str] = None,
        game_synopsis: Optional[str] = None
    ) -> bool:
        if not os.path.exists(input_file):
            print(f"[Error] Input file not found: {input_file}", flush=True)
            return False

        file_dir = os.path.dirname(os.path.abspath(input_file))
        output_file = output_file or input_file
        backup_file = input_file + ".bak"
        cache_file = cache_file or os.path.join(file_dir, "trans_cache.json")
        ds_backup_output = os.path.join(file_dir, "ManualTransFile_deepseek.json")

        # 1. Read input JSON
        print(f"[*] Reading source file: {input_file}...", flush=True)
        with open(input_file, "r", encoding="utf-8", errors="ignore") as f:
            data = json.load(f)

        total_keys = len(data)
        print(f"[*] Total entries in source dictionary: {total_keys}", flush=True)

        # 2. Create original backup if not present
        if create_backup and not os.path.exists(backup_file):
            print(f"[*] Creating original backup at: {backup_file}...", flush=True)
            with open(backup_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
            print("[+] Backup created successfully.", flush=True)

        # 3. Initialize Cache
        cache_mgr = CacheManager(cache_file, dirty_threshold=self.config.cache_dirty_threshold)
        print(f"[*] Active cache file: {cache_file} ({len(cache_mgr)} existing cached entries)", flush=True)

        # 4. Inject explicit fixes into cache
        explicit_fixes = self.glossary.get_all_explicit_fixes()
        for k, v in explicit_fixes.items():
            cache_mgr.put(k, v)

        # 5. Inject neutralized short words into cache
        for word in self.glossary.neutralize_words:
            cache_mgr.put(word, word)

        # 6. Build customized system prompt
        title = game_title or self.glossary.game_title
        synopsis = game_synopsis or self.glossary.game_synopsis
        system_prompt = build_system_prompt(
            game_title=title,
            game_synopsis=synopsis,
            characters=self.glossary.character_profiles,
            terms=self.glossary.game_terms
        )

        # 7. Classify items
        to_translate = []
        protected_count = 0

        for key in data.keys():
            if key in explicit_fixes or self.glossary.is_neutralized(key):
                continue
            is_prot, reason = EngineFilter.is_protected(key)
            if is_prot:
                protected_count += 1
            elif cache_mgr.contains(key) and cache_mgr.get(key) != key:
                # Already translated in cache
                continue
            else:
                to_translate.append(key)

        print(f"[*] Protected engine/shader/symbol items: {protected_count}", flush=True)
        print(f"[*] Pre-cached / Fixed items: {len(cache_mgr)}", flush=True)
        print(f"[*] Items requiring LLM translation: {len(to_translate)}", flush=True)

        # 8. Batch processing
        batch_size = self.config.batch_size
        batches = [to_translate[i:i + batch_size] for i in range(0, len(to_translate), batch_size)]
        total_batches = len(batches)
        total_items = len(to_translate)
        print(f"[*] Total batches: {total_batches} (Batch size: {batch_size}, Concurrency: {self.config.max_workers} threads)", flush=True)

        processed_count = 0
        start_time = time.time()
        stop_event = threading.Event()

        def process_batch(batch: List[str]):
            nonlocal processed_count
            if stop_event.is_set():
                return

            batch_dict = {str(i): text for i, text in enumerate(batch)}
            user_prompt = build_user_prompt(batch_dict)
            parsed = self.client.chat_completion_json(system_prompt, user_prompt)

            if stop_event.is_set():
                return

            # Retry missing keys in the batch
            missing = [i for i in range(len(batch)) if str(i) not in parsed or not parsed[str(i)]]
            if missing and not stop_event.is_set():
                missing_dict = {str(i): batch[i] for i in missing}
                retry_user_prompt = build_user_prompt(missing_dict)
                retry_parsed = self.client.chat_completion_json(system_prompt, retry_user_prompt)
                parsed.update(retry_parsed)

            if stop_event.is_set():
                return

            # Format and save to cache
            batch_results = {}
            for i, orig_text in enumerate(batch):
                idx_str = str(i)
                if idx_str in parsed and parsed[idx_str]:
                    trans = TextFormatter.align_and_format(orig_text, parsed[idx_str])
                    batch_results[orig_text] = trans

            if not batch_results:
                print(f"\n[Warning] Batch of {len(batch)} items produced 0 translations (check API logs above).", flush=True)
            else:
                cache_mgr.put_batch(batch_results)

            processed_count += len(batch)

            if total_items > 0 and (processed_count % 200 < batch_size or processed_count >= total_items):
                elapsed = time.time() - start_time
                speed = processed_count / elapsed if elapsed > 0 else 0
                pct = processed_count / total_items * 100
                rem_items = max(0, total_items - processed_count)
                eta = rem_items / speed if speed > 0 else 0
                print(f"[{pct:5.1f}%] {processed_count}/{total_items} items ({speed:.1f} it/s, elapsed: {elapsed:.1f}s, ETA: {eta:.0f}s)", flush=True)

        if batches:
            print(f"[*] Initiating translation with {self.config.model}...", flush=True)
            executor = ThreadPoolExecutor(max_workers=self.config.max_workers)
            futures = [executor.submit(process_batch, b) for b in batches]

            try:
                # Periodic wait loop allows Windows to dispatch SIGINT (Ctrl+C) instantaneously
                while futures:
                    if stop_event.is_set():
                        break
                    done, not_done = concurrent.futures.wait(
                        futures, timeout=0.5, return_when=concurrent.futures.FIRST_COMPLETED
                    )
                    for f in done:
                        f.result()
                    futures = list(not_done)
            except KeyboardInterrupt:
                print("\n\n[!] 检测到 Ctrl + C 中断信号，正在安全落盘并立即退出...", flush=True)
                stop_event.set()
                for f in futures:
                    f.cancel()
                try:
                    executor.shutdown(wait=False, cancel_futures=True)
                except TypeError:
                    executor.shutdown(wait=False)
                cache_mgr.save()
                print(f"[+] 当前所有已翻译进度已成功保存至磁盘: {cache_file}", flush=True)
                print("[*] 进程已完全退出。下次执行同一命令将自动从断点处继续，绝无进度损失。", flush=True)
                os._exit(0)
            finally:
                cache_mgr.save()

            print(f"[+] All batches processed in {time.time() - start_time:.1f}s.", flush=True)

        # 9. Assemble final dictionary
        print("[*] Assembling final output dictionary...", flush=True)
        final_output = {}
        for k in data.keys():
            if k in explicit_fixes:
                final_output[k] = explicit_fixes[k]
            elif self.glossary.is_neutralized(k):
                final_output[k] = k
            elif EngineFilter.is_protected(k)[0]:
                final_output[k] = k
            elif cache_mgr.contains(k):
                final_output[k] = cache_mgr.get(k)
            else:
                final_output[k] = k

        # 10. Write output files
        print(f"[*] Writing translated result to: {output_file}...", flush=True)
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(final_output, f, ensure_ascii=False, indent=4)

        if ds_backup_output != output_file:
            print(f"[*] Writing backup copy to: {ds_backup_output}...", flush=True)
            with open(ds_backup_output, "w", encoding="utf-8") as f:
                json.dump(final_output, f, ensure_ascii=False, indent=4)

        translated_count = sum(1 for k, v in final_output.items() if k != v)
        print(f"[+] Translation finished! Total keys: {total_keys}, Translated: {translated_count}", flush=True)
        return True


def parse_args():
    parser = argparse.ArgumentParser(
        description="Galgame & Adult RPG LLM Translator (DLsite / MTool / RPG Maker / Wolf RPG)"
    )
    parser.add_argument("-i", "--input", required=True, help="Path to input ManualTransFile.json")
    parser.add_argument("-o", "--output", help="Path to output JSON file (default: overwrite input)")
    parser.add_argument("-k", "--api-key", help="API Key for LLM (DeepSeek / OpenAI compatible)")
    parser.add_argument("-u", "--api-url", help="API endpoint URL (default: https://api.deepseek.com/chat/completions)")
    parser.add_argument("-m", "--model", help="Model name (default: deepseek-chat)")
    parser.add_argument("-g", "--glossary", help="Path to custom game glossary JSON file")
    parser.add_argument("-w", "--workers", type=int, help="Number of concurrent worker threads (default: 8)")
    parser.add_argument("-b", "--batch-size", type=int, help="Batch size per request (default: 25)")
    parser.add_argument("--game-title", help="Title of the game (injected into prompt)")
    parser.add_argument("--game-synopsis", help="Synopsis/worldview of the game (injected into prompt)")
    parser.add_argument("--no-backup", action="store_true", help="Do not create .bak backup file")
    return parser.parse_args()


def main():
    try:
        args = parse_args()
        config = TranslatorConfig.from_env()

        if args.api_key:
            config.api_key = args.api_key
        if args.api_url:
            config.api_url = args.api_url
        if args.model:
            config.model = args.model
        if args.workers:
            config.max_workers = args.workers
        if args.batch_size:
            config.batch_size = args.batch_size

        translator = GameTranslator(config=config, custom_glossary_file=args.glossary)
        success = translator.translate_file(
            input_file=args.input,
            output_file=args.output,
            create_backup=not args.no_backup,
            game_title=args.game_title,
            game_synopsis=args.game_synopsis
        )

        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n[!] 进程被用户中断退出。", flush=True)
        os._exit(0)


if __name__ == "__main__":
    main()
