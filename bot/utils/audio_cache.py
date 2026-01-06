# bot/utils/audio_cache.py
"""Audio file cache - avval yuklangan musiqalarni saqlash."""
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class AudioCache:
    """Cache audio file_id from Telegram for faster re-sending."""
    
    def __init__(self):
        # URL -> Telegram file_id mapping
        self._cache: dict[str, str] = {}
    
    def get(self, url: str) -> Optional[str]:
        """
        Get cached Telegram file_id for URL.
        
        Args:
            url: Media URL
            
        Returns:
            Telegram file_id or None if not cached
        """
        return self._cache.get(url)
    
    def store(self, url: str, file_id: str):
        """
        Store Telegram file_id for URL.
        
        Args:
            url: Media URL
            file_id: Telegram file_id
        """
        self._cache[url] = file_id
        logger.info(f"Cached audio for URL: {url[:50]}...")
    
    def clear(self):
        """Clear all cached entries."""
        self._cache.clear()


# Global instance
audio_cache = AudioCache()
