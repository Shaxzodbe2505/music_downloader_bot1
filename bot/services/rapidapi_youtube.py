"""YouTube downloader using RapidAPI - Multiple fallback APIs."""
import asyncio
import logging
import uuid
import os
import requests
from pathlib import Path
from typing import Optional, Dict

logger = logging.getLogger(__name__)


class RapidAPIYouTubeDownloader:
    """
    Download YouTube using RapidAPI with multiple fallback APIs.

    APIs (in priority order):
    1. yt1s.io API - free and reliable
    2. YouTube MP3 Downloader - backup
    3. YouTube to MP3 - second backup
    """

    def __init__(self):
        from bot.utils.api_keys_manager import api_keys_manager

        self.api_key = api_keys_manager.get_active_key("youtube_music")

        if not self.api_key:
            self.api_key = os.getenv("RAPIDAPI_YOUTUBE_KEY") or os.getenv("RAPIDAPI_KEY", "")

        if not self.api_key:
            logger.warning("⚠️ RAPIDAPI_YOUTUBE_KEY not found")
        else:
            logger.info("✅ RapidAPI YouTube downloader initialized")

    async def download(self, url: str, mode: str, downloads_path: Path) -> Optional[Dict]:
        """Download YouTube video/audio using RapidAPI with multiple fallbacks."""
        if not self.api_key:
            logger.error("RapidAPI key not configured")
            return None

        file_id = str(uuid.uuid4())[:8]
        downloads_path.mkdir(parents=True, exist_ok=True)
        loop = asyncio.get_event_loop()

        try:
            # Try API 1: yt1s.io (most reliable)
            logger.info("🔄 Trying API 1: yt1s.io")
            result = await self._try_yt1s_api(url, mode, file_id, downloads_path, loop)
            if result:
                return result

            # Try API 2: YouTube MP3 Downloader
            logger.info("🔄 Trying API 2: YouTube MP3 Downloader")
            result = await self._try_ytmp3_api(url, mode, file_id, downloads_path, loop)
            if result:
                return result

            # Try API 3: YouTube to MP3 (original)
            logger.info("🔄 Trying API 3: YouTube to MP3 (original)")
            result = await self._try_original_api(url, mode, file_id, downloads_path, loop)
            if result:
                return result

            logger.error("❌ All RapidAPI methods failed")
            return None

        except Exception as e:
            logger.error(f"RapidAPI download error: {e}")
            return None

    async def _try_yt1s_api(self, url: str, mode: str, file_id: str, downloads_path: Path, loop) -> Optional[Dict]:
        """Try yt1s.io API - https://rapidapi.com/ytjar/api/yt1s-download"""
        try:
            video_id = self._extract_video_id(url)
            if not video_id:
                return None

            # API: https://yt1s-download.p.rapidapi.com/api
            api_url = "https://yt1s-download.p.rapidapi.com/api"

            headers = {
                "x-rapidapi-key": self.api_key,
                "x-rapidapi-host": "yt1s-download.p.rapidapi.com",
                "Content-Type": "application/json"
            }

            # Step 1: Get video info
            payload = {
                "url": f"https://www.youtube.com/watch?v={video_id}"
            }

            response = await loop.run_in_executor(
                None,
                lambda: requests.post(api_url, json=payload, headers=headers, timeout=30)
            )

            if response.status_code != 200:
                logger.warning(f"yt1s API error: {response.status_code}")
                return None

            data = response.json()
            logger.info(f"📦 yt1s response: {data}")

            if not data.get("success"):
                logger.warning(f"yt1s failed: {data.get('message')}")
                return None

            # Get download link
            download_url = None
            title = data.get("title", "YouTube Audio")

            if mode == "audio":
                # Find best audio format
                formats = data.get("formats", {}).get("audio", [])
                if formats:
                    # Get highest quality (usually last in list)
                    download_url = formats[-1].get("url")
            else:
                # Find video format
                formats = data.get("formats", {}).get("video", [])
                if formats:
                    download_url = formats[0].get("url")

            if not download_url:
                logger.warning("yt1s: No download URL found")
                return None

            logger.info(f"✅ yt1s API success: {title}")
            return {
                "file_path": None,
                "direct_url": download_url,
                "title": title[:100],
                "duration": 0,
                "file_id": file_id,
                "ext": "mp3" if mode == "audio" else "mp4"
            }

        except Exception as e:
            logger.warning(f"yt1s API error: {e}")
            return None

    async def _try_ytmp3_api(self, url: str, mode: str, file_id: str, downloads_path: Path, loop) -> Optional[Dict]:
        """Try YouTube MP3 Downloader API"""
        try:
            video_id = self._extract_video_id(url)
            if not video_id:
                return None

            # API: https://rapidapi.com/omariosouto/api/youtube-mp3-downloader2
            api_url = "https://youtube-mp3-downloader2.p.rapidapi.com/ytmp3/ytmp3/custom/"

            headers = {
                "x-rapidapi-key": self.api_key,
                "x-rapidapi-host": "youtube-mp3-downloader2.p.rapidapi.com"
            }

            params = {
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "quality": "320" if mode == "audio" else "480"
            }

            response = await loop.run_in_executor(
                None,
                lambda: requests.get(api_url, headers=headers, params=params, timeout=30)
            )

            if response.status_code != 200:
                logger.warning(f"ytmp3 API error: {response.status_code}")
                return None

            data = response.json()
            logger.info(f"📦 ytmp3 response: {data}")

            download_url = data.get("dlink")
            title = data.get("title", "YouTube Audio")

            if not download_url:
                logger.warning("ytmp3: No download URL found")
                return None

            logger.info(f"✅ ytmp3 API success: {title}")
            return {
                "file_path": None,
                "direct_url": download_url,
                "title": title[:100],
                "duration": 0,
                "file_id": file_id,
                "ext": "mp3" if mode == "audio" else "mp4"
            }

        except Exception as e:
            logger.warning(f"ytmp3 API error: {e}")
            return None

    async def _try_original_api(self, url: str, mode: str, file_id: str, downloads_path: Path, loop) -> Optional[Dict]:
        """Original YouTube to MP3 API (your existing code)"""
        try:
            video_id = self._extract_video_id(url)
            if not video_id:
                return None

            logger.info(f"Requesting original API for video ID: {video_id}")

            headers = {
                "X-RapidAPI-Key": self.api_key,
                "X-RapidAPI-Host": "youtube-mp36.p.rapidapi.com"
            }

            params = {"id": video_id}

            response = await loop.run_in_executor(
                None,
                lambda: requests.get(
                    "https://youtube-mp36.p.rapidapi.com/dl",
                    headers=headers,
                    params=params,
                    timeout=30
                )
            )

            if response.status_code != 200:
                logger.warning(f"Original API error: {response.status_code}")
                return None

            data = response.json()
            logger.info(f"📦 Original API response: {data}")

            # Wait for processing
            max_retries = 10
            retry_count = 0

            while data.get("status") == "processing" and retry_count < max_retries:
                retry_count += 1
                logger.info(f"🔄 Processing... retry {retry_count}/{max_retries}")
                await asyncio.sleep(3)

                response = await loop.run_in_executor(
                    None,
                    lambda: requests.get(
                        "https://youtube-mp36.p.rapidapi.com/dl",
                        headers=headers,
                        params=params,
                        timeout=30
                    )
                )

                if response.status_code == 200:
                    data = response.json()
                    if data.get("status") == "ok":
                        break

            if data.get("status") != "ok":
                logger.warning(f"Original API failed: {data.get('status')}")
                logger.warning(f"Full response: {data}")
                return None

            download_url = data.get("link")
            title = data.get("title", "YouTube Audio")

            if not download_url:
                logger.warning("Original API: No download URL")
                return None

            logger.info(f"✅ Original API success: {title}")
            return {
                "file_path": None,
                "direct_url": download_url,
                "title": title[:100],
                "duration": 0,
                "file_id": file_id,
                "ext": "mp3"
            }

        except Exception as e:
            logger.warning(f"Original API error: {e}")
            return None

    def _extract_video_id(self, url: str) -> Optional[str]:
        """Extract video ID from YouTube URL."""
        import re

        patterns = [
            r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',
            r'(?:embed\/)([0-9A-Za-z_-]{11})',
            r'(?:watch\?v=)([0-9A-Za-z_-]{11})',
            r'^([0-9A-Za-z_-]{11})$'
        ]

        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)

        return None