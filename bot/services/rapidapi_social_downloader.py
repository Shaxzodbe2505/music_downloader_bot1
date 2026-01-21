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
    Uses: Social Download All in One API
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

        # Faqat obuna bo'lgan API'dan foydalaning
        try:
            result = await self._try_social_download_all_in_one(url)
            if result:
                logger.info("✅ Successfully downloaded media info")
                return result
            else:
                logger.error("❌ Failed to get media info")
                return None
        except Exception as e:
            logger.error(f"❌ Download error: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return None

    async def _try_social_download_all_in_one(self, url: str) -> Optional[Dict]:
        """
        Social Download All in One API.
        API: https://rapidapi.com/nguyenmanhict-MuTUtGWD7K/api/social-download-all-in-one
        """
        loop = asyncio.get_event_loop()

        api_url = "https://social-download-all-in-one.p.rapidapi.com/v1/social/autolink"

        headers = {
            "x-rapidapi-key": self.api_key,
            "x-rapidapi-host": "social-download-all-in-one.p.rapidapi.com",
            "Content-Type": "application/json"
        }

        payload = {"url": url}

        try:
            logger.info(f"📤 Sending request to API...")

            response = await loop.run_in_executor(
                None,
                lambda: requests.post(
                    api_url,
                    headers=headers,
                    json=payload,
                    timeout=30
                )
            )

            logger.info(f"📥 Response status: {response.status_code}")

            # Xatolik holatlarini tekshirish
            if response.status_code == 403:
                logger.error(f"❌ API subscription error: {response.text[:200]}")
                logger.error("🔑 Tekshiring: RapidAPI saytida 'Social Download All in One' ga obuna bormi?")
                return None

            if response.status_code == 401:
                logger.error(f"❌ API key invalid: {response.text[:200]}")
                logger.error("🔑 API key'ni tekshiring!")
                return None

            if response.status_code != 200:
                logger.warning(f"⚠️ API returned status {response.status_code}: {response.text[:200]}")
                return None

            data = response.json()
            logger.info(f"📦 API response data keys: {list(data.keys())}")

            # Response strukturasini tekshirish
            if not data:
                logger.warning("⚠️ Empty response from API")
                return None

            # Turli response formatlarini qo'llab-quvvatlash
            medias = data.get("medias") or data.get("media") or []

            if not medias:
                logger.warning(f"⚠️ No medias in response. Full response: {data}")
                return None

            if not isinstance(medias, list):
                medias = [medias]

            # Birinchi media obyektini olish
            media = medias[0]
            download_url = media.get("url") or media.get("download_url") or media.get("video_url")

            if not download_url:
                logger.warning(f"⚠️ No download URL in media: {media}")
                return None

            # Media type aniqlash
            media_type = media.get("type", "video").lower()
            if media_type not in ["video", "image", "photo"]:
                media_type = "video"

            # photo -> image
            if media_type == "photo":
                media_type = "image"

            result = {
                "url": download_url,
                "title": (data.get("title") or media.get("title") or "Media")[:100],
                "thumbnail": media.get("thumbnail") or media.get("thumb") or data.get("thumbnail"),
                "quality": media.get("quality", "hd"),
                "type": media_type,
            }

            logger.info(f"✅ Successfully parsed media: {result['type']} - {result['title']}")
            return result

        except requests.exceptions.Timeout:
            logger.error("⏰ API request timeout")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"🌐 Network error: {e}")
            return None
        except Exception as e:
            logger.error(f"❌ Unexpected error: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return None