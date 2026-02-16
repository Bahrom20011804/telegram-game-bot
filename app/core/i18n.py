"""Internationalization system for multi-language support."""

import json
import logging
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)


class I18n:
    """i18n manager for loading and retrieving translations."""

    def __init__(self, locales_dir: str = "app/core/locales"):
        """Initialize i18n with locales directory."""
        self.locales_dir = Path(locales_dir)
        self.translations: Dict[str, Dict[str, Any]] = {}
        self.default_lang = "uz"
        self.supported_langs = ["uz", "ru", "en"]
        self._load_locales()

    def _load_locales(self):
        """Load all locale files."""
        for lang in self.supported_langs:
            locale_file = self.locales_dir / f"{lang}.json"
            if locale_file.exists():
                try:
                    with open(locale_file, "r", encoding="utf-8") as f:
                        self.translations[lang] = json.load(f)
                    logger.info(f"Loaded locale: {lang}")
                except Exception as e:
                    logger.error(f"Failed to load locale {lang}: {e}")
            else:
                logger.warning(f"Locale file not found: {locale_file}")

    def get(self, key: str, lang: str = "uz", **kwargs) -> str:
        """
        Get translation by key with optional formatting.
        
        Args:
            key: Translation key (e.g., "core.start.welcome")
            lang: Language code (uz/ru/en)
            **kwargs: Format arguments for the translation string
        
        Returns:
            Translated and formatted string
        """
        if lang not in self.supported_langs:
            lang = self.default_lang

        # Get nested value from dict using dot notation
        keys = key.split(".")
        value = self.translations.get(lang, {})
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                break
        
        # Fallback to default language if not found
        if value is None and lang != self.default_lang:
            value = self.translations.get(self.default_lang, {})
            for k in keys:
                if isinstance(value, dict):
                    value = value.get(k)
                else:
                    break
        
        # If still not found, return the key itself
        if value is None or not isinstance(value, str):
            logger.warning(f"Translation not found: {key} ({lang})")
            return key
        
        # Format with kwargs if provided
        try:
            return value.format(**kwargs)
        except KeyError as e:
            logger.warning(f"Missing format key in translation {key}: {e}")
            return value


# Global i18n instance
i18n = I18n()
