"""Universal social media downloader using RapidAPI - Instagram, YouTube, TikTok, etc."""
import asyncio
import logging
import os
import requests
from typing import Optional, Dict

logger = logging.getLogger(__name__)


class RapidAPISocialDownloader:
    """
    Download media from Instagram, YouTube, TikTok, Facebook using RapidAPI.

    Tries multiple APIs for reliability:
    1. Instagram Downloader35 (Primary)
    2. Instagram Video Downloader (Backup)
    """

    def __init__(self):
        # Get RapidAPI key from manager or environment
        from bot.utils.api_keys_manager import api_keys_manager

        self.api_key = api_keys_manager.get_active_key("social_media")

        # Fallback to environment variables (priority order)
        if not self.api_key:
            self.api_key = os.getenv("RAPIDAPI_SOCIAL_KEY") or os.getenv("RAPIDAPI_KEY", "")

        if not self.api_key:
            logger.warning("⚠️ RAPIDAPI_SOCIAL_KEY not found - Social media downloads will fail")
        else:
            logger.info("✅ RapidAPI Social Media downloader initialized")

    async def download_info(self, url: str) -> Optional[Dict]:
        """
        Get download information for any social media URL.

        Args:
            url: Instagram/YouTube/TikTok/Facebook URL

        Returns:
            Dict with download links and metadata or None
        """
        if not self.api_key:
            logger.error("❌ RAPIDAPI_KEY not configured")
            return None

        logger.info(f"🔍 Fetching download info for: {url}")

        # Try multiple APIs
        apis = [
            self._try_instagram_downloader35,
            self._try_instagram_video_downloader,
            self._try_instagram_media_downloader,
        ]

        for api_method in apis:
            try:
                result = await api_method(url)
                if result:
                    logger.info(f"✅ Success with {api_method.__name__}")
                    return result
            except Exception as e:
                logger.warning(f"{api_method.__name__} failed: {e}")
                continue

        logger.error("❌ All APIs failed")
        return None

    async def _try_instagram_downloader35(self, url: str) -> Optional[Dict]:
        """
        Try Instagram Downloader35 API.
        API: https://rapidapi.com/olojeugbaha1/api/instagram-downloader35
        """
        loop = asyncio.get_event_loop()

        api_url = "https://instagram-downloader35.p.rapidapi.com/get-post-info"

        headers = {
            "x-rapidapi-key": self.api_key,
            "x-rapidapi-host": "instagram-downloader35.p.rapidapi.com"
        }

        params = {"url": url}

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
                logger.warning(f"API subscription required: {response.text[:100]}")
                return None

            if response.status_code != 200:
                logger.warning(f"API returned status {response.status_code}")
                return None

            data = response.json()

            # Parse response
            if not data or "media" not in data:
                return None

            media = data.get("media", [])
            if not media:
                return None

            # Get first media item
            first_media = media[0]
            download_url = first_media.get("url")

            if not download_url:
                return None

            return {
                "url": download_url,
                "title": data.get("caption", "Instagram Media")[:100],
                "thumbnail": first_media.get("thumbnail"),
                "quality": "hd",
                "type": first_media.get("type", "video"),
            }

        except Exception as e:
            logger.error(f"Instagram Downloader35 error: {e}")
            return None

    async def _try_instagram_video_downloader(self, url: str) -> Optional[Dict]:
        """
        Try Instagram Video Downloader API.
        API: https://rapidapi.com/skdeveloper/api/instagram-video-downloader13
        """
        loop = asyncio.get_event_loop()

        api_url = "https://instagram-video-downloader13.p.rapidapi.com/getvideo"

        headers = {
            "x-rapidapi-key": self.api_key,
            "x-rapidapi-host": "instagram-video-downloader13.p.rapidapi.com",
            "Content-Type": "application/json"
        }

        payload = {"url": url}

        try:
            response = await loop.run_in_executor(
                None,
                lambda: requests.post(
                    api_url,
                    headers=headers,
                    json=payload,
                    timeout=30
                )
            )

            if response.status_code == 403:
                logger.warning(f"API subscription required: {response.text[:100]}")
                return None

            if response.status_code != 200:
                logger.warning(f"API returned status {response.status_code}")
                return None

            data = response.json()

            # Parse response
            download_url = data.get("video_url") or data.get("videoUrl")

            if not download_url:
                return None

            return {
                "url": download_url,
                "title": data.get("title", "Instagram Video")[:100],
                "thumbnail": data.get("thumbnail"),
                "quality": "hd",
                "type": "video",
            }

        except Exception as e:
            logger.error(f"Instagram Video Downloader error: {e}")
            return None

    async def _try_instagram_media_downloader(self, url: str) -> Optional[Dict]:
        """
        Try Instagram API - Media Downloader.
        API: https://rapidapi.com/instagramdp-instagramdp-default/api/instagram-api-media-downloader
        """
        loop = asyncio.get_event_loop()

        api_url = "https://instagram-api-media-downloader.p.rapidapi.com/api/media"

        headers = {
            "x-rapidapi-key": self.api_key,
            "x-rapidapi-host": "instagram-api-media-downloader.p.rapidapi.com"
        }

        params = {"url": url}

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
                logger.warning(f"API subscription required: {response.text[:100]}")
                return None

            if response.status_code != 200:
                logger.warning(f"API returned status {response.status_code}")
                return None

            data = response.json()

            # Parse response
            if not data or "download_url" not in data:
                return None

            download_url = data.get("download_url")

            return {
                "url": download_url,
                "title": data.get("caption", "Instagram Media")[:100],
                "thumbnail": data.get("thumbnail_url"),
                "quality": "hd",
                "type": data.get("type", "video"),
            }

        except Exception as e:
            logger.error(f"Instagram Media Downloader error: {e}")
            return None
