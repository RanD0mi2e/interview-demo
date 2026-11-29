"""Thread-safe persistent cache manager.
Ensures translation progress is saved continuously, supporting interruption
and resumption without wasting tokens or re-translating existing entries.
"""

import os
import json
import threading
from typing import Dict, Optional

class CacheManager:
    def __init__(self, cache_file_path: str, dirty_threshold: int = 100):
        self.cache_file_path = cache_file_path
        self.dirty_threshold = dirty_threshold
        self.cache: Dict[str, str] = {}
        self.lock = threading.Lock()
        self.dirty_count = 0

        self.load()

    def load(self):
        """Loads existing cache from disk if available."""
        with self.lock:
            if os.path.exists(self.cache_file_path):
                try:
                    with open(self.cache_file_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        if isinstance(data, dict):
                            self.cache = data
                except Exception as e:
                    print(f"[Warning] Could not read cache {self.cache_file_path}: {e}")

    def get(self, key: str) -> Optional[str]:
        with self.lock:
            return self.cache.get(key)

    def contains(self, key: str) -> bool:
        with self.lock:
            return key in self.cache and self.cache[key] != ""

    def put(self, key: str, value: str):
        with self.lock:
            self.cache[key] = value
            self.dirty_count += 1
            if self.dirty_count >= self.dirty_threshold:
                self._save_unlocked()

    def put_batch(self, batch_dict: Dict[str, str]):
        with self.lock:
            for k, v in batch_dict.items():
                self.cache[k] = v
            self.dirty_count += len(batch_dict)
            if self.dirty_count >= self.dirty_threshold:
                self._save_unlocked()

    def save(self):
        """Forces an immediate save to disk."""
        with self.lock:
            self._save_unlocked()

    def _save_unlocked(self):
        """Internal save method without lock acquisition."""
        try:
            cache_dir = os.path.dirname(self.cache_file_path)
            if cache_dir and not os.path.exists(cache_dir):
                os.makedirs(cache_dir, exist_ok=True)

            temp_path = self.cache_file_path + ".tmp"
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(self.cache, f, ensure_ascii=False, indent=2)

            if os.path.exists(self.cache_file_path):
                os.replace(temp_path, self.cache_file_path)
            else:
                os.rename(temp_path, self.cache_file_path)

            self.dirty_count = 0
        except Exception as e:
            print(f"[Warning] Failed to write cache to {self.cache_file_path}: {e}")

    def __len__(self):
        with self.lock:
            return len(self.cache)
