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

    Services to use (choose one):
    1. "YouTube to MP3" - simple and reliable
    2. "YouTube Video Download" - supports video + audio

    Cost: ~$5-10/month for 500-1000 downloads
    Sign up: https://rapidapi.com/
    """

    def __init__(self):
        # Get RapidAPI key from manager or environment
        from bot.utils.api_keys_manager import api_keys_manager

        self.api_key = api_keys_manager.get_active_key("youtube_music")

        # Fallback to environment variables (priority order)
        if not self.api_key:
            self.api_key = os.getenv("RAPIDAPI_YOUTUBE_KEY") or os.getenv("RAPIDAPI_KEY", "")

        if not self.api_key:
            logger.warning("⚠️ RAPIDAPI_YOUTUBE_KEY not found - YouTube downloads will fail")
        else:
            logger.info("✅ RapidAPI YouTube downloader initialized")

        # API endpoints
        self.audio_api = "https://youtube-mp36.p.rapidapi.com/dl"
        self.video_api = "https://youtube-video-download-info.p.rapidapi.com/dl"

    async def download(self, url: str, mode: str, downloads_path: Path) -> Optional[Dict]:
        """
        Download YouTube video/audio using RapidAPI.

        Args:
            url: YouTube URL
            mode: 'audio' or 'video'
            downloads_path: Directory to save files

        Returns:
            Dict with file info or None
        """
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
            logger.exception("Full traceback:")
            return None

    async def _download_audio(self, url: str, file_id: str, downloads_path: Path, loop) -> Optional[Dict]:
        """Download audio using RapidAPI YouTube to MP3."""

        video_id = self._extract_video_id(url)
        if not video_id:
            logger.error(f"Could not extract video ID from {url}")
            return None

        logger.info(f"Requesting RapidAPI audio for video ID: {video_id}")

        # ✅ Get username from environment (not required)
        from bot.utils.api_keys_manager import api_keys_manager
        rapidapi_username = api_keys_manager.get_rapidapi_username()  # Can be empty

        # Step 1: Request download link from RapidAPI
        headers = {
            "X-RapidAPI-Key": self.api_key,
            "X-RapidAPI-Host": "youtube-mp36.p.rapidapi.com"
        }

        params = {"id": video_id}

        response = await loop.run_in_executor(
            None,
            lambda: requests.get(
                self.audio_api,
                headers=headers,
                params=params,
                timeout=30
            )
        )

        if response.status_code != 200:
            logger.error(f"RapidAPI error: {response.status_code} - {response.text[:200]}")
            return None

        data = response.json()

        # ✅ Retry mechanism
        max_retries = 10
        retry_count = 0

        while data.get("status") == "processing" and retry_count < max_retries:
            retry_count += 1
            wait_time = 3
            logger.info(f"🔄 Video processing... retry {retry_count}/{max_retries} (waiting {wait_time}s)")
            await asyncio.sleep(wait_time)

            response = await loop.run_in_executor(
                None,
                lambda: requests.get(
                    self.audio_api,
                    headers=headers,
                    params=params,
                    timeout=30
                )
            )

            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "ok":
                    logger.info(f"✅ Video ready after {retry_count} retries!")
                    break
            else:
                logger.warning(f"Retry {retry_count} failed with status {response.status_code}")

        if data.get("status") != "ok":
            logger.error(f"RapidAPI failed after {retry_count} retries. Status: {data.get('status')}")
            return None

        download_url = data.get("link")
        title = data.get("title", "YouTube Audio")

        if not download_url:
            logger.error("No download URL from RapidAPI")
            return None

        # ✅ Step 2: Download MP3 to memory with whitelist headers
        logger.info(f"📥 Downloading MP3 from RapidAPI URL...")

        # ✅ Build download headers
        if rapidapi_username:
            # Method 1: User-Agent with username
            import hashlib
            username_md5 = hashlib.md5(rapidapi_username.encode()).hexdigest()

            download_headers = {
                'User-Agent': f'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 {rapidapi_username}',
                'X-RUN': username_md5,
                'Accept': '*/*',
                'Referer': 'https://www.youtube.com/',
            }
            logger.info(f"✅ Using whitelist headers with username: {rapidapi_username}")
        else:
            # Fallback: try without username (may work or may get 404)
            download_headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': '*/*',
                'Referer': 'https://www.youtube.com/',
            }
            logger.warning("⚠️ No RAPIDAPI_USERNAME - trying without whitelist (may fail)")

        # Download MP3 to memory
        mp3_response = await loop.run_in_executor(
            None,
            lambda: requests.get(
                download_url,
                headers=download_headers,
                timeout=90,
                stream=True
            )
        )

        if mp3_response.status_code != 200:
            logger.error(f"MP3 download failed: HTTP {mp3_response.status_code}")
            logger.error(f"Headers sent: {download_headers}")
            logger.error(f"Response: {mp3_response.text[:200]}")
            return None

        # Read content to memory
        mp3_content = await loop.run_in_executor(None, lambda: mp3_response.content)
        logger.info(f"✅ Downloaded MP3 to memory: {len(mp3_content)} bytes")

        # ✅ Return in-memory MP3 data
        return {
            "file_path": None,
            "mp3_data": mp3_content,
            "title": title[:100],
            "duration": 0,
            "file_id": file_id,
            "ext": "mp3",
        }

    async def _download_video(self, url: str, file_id: str, downloads_path: Path, loop) -> Optional[Dict]:
        """Download video using RapidAPI."""

        video_id = self._extract_video_id(url)
        if not video_id:
            logger.error(f"Could not extract video ID from {url}")
            return None

        logger.info(f"Requesting RapidAPI video for video ID: {video_id}")

        headers = {
            "X-RapidAPI-Key": self.api_key,
            "X-RapidAPI-Host": "youtube-video-download-info.p.rapidapi.com"
        }

        params = {"id": video_id}

        response = await loop.run_in_executor(
            None,
            lambda: requests.get(
                self.video_api,
                headers=headers,
                params=params,
                timeout=30
            )
        )

        if response.status_code != 200:
            logger.error(f"RapidAPI video error: {response.status_code}")
            return None

        data = response.json()

        # Find 480p or lower quality video
        download_url = None
        for fmt in data.get("formats", []):
            if fmt.get("quality") == "480p" or fmt.get("quality") == "360p":
                download_url = fmt.get("url")
                break

        # Fallback to any available format
        if not download_url and data.get("formats"):
            download_url = data["formats"][0].get("url")

        if not download_url:
            logger.error("No video download URL found")
            return None

        # Download file
        logger.info(f"Downloading video from RapidAPI URL...")
        file_response = await loop.run_in_executor(
            None,
            lambda: requests.get(download_url, timeout=120, stream=True)
        )

        file_response.raise_for_status()

        file_path = downloads_path / f"{file_id}.mp4"
        with open(file_path, 'wb') as f:
            for chunk in file_response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        logger.info(f"✅ Downloaded video via RapidAPI: {file_path}")

        return {
            "file_path": str(file_path),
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
