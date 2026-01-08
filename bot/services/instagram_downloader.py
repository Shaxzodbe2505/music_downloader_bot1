"""Instagram downloader using yt-dlp with aggressive anti-block settings."""
import asyncio
import logging
import uuid
import random
from pathlib import Path
from typing import Optional, Dict
import yt_dlp

logger = logging.getLogger(__name__)


class InstagramDownloader:
    """Download Instagram content with anti-block measures."""

    def __init__(self):
        logger.info("✅ Instagram downloader initialized")

    async def download(self, url: str, downloads_path: Path) -> Optional[Dict]:
        """
        Download Instagram post/reel using yt-dlp with anti-block.

        Args:
            url: Instagram URL (post or reel)
            downloads_path: Directory to save downloaded files

        Returns:
            Dict with file_path, title, etc. or None if failed
        """
        file_id = str(uuid.uuid4())[:8]
        downloads_path.mkdir(parents=True, exist_ok=True)

        # ✅ Aggressive anti-block configuration for Instagram
        ydl_opts = {
            'outtmpl': str(downloads_path / f"{file_id}.%(ext)s"),
            'format': 'best',
            'quiet': True,
            'no_warnings': True,

            # ✅ Anti-bot headers - mimic real browser
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',

            'http_headers': {
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Sec-Fetch-User': '?1',
                'Cache-Control': 'max-age=0',
            },

            # ✅ Important Instagram-specific options
            'extractor_args': {
                'instagram': {
                    'skip': ['login'],
                }
            },

            # ✅ Retry and timeout settings
            'retries': 5,
            'fragment_retries': 5,
            'skip_unavailable_fragments': True,
            'socket_timeout': 30,

            # ✅ Sleep between requests (look more human)
            'sleep_interval': random.uniform(1, 3),
            'max_sleep_interval': 5,

            # ✅ Other settings
            'no_check_certificates': True,
            'geo_bypass': True,
            'force_ipv4': True,
        }

        loop = asyncio.get_event_loop()

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Extract info first
                info = await loop.run_in_executor(
                    None,
                    lambda: ydl.extract_info(url, download=False)
                )

                if not info:
                    logger.error(f"Could not extract info from {url}")
                    return None

                # Now download
                await loop.run_in_executor(
                    None,
                    lambda: ydl.download([url])
                )

            # Find downloaded file
            video_files = list(downloads_path.glob(f"{file_id}.*"))
            video_files = [f for f in video_files if f.suffix not in ['.part', '.tmp', '.ytdl']]

            if not video_files:
                logger.error(f"No file found after download")
                return None

            video_file = video_files[0]

            # Get title from info
            title = info.get('title', 'Instagram video')
            if len(title) > 100:
                title = title[:97] + '...'

            return {
                "file_path": str(video_file),
                "title": title,
                "duration": info.get('duration', 0),
                "file_id": file_id,
                "ext": video_file.suffix[1:],
            }

        except Exception as e:
            logger.error(f"Instagram download error for {url}: {str(e)}")
            logger.exception("Full traceback:")
            return None
