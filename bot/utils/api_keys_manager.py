"""API Keys Manager - RapidAPI keylarni boshqarish."""
import json
import logging
import os
from pathlib import Path
from typing import Optional, List, Dict
from datetime import datetime

logger = logging.getLogger(__name__)


class APIKeysManager:

    def get_rapidapi_username(self) -> Optional[str]:
        """Get RapidAPI username for whitelisting MP3 downloads."""
        username = os.getenv("RAPIDAPI_USERNAME", "")
        if not username:
            logger.warning("⚠️ RAPIDAPI_USERNAME not set in environment")
        else:
            logger.info(f"✅ Using RapidAPI username: {username}")
        return username

    def __init__(self, config_file: str = "api_keys.json"):
        """
        Initialize API keys manager.

        Args:
            config_file: JSON file path for storing keys
        """
        from bot.config.settings import settings
        self.config_path = settings.BASE_DIR / config_file
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        """Create config file if not exists."""
        if not self.config_path.exists():
            default_data = {
                "youtube_music": {
                    "keys": [],
                    "active_index": 0
                },
                "social_media": {
                    "keys": [],
                    "active_index": 0
                }
            }
            self._save_data(default_data)
            logger.info(f"✅ Created API keys config: {self.config_path}")

    def _load_data(self) -> Dict:
        """Load data from JSON file."""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading API keys: {e}")
            return {
                "youtube_music": {"keys": [], "active_index": 0},
                "social_media": {"keys": [], "active_index": 0}
            }

    def _save_data(self, data: Dict):
        """Save data to JSON file."""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Error saving API keys: {e}")

    def add_key(self, service: str, api_key: str, name: str = "") -> bool:
        """
        Add new API key.

        Args:
            service: 'youtube_music' or 'social_media'
            api_key: RapidAPI key
            name: Optional name/description for key

        Returns:
            True if added successfully
        """
        if service not in ["youtube_music", "social_media"]:
            logger.error(f"Invalid service: {service}")
            return False

        data = self._load_data()

        # Check if key already exists
        for key_info in data[service]["keys"]:
            if key_info["key"] == api_key:
                logger.warning(f"Key already exists for {service}")
                return False

        # Add new key
        key_entry = {
            "key": api_key,
            "name": name or f"Key {len(data[service]['keys']) + 1}",
            "added_date": datetime.now().isoformat(),
            "usage_count": 0,
            "status": "active"  # active/disabled
        }

        data[service]["keys"].append(key_entry)
        self._save_data(data)

        logger.info(f"✅ Added API key for {service}: {name}")
        return True

    def remove_key(self, service: str, index: int) -> bool:
        """
        Remove API key by index.

        Args:
            service: 'youtube_music' or 'social_media'
            index: Index of key to remove (0-based)

        Returns:
            True if removed successfully
        """
        if service not in ["youtube_music", "social_media"]:
            return False

        data = self._load_data()

        if 0 <= index < len(data[service]["keys"]):
            removed = data[service]["keys"].pop(index)
            # Reset active index if needed
            if data[service]["active_index"] >= len(data[service]["keys"]):
                data[service]["active_index"] = max(0, len(data[service]["keys"]) - 1)

            self._save_data(data)
            logger.info(f"✅ Removed API key: {removed['name']}")
            return True

        return False

    def get_active_key(self, service: str) -> Optional[str]:
        """
        Get currently active API key for service.

        Args:
            service: 'youtube_music' or 'social_media'

        Returns:
            Active API key or None
        """
        if service not in ["youtube_music", "social_media"]:
            return None

        data = self._load_data()

        keys = data[service]["keys"]
        active_index = data[service]["active_index"]

        # Find first active key
        for i in range(len(keys)):
            idx = (active_index + i) % len(keys)
            key_info = keys[idx]

            if key_info["status"] == "active":
                # Update usage count
                key_info["usage_count"] += 1
                data[service]["active_index"] = idx
                self._save_data(data)

                return key_info["key"]

        return None

    def get_all_keys(self, service: str) -> List[Dict]:
        """
        Get all API keys for service.

        Args:
            service: 'youtube_music' or 'social_media'

        Returns:
            List of key info dictionaries
        """
        if service not in ["youtube_music", "social_media"]:
            return []

        data = self._load_data()
        return data[service]["keys"]

    def set_active_key(self, service: str, index: int) -> bool:
        """
        Set active API key by index.

        Args:
            service: 'youtube_music' or 'social_media'
            index: Index of key to activate

        Returns:
            True if set successfully
        """
        if service not in ["youtube_music", "social_media"]:
            return False

        data = self._load_data()

        if 0 <= index < len(data[service]["keys"]):
            data[service]["active_index"] = index
            self._save_data(data)
            logger.info(f"✅ Set active key for {service}: index {index}")
            return True

        return False

    def toggle_key_status(self, service: str, index: int) -> bool:
        """
        Enable/disable API key.

        Args:
            service: 'youtube_music' or 'social_media'
            index: Index of key to toggle

        Returns:
            True if toggled successfully
        """
        if service not in ["youtube_music", "social_media"]:
            return False

        data = self._load_data()

        if 0 <= index < len(data[service]["keys"]):
            key_info = data[service]["keys"][index]
            key_info["status"] = "disabled" if key_info["status"] == "active" else "active"
            self._save_data(data)
            logger.info(f"✅ Toggled key status: {key_info['name']} -> {key_info['status']}")
            return True

        return False

    def rotate_to_next_key(self, service: str) -> Optional[str]:
        """
        Rotate to next available key (useful when current key hits limit).

        Args:
            service: 'youtube_music' or 'social_media'

        Returns:
            Next API key or None
        """
        if service not in ["youtube_music", "social_media"]:
            return None

        data = self._load_data()
        keys = data[service]["keys"]
        current_index = data[service]["active_index"]

        # Try next keys
        for i in range(1, len(keys)):
            next_index = (current_index + i) % len(keys)
            key_info = keys[next_index]

            if key_info["status"] == "active":
                data[service]["active_index"] = next_index
                self._save_data(data)
                logger.info(f"🔄 Rotated to next key: {key_info['name']}")
                return key_info["key"]

        logger.warning(f"⚠️ No available keys for {service}")
        return None


# Global instance
api_keys_manager = APIKeysManager()
