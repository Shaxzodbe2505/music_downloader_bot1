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
        # PRIORITY 1: .env dan to'g'ridan-to'g'ri o'qish
        self.api_key = os.getenv("RAPIDAPI_SOCIAL_KEY")

        # PRIORITY 2: api_keys_manager dan
        if not self.api_key:
            try:
                from bot.utils.api_keys_manager import api_keys_manager
                self.api_key = api_keys_manager.get_active_key("social_media")
            except Exception as e:
                logger.warning(f"⚠️ api_keys_manager error: {e}")

        # PRIORITY 3: Fallback to RAPIDAPI_KEY
        if not self.api_key:
            self.api_key = os.getenv("RAPIDAPI_KEY", "")

        if not self.api_key:
            logger.warning("⚠️ RAPIDAPI_SOCIAL_KEY not found - Social media downloads will fail")
        else:
            # DEBUG: API key'ni tekshirish
            logger.info(f"✅ RapidAPI initialized with key: {self.api_key[:10]}...{self.api_key[-4:]}")
            logger.info(f"🔑 Key length: {len(self.api_key)}")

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

        try:
            result = await self._try_social_download_all_in_one(url)
            if result:
                logger.info(f"✅ Successfully downloaded: {result['type']} - {result['title']}")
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
                return None

            if response.status_code == 401:
                logger.error(f"❌ API key invalid: {response.text[:200]}")
                return None

            if response.status_code != 200:
                logger.warning(f"⚠️ API returned status {response.status_code}: {response.text[:200]}")
                return None

            data = response.json()

            # ✅ FIX: Response'ni to'liq log qilamiz
            logger.info(f"📦 Full API response: {data}")

            # Response strukturasini tekshirish
            if not data:
                logger.warning("⚠️ Empty response from API")
                return None

            # ✅ FIX: API xatolik qaytarganini to'g'ri tekshirish
            # Ba'zi API'lar {"error": true, "message": "..."} qaytaradi
            # Ba'zilari {"success": false, "error": "..."} qaytaradi
            if data.get("error") is True or data.get("success") is False:
                error_msg = data.get("message") or data.get("error") or "Unknown error"
                logger.error(f"❌ API returned error: {error_msg}")
                return None

            # ✅ FIX: Medias array'ni turli joylarda qidirish
            medias = data.get("medias") or data.get("data", {}).get("medias") or []

            if not medias or not isinstance(medias, list) or len(medias) == 0:
                logger.warning(f"⚠️ No medias in response. Keys in response: {list(data.keys())}")

                # ✅ FIX: Agar medias yo'q bo'lsa, boshqa strukturani tekshirish
                # Ba'zi API'lar to'g'ridan-to'g'ri data ichida URL qaytaradi
                if data.get("url") or data.get("download_url"):
                    direct_url = data.get("url") or data.get("download_url")
                    logger.info(f"✅ Found direct URL in response root")

                    return {
                        "url": direct_url,
                        "title": data.get("title", "Social Media"),
                        "thumbnail": data.get("thumbnail"),
                        "quality": "hd",
                        "resolution": "",
                        "type": "video",
                        "duration": data.get("duration"),
                        "author": data.get("author", "Unknown"),
                        "source": "social_media"
                    }

                return None

            # Birinchi media obyektini olish (eng yaxshi sifat)
            media = medias[0]
            download_url = media.get("url")

            if not download_url:
                logger.warning(f"⚠️ No download URL in media. Media keys: {list(media.keys())}")
                return None

            # Media type aniqlash
            media_type = media.get("type", "video").lower()
            if media_type not in ["video", "image", "audio"]:
                # Agar type yo'q bo'lsa, extension'dan aniqlash
                extension = media.get("extension", "mp4").lower()
                if extension in ["mp4", "mov", "avi", "webm"]:
                    media_type = "video"
                elif extension in ["jpg", "jpeg", "png", "gif", "webp"]:
                    media_type = "image"
                elif extension in ["mp3", "m4a", "wav"]:
                    media_type = "audio"
                else:
                    media_type = "video"  # Default

            # Title olish
            title = data.get("title") or media.get("title") or "Social Media"
            if len(title) > 100:
                title = title[:100]

            # Thumbnail olish
            thumbnail = (
                media.get("thumbnail") or
                data.get("thumbnail") or
                None
            )

            # Quality aniqlash
            quality = media.get("quality", "hd")
            resolution = media.get("resolution", "")

            result = {
                "url": download_url,
                "title": title,
                "thumbnail": thumbnail,
                "quality": quality,
                "resolution": resolution,
                "type": media_type,
                "duration": data.get("duration") or media.get("duration"),
                "author": data.get("author", "Unknown"),
                "source": data.get("source", "social_media")
            }

            logger.info(f"✅ Parsed: {result['type']} | {result['quality']} | {result['title'][:50]}")
            return result

        except requests.exceptions.Timeout:
            logger.error("⏰ API request timeout")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"🌐 Network error: {e}")
            return None
        except ValueError as e:
            logger.error(f"❌ JSON parse error: {e}")
            logger.error(f"Response text: {response.text[:500]}")
            return None
        except Exception as e:
            logger.error(f"❌ Unexpected error: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return None