"""Robust HTTP client for OpenAI-compatible LLM APIs (DeepSeek, etc.).
Features:
- Pure Python standard library (no pip dependencies required).
- Global socket timeout protection against connection hangs.
- Built-in JSON repair with regex fallback for broken quotes.
- Exponential backoff retry on network errors and rate limits.
"""

import json
import time
import socket
import re
import urllib.request
import urllib.error
from typing import Dict, Any, Optional

class APIClient:
    def __init__(
        self,
        api_key: str,
        api_url: str = "https://api.deepseek.com/chat/completions",
        model: str = "deepseek-chat",
        temperature: float = 0.3,
        timeout: int = 30,
        max_retries: int = 5
    ):
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.timeout = timeout
        self.max_retries = max_retries

        # Auto-normalize OpenAI-compatible API URLs
        url = api_url.strip().rstrip("/")
        if not url.endswith("/chat/completions"):
            if url.endswith("/v1"):
                url = f"{url}/chat/completions"
            elif "/v1/" not in url and not url.endswith("/v1"):
                if "deepseek.com" in url:
                    url = f"{url}/chat/completions"
                else:
                    url = f"{url}/v1/chat/completions"
            else:
                url = f"{url}/chat/completions"
        self.api_url = url

        # Ensure socket timeout globally
        socket.setdefaulttimeout(timeout)

    @staticmethod
    def parse_json_safely(content: str) -> Dict[str, str]:
        """Safely parses JSON responses from LLM, with fallback regex repair for unescaped quotes."""
        if not content:
            return {}

        text = content.strip()
        # Strip markdown fences if present
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*\n", "", text, flags=re.I)
            text = re.sub(r"\n\s*```$", "", text)
        text = text.strip()

        # 1. Direct standard parse
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return {str(k): str(v) for k, v in parsed.items()}
        except Exception:
            pass

        # 2. Regex fallback for unescaped inner quotes
        matches = re.findall(r'"(\d+)"\s*:\s*"(.*?)"(?=\s*[,}\n])', text, re.DOTALL)
        if matches:
            res = {}
            for k, v in matches:
                try:
                    res[k] = json.loads(f'"{v}"')
                except Exception:
                    # Clean escaped quotes manually
                    cleaned_val = v.replace('\\"', '"').replace('\\n', '\n')
                    res[k] = cleaned_val
            return res

        return {}

    def chat_completion_json(self, system_prompt: str, user_prompt: str) -> Dict[str, str]:
        """Sends a translation batch request and returns the parsed JSON dictionary."""
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "response_format": {"type": "json_object"},
            "temperature": self.temperature
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        data_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(self.api_url, data=data_bytes, headers=headers)

        for attempt in range(self.max_retries):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    raw_body = resp.read().decode("utf-8")
                    res_data = json.loads(raw_body)
                    choices = res_data.get("choices", [])
                    if not choices:
                        print(f"\n[Warning] API returned no choices in response: {raw_body[:200]}", flush=True)
                        return {}
                    content = choices[0].get("message", {}).get("content", "")
                    parsed = self.parse_json_safely(content)
                    if parsed:
                        return parsed
                    else:
                        print(f"\n[Warning] Failed to parse JSON from LLM output: {content[:150]}...", flush=True)
            except urllib.error.HTTPError as e:
                err_body = ""
                try:
                    err_body = e.read().decode("utf-8", errors="ignore")
                    err_json = json.loads(err_body)
                    err_detail = err_json.get("message") or err_json.get("error", {}).get("message") or err_body
                except Exception:
                    err_detail = err_body or str(e)

                # Client-side fatal errors (400, 401, 403, 404): Retrying will never succeed!
                if e.code in (400, 401, 403, 404):
                    print(
                        f"\n[API Fatal Error {e.code}] {err_detail}\n"
                        f"  -> Target URL: {self.api_url}\n"
                        f"  -> Model: {self.model}\n"
                        f"  -> Please verify your .env configuration (API_KEY, API_URL, MODEL_NAME).",
                        flush=True
                    )
                    return {}

                # 429 Too Many Requests or 5xx Server Error: wait and retry
                wait_time = 2 * (attempt + 1)
                if e.code == 429:
                    wait_time = max(wait_time, 5)
                    print(f"\n[Warning] Rate limit (429) hit: attempt {attempt + 1}/{self.max_retries}. Backing off {wait_time}s...", flush=True)
                else:
                    print(f"\n[Warning] Server error ({e.code}): attempt {attempt + 1}/{self.max_retries}. Retrying in {wait_time}s... Detail: {err_detail[:120]}", flush=True)

                time.sleep(wait_time)
            except Exception as e:
                wait_time = 1 + attempt * 1.5
                print(f"\n[Warning] Network error ({type(e).__name__}: {e}) on attempt {attempt + 1}/{self.max_retries}. Retrying in {wait_time:.1f}s...", flush=True)
                time.sleep(wait_time)

        print(f"\n[Error] Batch request failed after {self.max_retries} attempts.", flush=True)
        return {}
