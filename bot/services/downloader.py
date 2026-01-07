import asyncio
import yt_dlp
import os
import uuid
import logging
from pathlib import Path
from bot.config.settings import settings

logger = logging.getLogger(__name__)


class MediaDownloader:
    def __init__(self):
        self.opts_base = {
            'quiet': True,  # Disable output for speed
            'no_warnings': True,  # Disable warnings for speed
            'restrictfilenames': True,
            'socket_timeout': 15,  # Reduce timeout for faster failure
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'extractor_retries': 2,  # Reduce retries for speed
            'fragment_retries': 3,  # Reduce retries for speed
            'skip_unavailable_fragments': True,  # Skip bad fragments for speed
            'http_chunk_size': 10485760,  # 10MB chunks
            'concurrent_fragment_downloads': 5,  # Parallel fragment downloads
            'no_check_certificates': True,  # Skip certificate checks for speed
            'geo_bypass': True,  # Bypass geo restrictions
        }

    async def download(self, url: str, mode: str = "audio"):
        """
        Download media from URL.

        Args:
            url: Media URL to download
            mode: 'audio' or 'video'

        Returns:
            Dictionary with file_path, title, and duration
        """
        file_id = str(uuid.uuid4())

        # Ensure downloads directory exists
        settings.DOWNLOADS_PATH.mkdir(parents=True, exist_ok=True)

        ydl_opts = {
            **self.opts_base,
            'outtmpl': str(settings.DOWNLOADS_PATH / f"{file_id}.%(ext)s"),
        }

        if mode == "audio":
            # ✅ Audio mode - Direct M4A download (No conversion!)
            # Format 140 = M4A 128kbps AAC (best quality + speed + compatibility)
            # Telegram natively supports M4A format
            # This is MUCH faster than downloading video and converting
            ydl_opts['format'] = '140/bestaudio[ext=m4a]/bestaudio'
            ydl_opts['prefer_free_formats'] = False

            # ✅ Additional optimization for audio-only download
            ydl_opts['postprocessors'] = []  # No post-processing needed
            ydl_opts['writethumbnail'] = False  # Don't download thumbnail
            ydl_opts['writesubtitles'] = False  # Don't download subtitles
        else:
            # Video mode - Format 18 (360p MP4) - eng tezkor va barqaror
            ydl_opts['format'] = '18/best[height<=480][ext=mp4]/best[ext=mp4]/best'

        loop = asyncio.get_event_loop()

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = await loop.run_in_executor(
                    None,
                    lambda: ydl.extract_info(url, download=True)
                )

                # Find the downloaded file quickly
                file_path = None
                actual_ext = None

                # For audio mode, prefer M4A (no conversion needed)
                if mode == "audio":
                    m4a_file = settings.DOWNLOADS_PATH / f"{file_id}.m4a"
                    if m4a_file.exists() and m4a_file.stat().st_size > 0:
                        file_path = m4a_file
                        actual_ext = "m4a"

                # If M4A not found, search for any file
                if not file_path:
                    all_files = list(settings.DOWNLOADS_PATH.glob(f"{file_id}.*"))

                    for f in all_files:
                        file_size = f.stat().st_size

                        # Skip empty files
                        if file_size == 0:
                            continue

                        file_path = f
                        actual_ext = f.suffix[1:]  # Remove the dot
                        break

                # Verify file exists and is not empty
                if not file_path or not file_path.exists():
                    raise FileNotFoundError(f"File not found for {file_id}")

                if file_path.stat().st_size == 0:
                    raise ValueError(f"Downloaded file is empty: {file_path}")

                return {
                    "file_path": str(file_path),
                    "title": info.get("title", "Unknown"),
                    "duration": info.get("duration", 0),
                    "file_id": file_id,
                    "ext": actual_ext,
                }
        except Exception as e:
            logger.error(f"Download error for {url}: {str(e)}")
            logger.exception("Full traceback:")
            raise