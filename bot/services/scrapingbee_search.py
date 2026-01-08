"""YouTube search using ScrapingBee API - bypasses YouTube blocks."""
import asyncio
import logging
import os
import requests
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


class ScrapingBeeSearch:
    """Search YouTube using ScrapingBee API to bypass blocks."""

    def __init__(self):
        self.api_key = os.getenv("SCRAPINGBEE_API_KEY", "")
        if not self.api_key:
            logger.warning("⚠️ SCRAPINGBEE_API_KEY not found in environment")
        else:
            logger.info("✅ ScrapingBee API initialized")

    async def search(self, query: str, max_results: int = 5) -> List[Dict]:
        """
        Search YouTube using ScrapingBee API.

        Args:
            query: Search query
            max_results: Maximum number of results

        Returns:
            List of video dictionaries
        """
        if not self.api_key:
            logger.error("ScrapingBee API key not configured")
            return []

        loop = asyncio.get_event_loop()

        try:
            # Make API request in thread pool
            response = await loop.run_in_executor(
                None,
                lambda: requests.get(
                    "https://app.scrapingbee.com/api/v1/youtube/search",
                    params={
                        "api_key": self.api_key,
                        "search": query,
                        "language": "en"
                    },
                    timeout=15
                )
            )

            response.raise_for_status()
            data = response.json()

            if not data.get("videos"):
                logger.warning(f"No videos found for query: {query}")
                return []

            # Convert to our format
            results = []
            for video in data["videos"][:max_results]:
                try:
                    video_id = video.get("id")
                    if not video_id:
                        continue

                    # Parse duration string like "3:45" to seconds
                    duration_str = video.get("duration", "0:00")
                    duration = self._parse_duration(duration_str)

                    # Build result
                    results.append({
                        "title": video.get("title", "Unknown"),
                        "url": f"https://www.youtube.com/watch?v={video_id}",
                        "duration": duration,
                        "thumbnail": video.get("thumbnail"),
                        "uploader": video.get("channel", {}).get("name", "Unknown"),
                    })

                except Exception as e:
                    logger.warning(f"Error processing video result: {e}")
                    continue

            logger.info(f"🔍 ScrapingBee: '{query}' - {len(results)} results")
            return results

        except requests.exceptions.RequestException as e:
            logger.error(f"ScrapingBee API error: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error in ScrapingBee search: {e}")
            return []

    def _parse_duration(self, duration_str: str) -> int:
        """
        Parse duration string (MM:SS or H:MM:SS) to seconds.

        Args:
            duration_str: Duration string like "3:45" or "1:23:45"

        Returns:
            Duration in seconds
        """
        try:
            parts = duration_str.split(':')
            if len(parts) == 2:  # MM:SS
                return int(parts[0]) * 60 + int(parts[1])
            elif len(parts) == 3:  # H:MM:SS
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
            return 0
        except:
            return 0
