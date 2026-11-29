"""Glossary and Terminology Manager.
Manages:
- Common RPG/Galgame menu terms (direct injection).
- MTool sub-word neutralization (prevents destructive word corruption).
- Game-specific character profiles and glossary terms.
"""

import os
import json
from typing import Dict, Set, List, Optional, Any

class GlossaryManager:
    def __init__(
        self,
        common_menu_file: Optional[str] = None,
        neutralize_file: Optional[str] = None,
        custom_glossary_file: Optional[str] = None
    ):
        self.menu_terms: Dict[str, str] = {}
        self.neutralize_words: Set[str] = set()
        self.character_profiles: List[Dict[str, Any]] = []
        self.game_terms: Dict[str, str] = {}
        self.custom_fixes: Dict[str, str] = {}
        self.game_title: Optional[str] = None
        self.game_synopsis: Optional[str] = None

        if common_menu_file and os.path.exists(common_menu_file):
            self.load_menu_terms(common_menu_file)

        if neutralize_file and os.path.exists(neutralize_file):
            self.load_neutralize_words(neutralize_file)

        if custom_glossary_file and os.path.exists(custom_glossary_file):
            self.load_custom_glossary(custom_glossary_file)

    def load_menu_terms(self, filepath: str):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    self.menu_terms.update(data)
        except Exception as e:
            print(f"[Warning] Failed to load menu terms from {filepath}: {e}")

    def load_neutralize_words(self, filepath: str):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    self.neutralize_words.update(data)
        except Exception as e:
            print(f"[Warning] Failed to load neutralize words from {filepath}: {e}")

    def load_custom_glossary(self, filepath: str):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    self.game_title = data.get("game_title")
                    self.game_synopsis = data.get("synopsis")
                    self.character_profiles = data.get("characters", [])
                    self.game_terms = data.get("terms", {})
                    self.custom_fixes = data.get("custom_fixes", {})
        except Exception as e:
            print(f"[Warning] Failed to load custom glossary from {filepath}: {e}")

    def get_all_explicit_fixes(self) -> Dict[str, str]:
        """Combines common menu terms and custom fixes."""
        combined = {}
        combined.update(self.menu_terms)
        combined.update(self.custom_fixes)
        return combined

    def is_neutralized(self, text: str) -> bool:
        """Checks if a short word must remain untranslated to prevent MTool regex collision."""
        return text.strip().lower() in self.neutralize_words
