"""Cobalt.tools API downloader - bypasses YouTube blocks completely."""
import asyncio
import logging
import uuid
import requests
from pathlib import Path
from typing import Optional, Dict

logger = logging.getLogger(__name__)


class CobaltDownloader:
    """Download YouTube videos/audio using cobalt.tools API."""

    def __init__(self):
        # Cobalt.tools public API endpoint (v10)
        self.api_url = "https://api.cobalt.tools/"
        logger.info("✅ Cobalt.tools downloader initialized")

    async def download(self, url: str, mode: str, downloads_path: Path) -> Optional[Dict]:
        """
        Download YouTube video/audio using cobalt.tools API.

        Args:
            url: YouTube URL
            mode: 'audio' or 'video'
            downloads_path: Directory to save files

        Returns:
            Dict with file info or None
        """
        file_id = str(uuid.uuid4())[:8]
        downloads_path.mkdir(parents=True, exist_ok=True)

        loop = asyncio.get_event_loop()

        try:
            # Step 1: Request download link from cobalt.tools API v10
            if mode == "audio":
                payload = {
                    "url": url,
                    "isAudioOnly": True,
                    "audioFormat": "mp3",
                    "filenameStyle": "basic"
                }
            else:
                payload = {
                    "url": url,
                    "videoQuality": "480",
                    "filenameStyle": "basic"
                }

            headers = {
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }

            logger.info(f"Requesting cobalt.tools for {url} (mode: {mode})")

            # Make API request
            response = await loop.run_in_executor(
                None,
                lambda: requests.post(
                    self.api_url,
                    json=payload,
                    headers=headers,
                    timeout=30
                )
            )

            if response.status_code != 200:
                logger.error(f"Cobalt API returned {response.status_code}: {response.text[:200]}")
                return None

            data = response.json()
            logger.info(f"Cobalt response status: {data.get('status')}")

            # Check response status
            if data.get("status") != "stream" and data.get("status") != "redirect":
                logger.error(f"Cobalt error: {data.get('text', 'Unknown error')}")
                return None

            download_url = data.get("url")
            if not download_url:
                logger.error("No download URL from cobalt.tools")
                return None

            # Step 2: Download file from cobalt URL
            logger.info(f"Downloading from cobalt URL...")
            file_response = await loop.run_in_executor(
                None,
                lambda: requests.get(download_url, timeout=120, stream=True)
            )

            file_response.raise_for_status()

            # Determine file extension
            ext = "mp3" if mode == "audio" else "mp4"
            file_path = downloads_path / f"{file_id}.{ext}"

            # Save file
            with open(file_path, 'wb') as f:
                for chunk in file_response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)

            logger.info(f"✅ Downloaded via cobalt.tools: {file_path}")

            # Get title from original data or use generic
            title = data.get("filename", "Media from YouTube")

            return {
                "file_path": str(file_path),
                "title": title,
                "duration": 0,  # cobalt doesn't provide duration
                "file_id": file_id,
                "ext": ext,
            }

        except requests.exceptions.RequestException as e:
            logger.error(f"Cobalt.tools API error: {e}")
            return None
        except Exception as e:
            logger.error(f"Cobalt download error: {e}")
            logger.exception("Full traceback:")
            return None
