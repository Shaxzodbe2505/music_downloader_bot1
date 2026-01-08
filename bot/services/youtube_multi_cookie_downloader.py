"""YouTube downloader with multiple cookies + IPv6 rotation - evades all blocks!"""
import asyncio
import logging
import uuid
import random
import time
import glob
from pathlib import Path
from typing import Optional, Dict, List
import yt_dlp

logger = logging.getLogger(__name__)


class YouTubeMultiCookieDownloader:
    """
    Download YouTube with rotating cookies + IPv6 IPs.

    Strategy:
    1. Use different cookies file for each request (random selection)
    2. Use different IPv6 address for each request
    3. Add random delays between requests (human-like behavior)
    4. Fallback to next cookie if one fails
    """

    def __init__(self):
        from bot.config.settings import settings
        self.base_dir = settings.BASE_DIR

        # Load all available cookies files
        self.cookies_files = self._load_cookies_files()

        # Get available IPv6 addresses
        self.ipv6_addresses = self._get_ipv6_addresses()

        logger.info(f"✅ Multi-cookie downloader: {len(self.cookies_files)} cookies, {len(self.ipv6_addresses)} IPv6s")

    def _load_cookies_files(self) -> List[Path]:
        """Load all cookies*.txt files from base directory."""
        cookies_pattern = str(self.base_dir / "cookies*.txt")
        cookies_files = [Path(f) for f in glob.glob(cookies_pattern)]

        if not cookies_files:
            logger.warning("⚠️ No cookies files found! Create cookies1.txt, cookies2.txt, etc.")

        return cookies_files

    def _get_ipv6_addresses(self) -> List[str]:
        """
        Get available IPv6 addresses from system.

        Digital Ocean droplets have multiple IPv6 addresses.
        Format: 2604:a880:400:d0::1234:5001
        """
        import subprocess

        ipv6_list = []

        try:
            # Get IPv6 addresses from network interface
            result = subprocess.run(
                ['ip', '-6', 'addr', 'show', 'scope', 'global'],
                capture_output=True,
                text=True,
                timeout=5
            )

            # Parse output
            for line in result.stdout.split('\n'):
                if 'inet6' in line and 'scope global' in line:
                    # Extract IPv6 address
                    parts = line.strip().split()
                    if len(parts) >= 2:
                        ipv6 = parts[1].split('/')[0]  # Remove /64 suffix
                        ipv6_list.append(ipv6)

        except Exception as e:
            logger.warning(f"Could not get IPv6 addresses: {e}")

        # If no IPv6 found, return empty list (will use default)
        return ipv6_list

    def _get_random_cookie_file(self) -> Optional[Path]:
        """Get random cookies file from available list."""
        if not self.cookies_files:
            return None
        return random.choice(self.cookies_files)

    def _get_random_ipv6(self) -> Optional[str]:
        """Get random IPv6 address from available list."""
        if not self.ipv6_addresses:
            return None
        return random.choice(self.ipv6_addresses)

    async def download(self, url: str, mode: str, downloads_path: Path) -> Optional[Dict]:
        """
        Download YouTube video/audio with cookie + IP rotation.

        Args:
            url: YouTube URL
            mode: 'audio' or 'video'
            downloads_path: Directory to save files

        Returns:
            Dict with file info or None
        """
        file_id = str(uuid.uuid4())[:8]
        downloads_path.mkdir(parents=True, exist_ok=True)

        # Try with multiple cookies (up to 3 attempts)
        for attempt in range(3):
            try:
                # Random delay (1-3 seconds) - look human
                if attempt > 0:
                    delay = random.uniform(2, 4)
                    logger.info(f"Waiting {delay:.1f}s before retry...")
                    await asyncio.sleep(delay)

                # Get random cookie and IPv6
                cookie_file = self._get_random_cookie_file()
                ipv6 = self._get_random_ipv6()

                logger.info(f"Attempt {attempt + 1}: cookie={cookie_file.name if cookie_file else 'none'}, ipv6={ipv6 or 'default'}")

                result = await self._download_with_config(
                    url, mode, file_id, downloads_path, cookie_file, ipv6
                )

                if result:
                    return result

            except Exception as e:
                logger.warning(f"Download attempt {attempt + 1} failed: {e}")
                continue

        logger.error(f"All download attempts failed for {url}")
        return None

    async def _download_with_config(
        self,
        url: str,
        mode: str,
        file_id: str,
        downloads_path: Path,
        cookie_file: Optional[Path],
        ipv6: Optional[str]
    ) -> Optional[Dict]:
        """Download with specific cookie + IPv6 configuration."""

        ydl_opts = {
            'outtmpl': str(downloads_path / f"{file_id}.%(ext)s"),
            'quiet': True,
            'no_warnings': True,
            'socket_timeout': 30,

            # Anti-bot headers
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',

            'http_headers': {
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-us,en;q=0.5',
                'Sec-Fetch-Mode': 'navigate',
            },

            # YouTube mobile client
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

        # Add cookies if available
        if cookie_file and cookie_file.exists():
            ydl_opts['cookiefile'] = str(cookie_file)
            logger.info(f"Using cookies: {cookie_file.name}")

        # Add IPv6 source address if available
        if ipv6:
            ydl_opts['source_address'] = ipv6
            logger.info(f"Using IPv6: {ipv6}")

        # Format selection
        if mode == "audio":
            ydl_opts['format'] = 'bestaudio/best'
        else:
            ydl_opts['format'] = 'best[height<=480]/best[height<=720]/best'

        loop = asyncio.get_event_loop()

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Extract info and download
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
