"""YouTube video/shorts downloader using RapidAPI - for Shorts and Videos."""
import asyncio
import logging
import os
import requests
from typing import Optional, Dict

logger = logging.getLogger(__name__)


class RapidAPIYouTubeVideoDownloader:
    """
    Download YouTube Videos and Shorts using RapidAPI.

    Uses: YouTube Video Downloader or similar APIs for VIDEO content
    For AUDIO, use RapidAPIYouTubeDownloader instead.
    """

    def __init__(self):
        # Get RapidAPI key from manager or environment
        from bot.utils.api_keys_manager import api_keys_manager

        self.api_key = api_keys_manager.get_active_key("youtube_music")

        # Fallback to environment variables
        if not self.api_key:
            self.api_key = os.getenv("RAPIDAPI_YOUTUBE_KEY") or os.getenv("RAPIDAPI_KEY", "")

        if not self.api_key:
            logger.warning("⚠️ RAPIDAPI_YOUTUBE_KEY not found")
        else:
            logger.info("✅ RapidAPI YouTube Video downloader initialized")

    async def download_video(self, url: str) -> Optional[Dict]:
        """
        Download YouTube video/shorts.

        Args:
            url: YouTube URL (shorts or regular)

        Returns:
            Dict with download URL and metadata or None
        """
        if not self.api_key:
            logger.error("❌ RAPIDAPI_KEY not configured")
            return None

        logger.info(f"🔍 Fetching YouTube video info: {url}")

        # Try multiple APIs
        result = await self._try_youtube_video_download_api(url)
        if result:
            return result

        result = await self._try_youtube_mp3_video_api(url)
        if result:
            return result

        logger.error("❌ All YouTube video APIs failed")
        return None

    async def _try_youtube_video_download_api(self, url: str) -> Optional[Dict]:
        """
        Try YouTube Video Download Info API.
        API: https://rapidapi.com/ytjar/api/youtube-video-download-info
        """
        loop = asyncio.get_event_loop()

        api_url = "https://youtube-video-download-info.p.rapidapi.com/dl"

        headers = {
            "x-rapidapi-key": self.api_key,
            "x-rapidapi-host": "youtube-video-download-info.p.rapidapi.com"
        }

        params = {"id": self._extract_video_id(url)}

        try:
            response = await loop.run_in_executor(
                None,
                lambda: requests.get(
                    api_url,
                    headers=headers,
                    params=params,
                    timeout=30
                )
            )

            if response.status_code == 403:
                logger.warning("API subscription required")
                return None

            if response.status_code != 200:
                logger.warning(f"API returned status {response.status_code}")
                return None

            data = response.json()

            # Parse response
            if not data or "link" not in data:
                return None

            return {
                "url": data["link"],
                "title": data.get("title", "YouTube Video"),
                "thumbnail": data.get("thumb"),
                "quality": "720p",
                "type": "video",
            }

        except Exception as e:
            logger.error(f"YouTube Video Download API error: {e}")
            return None

    async def _try_youtube_mp3_video_api(self, url: str) -> Optional[Dict]:
        """
        Try YouTube MP3 API for video format.
        API: https://rapidapi.com/ytjar/api/youtube-mp36
        """
        loop = asyncio.get_event_loop()

        api_url = "https://youtube-mp36.p.rapidapi.com/dl"

        headers = {
            "x-rapidapi-key": self.api_key,
            "x-rapidapi-host": "youtube-mp36.p.rapidapi.com"
        }

        params = {"id": self._extract_video_id(url)}

        try:
            response = await loop.run_in_executor(
                None,
                lambda: requests.get(
                    api_url,
                    headers=headers,
                    params=params,
                    timeout=30
                )
            )

            if response.status_code != 200:
                return None

            data = response.json()

            # Check if video link is available
            if data.get("status") == "ok" and data.get("link"):
                # This API primarily returns MP3, but check for video
                # Some responses include video links
                return {
                    "url": data["link"],
                    "title": data.get("title", "YouTube Video"),
                    "thumbnail": None,
                    "quality": "unknown",
                    "type": "video",
                }

            return None

        except Exception as e:
            logger.error(f"YouTube MP3 Video API error: {e}")
            return None

    def _extract_video_id(self, url: str) -> str:
        """Extract video ID from YouTube URL."""
        # https://youtube.com/shorts/ARxbzowtHow?si=...
        # https://www.youtube.com/watch?v=dQw4w9WgXcQ
        # https://youtu.be/dQw4w9WgXcQ

        if "/shorts/" in url:
            return url.split("/shorts/")[1].split("?")[0]
        elif "watch?v=" in url:
            return url.split("watch?v=")[1].split("&")[0]
        elif "youtu.be/" in url:
            return url.split("youtu.be/")[1].split("?")[0]
        else:
            # Try to extract any alphanumeric ID
            import re
            match = re.search(r'([a-zA-Z0-9_-]{11})', url)
            if match:
                return match.group(1)

        return url  # Fallback
