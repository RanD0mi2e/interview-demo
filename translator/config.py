"""Configuration manager for the Galgame & RPG Translator toolkit.
Supports loading settings from .env file, environment variables, or CLI parameters.
Zero external dependency required for environment loading.
"""

import os
import sys
from dataclasses import dataclass, field
from typing import Optional, Dict, Any

def load_dotenv_simple(env_path: str = ".env") -> Dict[str, str]:
    """Lightweight .env reader without requiring python-dotenv."""
    env_vars = {}
    if not os.path.exists(env_path):
        return env_vars
    try:
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip("'\"")
                env_vars[k] = v
                if k not in os.environ:
                    os.environ[k] = v
    except Exception:
        pass
    return env_vars


@dataclass
class TranslatorConfig:
    # API Settings
    api_key: str = field(default_factory=lambda: os.getenv("DEEPSEEK_API_KEY", os.getenv("OPENAI_API_KEY", "sk-cc0db957c9604c379cb20a1dbf114007")))
    api_url: str = field(default_factory=lambda: os.getenv("API_URL", "https://api.deepseek.com/chat/completions"))
    model: str = field(default_factory=lambda: os.getenv("MODEL_NAME", "deepseek-chat"))
    temperature: float = 0.3
    request_timeout: int = 30
    max_retries: int = 5

    # Concurrency & Batching
    batch_size: int = 25
    max_workers: int = 8
    cache_dirty_threshold: int = 100

    # Paths
    base_dir: str = field(default_factory=lambda: os.path.dirname(os.path.abspath(__file__)))
    dicts_dir: str = ""
    common_menu_file: str = ""
    neutralize_file: str = ""

    def __post_init__(self):
        if not self.dicts_dir:
            self.dicts_dir = os.path.join(self.base_dir, "dicts")
        if not self.common_menu_file:
            self.common_menu_file = os.path.join(self.dicts_dir, "common_menu_terms.json")
        if not self.neutralize_file:
            self.neutralize_file = os.path.join(self.dicts_dir, "neutralize_words.json")

    @classmethod
    def from_env(cls, env_file: Optional[str] = None) -> "TranslatorConfig":
        if env_file and os.path.exists(env_file):
            load_dotenv_simple(env_file)
        else:
            # Check default .env in current directory or translator root
            load_dotenv_simple(".env")
            current_script_env = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
            if os.path.exists(current_script_env):
                load_dotenv_simple(current_script_env)
        return cls()
