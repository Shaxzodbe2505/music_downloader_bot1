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
        # Check if cookies file exists
        cookies_path = settings.BASE_DIR / 'cookies.txt'
        has_cookies = cookies_path.exists()

        self.opts_base = {
            'quiet': True,
            'no_warnings': True,
            'restrictfilenames': True,
            'socket_timeout': 20,

            # ✅ Anti-bot detection headers
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'referer': 'https://www.youtube.com/',

            # ✅ Additional headers to look like a real browser
            'http_headers': {
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-us,en;q=0.5',
                'Sec-Fetch-Mode': 'navigate',
            },

            # ✅ YouTube specific options - use Android client (bypasses bot check)
            'extractor_args': {
                'youtube': {
                    'player_client': ['android', 'ios', 'mweb'],  # Mobile clients bypass bot detection
                    'skip': ['hls', 'dash'],
                    'player_skip': ['webpage', 'configs'],  # Skip slow checks
                },
                'instagram': {
                    'skip': ['login'],  # Skip login requirement for Instagram
                }
            },

            # ✅ Force IPv4 (sometimes IPv6 triggers bot detection)
            'force_ipv4': True,

            'extractor_retries': 3,
            'fragment_retries': 5,
            'skip_unavailable_fragments': True,
            'http_chunk_size': 10485760,
            'concurrent_fragment_downloads': 5,
            'no_check_certificates': True,
            'geo_bypass': True,
        }

        # ✅ Add cookies only for YouTube (Instagram works without cookies)
        if has_cookies:
            self.opts_base['cookiefile'] = str(cookies_path)
            logger.info(f"✅ Using cookies file: {cookies_path}")
        else:
            logger.info("ℹ️ No cookies.txt - Instagram will work, YouTube may have issues")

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
            # ✅ Audio mode - be flexible, accept any audio format
            ydl_opts['format'] = 'bestaudio/best'
            # Extract audio if video-only format is selected
            ydl_opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'm4a',
                'preferredquality': '192',
            }]
        else:
            # ✅ Video mode - very flexible format selection for server compatibility
            # Try multiple formats in order of preference
            ydl_opts['format'] = (
                'best[height<=480][ext=mp4]/'  # 480p MP4 if available
                'best[height<=720][ext=mp4]/'  # 720p MP4 if available
                'bestvideo[ext=mp4]+bestaudio[ext=m4a]/'  # Merge video+audio
                'best[ext=mp4]/'  # Any MP4
                'best'  # Any format as last resort
            )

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

                # For audio mode, try common audio formats in priority order
                if mode == "audio":
                    # Telegram supports: M4A, MP3, OGG, WEBM
                    audio_formats = ['m4a', 'webm', 'opus', 'mp3', 'ogg']
                    for ext in audio_formats:
                        test_file = settings.DOWNLOADS_PATH / f"{file_id}.{ext}"
                        if test_file.exists() and test_file.stat().st_size > 0:
                            file_path = test_file
                            actual_ext = ext
                            break

                # If not found, search for any file with this ID
                if not file_path:
                    all_files = list(settings.DOWNLOADS_PATH.glob(f"{file_id}.*"))

                    for f in all_files:
                        # Skip empty files and temp files
                        if f.stat().st_size == 0 or f.suffix in ['.part', '.tmp', '.ytdl']:
                            continue

                        file_path = f
                        actual_ext = f.suffix[1:]  # Remove the dot
                        logger.info(f"Found file: {file_path.name} ({actual_ext})")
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