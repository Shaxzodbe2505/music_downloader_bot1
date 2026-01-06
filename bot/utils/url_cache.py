# bot/utils/url_cache.py
"""URL caching utility for shortening callback data."""
import hashlib
from typing import Optional


class URLCache:
    """In-memory cache for storing URLs with short IDs."""
    
    def __init__(self):
        self._cache: dict[str, str] = {}
    
    def store(self, url: str) -> str:
        """
        Store URL and return a short ID.
        
        Args:
            url: The URL to store
            
        Returns:
            Short ID (first 8 chars of MD5 hash)
        """
        # Use MD5 hash for consistent short IDs
        url_id = hashlib.md5(url.encode()).hexdigest()[:8]
        self._cache[url_id] = url
        return url_id
    
    def get(self, url_id: str) -> Optional[str]:
        """
        Retrieve URL by its short ID.
        
        Args:
            url_id: The short ID
            
        Returns:
            The original URL or None if not found
        """
        return self._cache.get(url_id)
    
    def clear(self):
        """Clear all cached URLs."""
        self._cache.clear()


# Global instance
url_cache = URLCache()
