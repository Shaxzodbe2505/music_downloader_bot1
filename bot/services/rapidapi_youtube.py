"""YouTube downloader using pytubefix - works in 2026!"""
import asyncio
import logging
import uuid
from pathlib import Path
from typing import Optional, Dict
from pytubefix import YouTube
from pytubefix.cli import on_progress

logger = logging.getLogger(__name__)


class PyTubeFixDownloader:
    """
    YouTube downloader using pytubefix library.
    Install: pip install pytubefix

    This works when yt-dlp fails!
    """

    async def download(self, url: str, mode: str, downloads_path: Path) -> Optional[Dict]:
        """
        Download YouTube video/audio.

        Args:
            url: YouTube URL
            mode: 'audio' or 'video'
            downloads_path: Save directory

        Returns:
            Dict with file info or None
        """
        file_id = str(uuid.uuid4())[:8]
        downloads_path.mkdir(parents=True, exist_ok=True)

        loop = asyncio.get_event_loop()

        try:
            logger.info(f"📥 Downloading with pytubefix: {url}")

            # Download in thread to not block
            result = await loop.run_in_executor(
                None,
                self._download_sync,
                url,
                mode,
                file_id,
                downloads_path
            )

            return result

        except Exception as e:
            logger.error(f"pytubefix error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    def _download_sync(self, url: str, mode: str, file_id: str, downloads_path: Path) -> Optional[Dict]:
        """Synchronous download (runs in executor)."""
        try:
            # Create YouTube object
            yt = YouTube(
                url,
                on_progress_callback=on_progress,
                use_oauth=False,
                allow_oauth_cache=True
            )

            logger.info(f"📺 Title: {yt.title}")
            logger.info(f"⏱️ Duration: {yt.length}s")

            if mode == "audio":
                # Get best audio stream
                stream = yt.streams.get_audio_only()
                if not stream:
                    stream = yt.streams.filter(only_audio=True).first()

                if not stream:
                    logger.error("No audio stream found")
                    return None

                ext = "mp3"
            else:
                # Get best video stream (480p or lower for Telegram)
                stream = yt.streams.filter(
                    progressive=True,
                    file_extension='mp4',
                    resolution='480p'
                ).first()

                if not stream:
                    # Fallback to any progressive stream
                    stream = yt.streams.filter(progressive=True).first()

                if not stream:
                    logger.error("No video stream found")
                    return None

                ext = "mp4"

            logger.info(f"📦 Stream: {stream.mime_type} - {stream.abr or stream.resolution}")

            # Download
            filename = f"{file_id}.{ext}"
            file_path = downloads_path / filename

            logger.info(f"💾 Downloading to: {file_path}")
            stream.download(output_path=str(downloads_path), filename=filename)

            logger.info(f"✅ Downloaded: {file_path}")

            return {
                "file_path": str(file_path),
                "title": yt.title[:100],
                "duration": yt.length,
                "file_id": file_id,
                "ext": ext,
                "direct_url": None  # pytubefix doesn't provide direct URLs
            }

        except Exception as e:
            logger.error(f"_download_sync error: {e}")
            raise


# ===== INTEGRATSIYA =====
# rapidapi_youtube.py ichida qo'shish:

async def download(self, url: str, mode: str, downloads_path: Path) -> Optional[Dict]:
    """Download with fallback to pytubefix if RapidAPI fails."""

    # Try RapidAPI first (your existing code)
    result = await self._try_all_rapidapi_methods(url, mode, ...)

    if result:
        return result

    # Fallback to pytubefix
    logger.info("🔄 RapidAPI failed, trying pytubefix...")
    try:
        from .pytubefix_downloader import PyTubeFixDownloader
        pytubefix = PyTubeFixDownloader()
        result = await pytubefix.download(url, mode, downloads_path)

        if result:
            logger.info("✅ pytubefix success!")
            return result
    except ImportError:
        logger.warning("pytubefix not installed: pip install pytubefix")
    except Exception as e:
        logger.warning(f"pytubefix failed: {e}")

    return None