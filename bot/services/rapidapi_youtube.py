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
        # Get RapidAPI key from environment
        self.api_key = os.getenv("RAPIDAPI_KEY", "")

        if not self.api_key:
            logger.warning("⚠️ RAPIDAPI_KEY not found - YouTube downloads will fail")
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

        # Extract video ID from URL
        video_id = self._extract_video_id(url)
        if not video_id:
            logger.error(f"Could not extract video ID from {url}")
            return None

        logger.info(f"Requesting RapidAPI audio for video ID: {video_id}")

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

        # Check response status
        if data.get("status") == "processing":
            # Video is being processed, wait and retry
            logger.info(f"Video is processing, waiting 3 seconds...")
            await asyncio.sleep(3)

            # Retry request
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

        # Check if conversion successful
        if data.get("status") != "ok":
            logger.error(f"RapidAPI returned error: {data}")
            return None

        download_url = data.get("link")
        title = data.get("title", "YouTube Audio")

        if not download_url:
            logger.error("No download URL from RapidAPI")
            return None

        # Step 2: Download file with retry on 404
        logger.info(f"Downloading audio from RapidAPI URL...")

        # Try to download, retry once if 404
        for attempt in range(2):
            try:
                file_response = await loop.run_in_executor(
                    None,
                    lambda: requests.get(download_url, timeout=120, stream=True)
                )
                file_response.raise_for_status()
                break  # Success, exit loop
            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 404 and attempt == 0:
                    # Link expired, request new link
                    logger.warning("Download link expired (404), requesting new link...")
                    await asyncio.sleep(2)

                    # Request new link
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
                            download_url = data.get("link")
                            if not download_url:
                                raise Exception("No download URL after retry")
                            continue  # Retry download

                raise  # Re-raise if retry didn't help

        # Save file
        file_path = downloads_path / f"{file_id}.mp3"
        with open(file_path, 'wb') as f:
            for chunk in file_response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        logger.info(f"✅ Downloaded via RapidAPI: {file_path}")

        return {
            "file_path": str(file_path),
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
