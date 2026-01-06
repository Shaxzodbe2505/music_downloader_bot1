# bot/services/extractor.py
"""Media extraction service using yt-dlp."""
import asyncio
import logging
from typing import Dict, Optional
import yt_dlp
from bot.config.settings import settings

logger = logging.getLogger(__name__)


class MediaExtractor:
    """Extract media information without downloading."""

    def __init__(self):
        self.opts = {
            'quiet': True,
            'no_warnings': True,
            'socket_timeout': 10,  # Reduce timeout for faster search
            'extract_flat': 'in_playlist',  # Faster extraction
            'skip_download': True,
            'no_check_certificates': True,
        }

    async def extract_info(self, url: str) -> Optional[Dict]:
        """
        Extract information from URL without downloading.

        Args:
            url: Media URL to extract info from

        Returns:
            Dictionary with media information or None if failed
        """
        loop = asyncio.get_event_loop()

        try:
            with yt_dlp.YoutubeDL(self.opts) as ydl:
                info = await loop.run_in_executor(
                    None,
                    lambda: ydl.extract_info(url, download=False)
                )

                if not info:
                    return None

                return {
                    "title": info.get("title", "Unknown"),
                    "duration": info.get("duration", 0),
                    "thumbnail": info.get("thumbnail"),
                    "url": info.get("webpage_url", url),
                    "uploader": info.get("uploader", "Unknown"),
                    "view_count": info.get("view_count", 0),
                    "formats": len(info.get("formats", [])),
                }

        except Exception as e:
            logger.error(f"Info extraction error for {url}: {str(e)}")
            return None

    async def search(self, query: str, max_results: int = 5) -> list:
        """
        Search for media by query.

        Args:
            query: Search query string
            max_results: Maximum number of results to return

        Returns:
            List of dictionaries with search results
        """
        search_url = f"ytsearch{max_results}:{query}"

        loop = asyncio.get_event_loop()

        try:
            with yt_dlp.YoutubeDL(self.opts) as ydl:
                info = await loop.run_in_executor(
                    None,
                    lambda: ydl.extract_info(search_url, download=False)
                )

                if not info or "entries" not in info:
                    return []

                results = []
                for entry in info["entries"]:
                    if entry:
                        results.append({
                            "title": entry.get("title", "Unknown"),
                            "url": entry.get("webpage_url", entry.get("url")),
                            "duration": entry.get("duration", 0),
                            "thumbnail": entry.get("thumbnail"),
                            "uploader": entry.get("uploader", "Unknown"),
                        })

                return results

        except Exception as e:
            logger.error(f"Search error for '{query}': {str(e)}")
            return []
