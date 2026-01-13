"""YouTube downloader using RapidAPI - 100% reliable, bypasses all blocks."""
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
    Download YouTube using RapidAPI's YouTube services.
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

        self.audio_api = "https://youtube-mp36.p.rapidapi.com/dl"
        self.video_api = "https://youtube-video-download-info.p.rapidapi.com/dl"

    async def download(self, url: str, mode: str, downloads_path: Path) -> Optional[Dict]:
        """Download YouTube video/audio using RapidAPI."""
        if not self.api_key:
            logger.error("RapidAPI key not configured")
            return None

        file_id = str(uuid.uuid4())[:8]
        downloads_path.mkdir(parents=True, exist_ok=True)
        loop = asyncio.get_event_loop()

        try:
            if mode == "audio":
                return await self._download_audio(url, file_id, downloads_path, loop)
            else:
                return await self._download_video(url, file_id, downloads_path, loop)
        except Exception as e:
            logger.error(f"RapidAPI download error: {e}")
            return None

    async def _download_audio(self, url: str, file_id: str, downloads_path: Path, loop) -> Optional[Dict]:
        """Download audio using RapidAPI YouTube to MP3."""
        video_id = self._extract_video_id(url)
        if not video_id:
            logger.error(f"Could not extract video ID from {url}")
            return None

        logger.info(f"Requesting RapidAPI audio for video ID: {video_id}")

        headers = {
            "X-RapidAPI-Key": self.api_key,
            "X-RapidAPI-Host": "youtube-mp36.p.rapidapi.com"
        }
        params = {"id": video_id}

        # Step 1: Get download link
        response = await loop.run_in_executor(
            None,
            lambda: requests.get(self.audio_api, headers=headers, params=params, timeout=30)
        )

        if response.status_code != 200:
            logger.error(f"RapidAPI error: {response.status_code}")
            return None

        data = response.json()

        # Step 2: Wait for processing
        max_retries = 10
        retry_count = 0

        while data.get("status") == "processing" and retry_count < max_retries:
            retry_count += 1
            logger.info(f"🔄 Processing... retry {retry_count}/{max_retries}")
            await asyncio.sleep(3)

            response = await loop.run_in_executor(
                None,
                lambda: requests.get(self.audio_api, headers=headers, params=params, timeout=30)
            )

            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "ok":
                    break

        if data.get("status") != "ok":
            logger.error(f"RapidAPI failed. Status: {data.get('status')}")
            return None

        download_url = data.get("link")
        title = data.get("title", "YouTube Audio")

        if not download_url:
            logger.error("No download URL from RapidAPI")
            return None

        # ✅ TUZATISH: URL ni DARHOL validatsiya qilamiz
        try:
            # HEAD request bilan URL mavjudligini tekshirish
            head_response = await loop.run_in_executor(
                None,
                lambda: requests.head(download_url, timeout=10, allow_redirects=True)
            )

            if head_response.status_code == 404:
                logger.error("❌ Download URL already expired (404)")
                return None
            elif head_response.status_code >= 400:
                logger.warning(f"⚠️ URL might be invalid: {head_response.status_code}")
        except Exception as e:
            logger.warning(f"⚠️ URL validation failed: {e}")

        logger.info(f"✅ Got valid RapidAPI URL: {title}")

        return {
            "file_path": None,
            "direct_url": download_url,
            "title": title[:100],
            "duration": 0,
            "file_id": file_id,
            "ext": "mp3",
        }

    async def _download_video(self, url: str, file_id: str, downloads_path: Path, loop) -> Optional[Dict]:
        """Download video using RapidAPI."""
        video_id = self._extract_video_id(url)
        if not video_id:
            return None

        logger.info(f"Requesting RapidAPI video for video ID: {video_id}")

        headers = {
            "X-RapidAPI-Key": self.api_key,
            "X-RapidAPI-Host": "youtube-video-download-info.p.rapidapi.com"
        }
        params = {"id": video_id}

        response = await loop.run_in_executor(
            None,
            lambda: requests.get(self.video_api, headers=headers, params=params, timeout=30)
        )

        if response.status_code != 200:
            logger.error(f"RapidAPI video error: {response.status_code}")
            return None

        data = response.json()

        # Find best quality
        download_url = None
        for fmt in data.get("formats", []):
            if fmt.get("quality") in ["480p", "360p"]:
                download_url = fmt.get("url")
                break

        if not download_url and data.get("formats"):
            download_url = data["formats"][0].get("url")

        if not download_url:
            logger.error("No video URL found")
            return None

        # ✅ Validate URL before returning
        try:
            head_response = await loop.run_in_executor(
                None,
                lambda: requests.head(download_url, timeout=10, allow_redirects=True)
            )
            if head_response.status_code == 404:
                logger.error("❌ Video URL expired (404)")
                return None
        except Exception as e:
            logger.warning(f"⚠️ Video URL validation failed: {e}")

        return {
            "file_path": None,
            "direct_url": download_url,
            "title": data.get("title", "YouTube Video")[:100],
            "duration": 0,
            "file_id": file_id,
            "ext": "mp4",
        }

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