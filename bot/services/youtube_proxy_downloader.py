"""YouTube downloader with rotating free proxies - bypasses rate limits."""
import asyncio
import logging
import uuid
import random
import requests
from pathlib import Path
from typing import Optional, Dict, List
import yt_dlp

logger = logging.getLogger(__name__)


class YouTubeProxyDownloader:
    """Download YouTube with rotating proxies to bypass rate limits."""

    def __init__(self):
        self.proxies = []
        self._load_proxies()
        logger.info(f"✅ YouTube proxy downloader initialized with {len(self.proxies)} proxies")

    def _load_proxies(self):
        """Load free SOCKS5 proxies from public API."""
        try:
            # Get free proxies from proxy list API
            response = requests.get(
                "https://api.proxyscrape.com/v3/free-proxy-list/get?request=displayproxies&protocol=socks5&timeout=5000&proxy_format=protocolipport&format=text",
                timeout=10
            )

            if response.status_code == 200:
                proxy_list = response.text.strip().split('\n')
                self.proxies = [p.strip() for p in proxy_list if p.strip()]
                logger.info(f"Loaded {len(self.proxies)} proxies")
            else:
                logger.warning("Failed to load proxies, will work without proxy")
        except Exception as e:
            logger.warning(f"Error loading proxies: {e}, will work without proxy")

    def _get_random_proxy(self) -> Optional[str]:
        """Get random proxy from list."""
        if not self.proxies:
            return None
        return random.choice(self.proxies)

    async def download(self, url: str, mode: str, downloads_path: Path) -> Optional[Dict]:
        """
        Download YouTube video/audio using yt-dlp with proxy rotation.

        Args:
            url: YouTube URL
            mode: 'audio' or 'video'
            downloads_path: Directory to save files

        Returns:
            Dict with file info or None
        """
        file_id = str(uuid.uuid4())[:8]
        downloads_path.mkdir(parents=True, exist_ok=True)

        # Try with proxy first, then without
        attempts = [
            ("with proxy", self._get_random_proxy()),
            ("without proxy", None),
        ]

        for attempt_name, proxy in attempts:
            try:
                logger.info(f"Attempting download {attempt_name}: {url}")
                result = await self._download_with_config(url, mode, file_id, downloads_path, proxy)
                if result:
                    return result
            except Exception as e:
                logger.warning(f"Download failed {attempt_name}: {e}")
                continue

        logger.error(f"All download attempts failed for {url}")
        return None

    async def _download_with_config(
        self, url: str, mode: str, file_id: str, downloads_path: Path, proxy: Optional[str]
    ) -> Optional[Dict]:
        """Download with specific configuration."""

        # Check for cookies file
        from bot.config.settings import settings
        cookies_path = settings.BASE_DIR / 'cookies.txt'
        has_cookies = cookies_path.exists()

        ydl_opts = {
            'outtmpl': str(downloads_path / f"{file_id}.%(ext)s"),
            'quiet': True,
            'no_warnings': True,
            'socket_timeout': 30,

            # Anti-bot headers
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',

            'http_headers': {
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-us,en;q=0.5',
                'Sec-Fetch-Mode': 'navigate',
            },

            # YouTube mobile client (less detection)
            'extractor_args': {
                'youtube': {
                    'player_client': ['android', 'ios'],
                    'skip': ['hls', 'dash'],
                    'player_skip': ['webpage', 'configs'],
                }
            },

            'retries': 3,
            'fragment_retries': 3,
            'no_check_certificates': True,
            'geo_bypass': True,
        }

        # ✅ Add cookies if available (critical for avoiding bot detection!)
        if has_cookies:
            ydl_opts['cookiefile'] = str(cookies_path)
            logger.info(f"Using cookies with proxy downloader")

        # Add proxy if available
        if proxy:
            ydl_opts['proxy'] = proxy
            logger.info(f"Using proxy: {proxy}")

        # Format selection based on mode
        if mode == "audio":
            ydl_opts['format'] = 'bestaudio/best'
        else:
            # Very flexible video format
            ydl_opts['format'] = 'best[height<=480]/best[height<=720]/best'

        loop = asyncio.get_event_loop()

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Extract info
            info = await loop.run_in_executor(
                None,
                lambda: ydl.extract_info(url, download=True)
            )

            if not info:
                return None

            # Find downloaded file
            files = list(downloads_path.glob(f"{file_id}.*"))
            files = [f for f in files if f.suffix not in ['.part', '.tmp', '.ytdl']]

            if not files:
                logger.error(f"No file found after download")
                return None

            file_path = files[0]
            title = info.get('title', 'YouTube media')

            return {
                "file_path": str(file_path),
                "title": title[:100],
                "duration": info.get('duration', 0),
                "file_id": file_id,
                "ext": file_path.suffix[1:],
            }
