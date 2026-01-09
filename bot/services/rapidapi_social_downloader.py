"""Universal social media downloader using RapidAPI - Instagram, YouTube, TikTok, etc."""
import asyncio
import logging
import os
import requests
from typing import Optional, Dict, List

logger = logging.getLogger(__name__)


class RapidAPISocialDownloader:
    """
    Download media from Instagram, YouTube, TikTok, Facebook using RapidAPI.

    Uses: Social Media Video Downloader API or All In One Downloader
    Cost: Free tier available, paid plans for heavy usage
    """

    def __init__(self):
        # Get RapidAPI key from manager or environment
        from bot.utils.api_keys_manager import api_keys_manager

        self.api_key = api_keys_manager.get_active_key("social_media")

        # Fallback to environment variable
        if not self.api_key:
            self.api_key = os.getenv("RAPIDAPI_KEY", "")

        if not self.api_key:
            logger.warning("⚠️ RAPIDAPI_KEY not found - Social media downloads will fail")
        else:
            logger.info("✅ RapidAPI Social Media downloader initialized")

        # API endpoints - using multiple services for reliability
        # Primary: Social Media Video Downloader
        self.primary_api = "https://social-media-video-downloader.p.rapidapi.com/smvd/get/all"

        # Backup: All in One Video Downloader
        self.backup_api = "https://all-in-one-vidoe-downloader.p.rapidapi.com/video"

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

        # Try primary API first
        result = await self._try_primary_api(url)
        if result:
            return result

        # Fallback to backup API
        logger.warning("Primary API failed, trying backup...")
        result = await self._try_backup_api(url)
        return result

    async def _try_primary_api(self, url: str) -> Optional[Dict]:
        """Try Social Media Video Downloader API."""
        loop = asyncio.get_event_loop()

        headers = {
            "x-rapidapi-key": self.api_key,
            "x-rapidapi-host": "social-media-video-downloader.p.rapidapi.com"
        }

        params = {"url": url}

        try:
            response = await loop.run_in_executor(
                None,
                lambda: requests.get(
                    self.primary_api,
                    headers=headers,
                    params=params,
                    timeout=30
                )
            )

            if response.status_code != 200:
                logger.warning(f"Primary API returned status {response.status_code}")
                return None

            data = response.json()

            # Parse response
            if not data or "links" not in data:
                logger.warning("No download links found in response")
                return None

            # Get best quality video/image
            links = data.get("links", [])
            if not links:
                return None

            # Find highest quality download link
            best_link = None
            best_quality = 0

            for link in links:
                quality_str = link.get("quality", "0")
                try:
                    # Extract number from quality string (e.g., "720p" -> 720)
                    quality = int(''.join(filter(str.isdigit, quality_str)))
                except:
                    quality = 0

                if quality > best_quality:
                    best_quality = quality
                    best_link = link

            if not best_link:
                best_link = links[0]  # Take first if no quality info

            return {
                "url": best_link.get("link"),
                "title": data.get("title", "Media"),
                "thumbnail": data.get("thumbnail"),
                "quality": best_link.get("quality", "unknown"),
                "type": best_link.get("type", "video"),  # video/image/audio
            }

        except Exception as e:
            logger.error(f"Primary API error: {e}")
            return None

    async def _try_backup_api(self, url: str) -> Optional[Dict]:
        """Try All In One Video Downloader API."""
        loop = asyncio.get_event_loop()

        headers = {
            "x-rapidapi-key": self.api_key,
            "x-rapidapi-host": "all-in-one-vidoe-downloader.p.rapidapi.com",
            "Content-Type": "application/json"
        }

        payload = {"url": url}

        try:
            response = await loop.run_in_executor(
                None,
                lambda: requests.post(
                    self.backup_api,
                    headers=headers,
                    json=payload,
                    timeout=30
                )
            )

            if response.status_code != 200:
                logger.warning(f"Backup API returned status {response.status_code}")
                return None

            data = response.json()

            # Parse response (format may vary by API)
            if "url" in data or "downloadUrl" in data:
                download_url = data.get("url") or data.get("downloadUrl")

                return {
                    "url": download_url,
                    "title": data.get("title", "Media"),
                    "thumbnail": data.get("thumbnail"),
                    "quality": data.get("quality", "unknown"),
                    "type": "video",
                }

            return None

        except Exception as e:
            logger.error(f"Backup API error: {e}")
            return None
