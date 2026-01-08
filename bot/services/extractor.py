# bot/services/extractor.py
"""Media extraction service - Telegram channels + YouTube Music fallback."""
import asyncio
import logging
from typing import Dict, Optional, List
import yt_dlp
from ytmusicapi import YTMusic
from bot.services.scrapingbee_search import ScrapingBeeSearch
from bot.services.telethon_music_search import TelethonMusicSearch

logger = logging.getLogger(__name__)


class MediaExtractor:
    """Extract media information - using YouTube Music for searches."""

    def __init__(self):
        # Check for cookies file
        from bot.config.settings import settings
        cookies_path = settings.BASE_DIR / 'cookies.txt'
        has_cookies = cookies_path.exists()

        self.opts = {
            'quiet': True,
            'no_warnings': True,
            'socket_timeout': 15,
            'extract_flat': 'in_playlist',
            'skip_download': True,
            'no_check_certificates': True,

            # ✅ Anti-bot detection headers
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'referer': 'https://www.youtube.com/',

            # ✅ Additional headers
            'http_headers': {
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-us,en;q=0.5',
                'Sec-Fetch-Mode': 'navigate',
            },

            # ✅ YouTube specific - use mobile client (less bot detection)
            'extractor_args': {
                'youtube': {
                    'player_client': ['android', 'ios', 'mweb'],  # Mobile bypasses bot check
                    'skip': ['hls', 'dash'],
                    'player_skip': ['webpage', 'configs'],
                },
                'instagram': {
                    'skip': ['login'],  # Skip login requirement for Instagram
                }
            },

            # ✅ Force IPv4
            'force_ipv4': True,
        }

        # ✅ Add cookies only for YouTube (Instagram works without cookies)
        if has_cookies:
            self.opts['cookiefile'] = str(cookies_path)
            logger.info(f"✅ Extractor using cookies: {cookies_path}")
        else:
            logger.info("ℹ️ Extractor: No cookies.txt - Instagram will work, YouTube may have issues")

        # Initialize Telethon search (primary - Telegram channels, no blocks!)
        try:
            self.telethon = TelethonMusicSearch()
            logger.info("✅ Telethon music search initialized (primary)")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Telethon: {e}")
            self.telethon = None

        # Initialize YouTube Music API (fallback)
        try:
            self.ytmusic = YTMusic()
            logger.info("✅ YouTube Music API initialized (fallback)")
        except Exception as e:
            logger.error(f"❌ Failed to initialize YouTube Music API: {e}")
            self.ytmusic = None

    async def extract_info(self, url: str) -> Optional[Dict]:
        """
        Extract information from URL without downloading.

        Args:
            url: Media URL to extract info from

        Returns:
            Dictionary with media information or None if failed
        """
        loop = asyncio.get_event_loop()

        try:
            with yt_dlp.YoutubeDL(self.opts) as ydl:
                info = await loop.run_in_executor(
                    None,
                    lambda: ydl.extract_info(url, download=False)
                )

                if not info:
                    return None

                return {
                    "title": info.get("title", "Unknown"),
                    "duration": info.get("duration", 0),
                    "thumbnail": info.get("thumbnail"),
                    "url": info.get("webpage_url", url),
                    "uploader": info.get("uploader", "Unknown"),
                    "view_count": info.get("view_count", 0),
                    "formats": len(info.get("formats", [])),
                }

        except Exception as e:
            logger.error(f"Info extraction error for {url}: {str(e)}")
            return None

    async def search(self, query: str, max_results: int = 5) -> List[Dict]:
        """
        Search for music - Telegram channels first, then YouTube Music.

        Args:
            query: Search query string
            max_results: Maximum number of results to return

        Returns:
            List of dictionaries with search results
        """
        # ✅ Priority 1: Telethon Telegram channels (no blocks, instant!)
        if self.telethon and self.telethon.client:
            try:
                # Start Telethon if not started
                if not self.telethon.client.is_connected():
                    await self.telethon.start()

                results = await self.telethon.search(query, max_results)
                if results:
                    logger.info(f"📱 Telegram channels: '{query}' - {len(results)} results")
                    return results
                else:
                    logger.warning(f"Telegram returned 0 results for '{query}', trying fallback")
            except Exception as e:
                logger.warning(f"Telethon error: {e}, trying fallback")

        # Priority 2: YouTube Music API (works well for music)
        if self.ytmusic:
            try:
                results = await self._ytmusic_search(query, max_results)
                if results:
                    logger.info(f"🎵 YouTube Music: '{query}' - {len(results)} songs")
                    return results
                else:
                    logger.warning(f"YouTube Music returned 0 results for '{query}', using last fallback")
            except Exception as e:
                logger.warning(f"YouTube Music error: {e}, using last fallback")

        # Priority 3: yt-dlp search (last resort)
        return await self._fallback_search(query, max_results)

    async def _ytmusic_search(self, query: str, max_results: int) -> List[Dict]:
        """
        YouTube Music API search implementation.

        Args:
            query: Search query
            max_results: Max results

        Returns:
            List of results
        """
        loop = asyncio.get_event_loop()

        # ✅ YouTube Music API - Returns ONLY songs!
        search_results = await loop.run_in_executor(
            None,
            lambda: self.ytmusic.search(query, filter="songs", limit=max_results * 2)
        )

        if not search_results:
            return []

        results = []
        for item in search_results:
            try:
                # YouTube Music returns songs with videoId
                video_id = item.get('videoId')
                if not video_id:
                    continue

                # Build YouTube URL from video ID
                url = f"https://www.youtube.com/watch?v={video_id}"

                # Get title and artist
                title = item.get('title', 'Unknown')
                artists = item.get('artists', [])
                artist_name = artists[0].get('name', 'Unknown') if artists else 'Unknown'

                # Duration (in seconds)
                duration_text = item.get('duration', '0:00')
                duration = self._parse_duration(duration_text)

                # ✅ Safety filter: only 1-10 minute songs (most music)
                if duration < 60 or duration > 600:
                    logger.debug(f"⏭️ Filtered: {title} - {artist_name} ({duration}s)")
                    continue

                # Get thumbnail
                thumbnails = item.get('thumbnails', [])
                thumbnail = thumbnails[-1].get('url') if thumbnails else None

                results.append({
                    "title": f"{title} - {artist_name}",
                    "url": url,
                    "duration": duration,
                    "thumbnail": thumbnail,
                    "uploader": artist_name,
                })

                # Stop when we have enough
                if len(results) >= max_results:
                    break

            except Exception as e:
                logger.warning(f"Error processing YT Music result: {e}")
                continue

        return results

    def _parse_duration(self, duration_text: str) -> int:
        """
        Parse duration string (MM:SS or H:MM:SS) to seconds.

        Args:
            duration_text: Duration string like "3:45" or "1:23:45"

        Returns:
            Duration in seconds
        """
        try:
            parts = duration_text.split(':')
            if len(parts) == 2:  # MM:SS
                return int(parts[0]) * 60 + int(parts[1])
            elif len(parts) == 3:  # H:MM:SS
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
            return 0
        except:
            return 0

    async def _fallback_search(self, query: str, max_results: int = 5) -> List[Dict]:
        """
        Fallback search using yt-dlp with music-focused filters.
        Used when YouTube Music API fails.

        Args:
            query: Search query
            max_results: Maximum results

        Returns:
            List of search results (music only)
        """
        # Search with more results to account for filtering
        search_url = f"ytsearch{max_results * 4}:{query}"

        loop = asyncio.get_event_loop()

        try:
            with yt_dlp.YoutubeDL(self.opts) as ydl:
                info = await loop.run_in_executor(
                    None,
                    lambda: ydl.extract_info(search_url, download=False)
                )

                if not info or "entries" not in info:
                    logger.warning(f"No entries found for '{query}'")
                    return []

                results = []
                for entry in info["entries"]:
                    if not entry:
                        continue

                    duration = entry.get("duration", 0)
                    title = entry.get("title", "").lower()

                    # More lenient duration filter: 30s - 12 minutes
                    # (some songs are shorter, some live versions longer)
                    if duration < 30 or duration > 720:
                        logger.debug(f"Duration filter: {entry.get('title')} ({duration}s)")
                        continue

                    # Exclude non-music keywords (less strict for fallback)
                    exclude_keywords = [
                        'podcast', 'interview', 'trailer',
                        'teaser', 'news', 'episode', 'gameplay',
                        'walkthrough', 'tutorial', 'full movie', 'full album',
                        'qism', 'seriya', 'film'
                    ]

                    if any(keyword in title for keyword in exclude_keywords):
                        logger.debug(f"Keyword filter: {entry.get('title')}")
                        continue

                    results.append({
                        "title": entry.get("title", "Unknown"),
                        "url": entry.get("webpage_url", entry.get("url")),
                        "duration": duration,
                        "thumbnail": entry.get("thumbnail"),
                        "uploader": entry.get("uploader", "Unknown"),
                    })

                    if len(results) >= max_results:
                        break

                logger.info(f"🔍 Fallback search: '{query}' - {len(results)} results found")
                return results

        except Exception as e:
            logger.error(f"Fallback search error for '{query}': {str(e)}")
            return []
