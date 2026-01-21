"""YouTube downloader using RapidAPI YT-API - direct download links."""
import asyncio
import logging
import uuid
import os
import requests
from pathlib import Path
from typing import Optional, Dict

logger = logging.getLogger(__name__)

# pytubefix OAuth import (fallback)
try:
    from pytubefix import YouTube
    PYTUBEFIX_AVAILABLE = True
    logger.info("✅ pytubefix imported successfully")
except ImportError:
    PYTUBEFIX_AVAILABLE = False
    logger.warning("⚠️ pytubefix not available - OAuth fallback disabled")


class RapidAPIYouTubeDownloader:
    """
    Download YouTube using YT-API from RapidAPI.

    API: https://rapidapi.com/ytjar/api/yt-api
    Features:
    - Direct download URLs (no 404 issues!)
    - Audio + Video support
    - Fast and reliable
    - OAuth fallback for both audio and video

    Cost: Free tier available
    """

    def __init__(self):
        # Get RapidAPI key from manager or environment
        from bot.utils.api_keys_manager import api_keys_manager

        self.api_key = api_keys_manager.get_active_key("youtube_music")

        # Fallback to environment variables
        if not self.api_key:
            self.api_key = os.getenv("RAPIDAPI_YOUTUBE_KEY") or os.getenv("RAPIDAPI_KEY", "")

        if not self.api_key:
            logger.warning("⚠️ RAPIDAPI_YOUTUBE_KEY not found - will use OAuth fallback")
        else:
            logger.info("✅ RapidAPI YT-API downloader initialized")

        # YT-API endpoint
        self.api_url = "https://yt-api.p.rapidapi.com/dl"

        # OAuth token file path
        self.oauth_token_path = Path.home() / ".cache" / "pytubefix" / "yt_oauth_token.json"

    async def download(self, url: str, mode: str, downloads_path: Path) -> Optional[Dict]:
        """
        Download YouTube video/audio using YT-API.

        Args:
            url: YouTube URL
            mode: 'audio' or 'video'
            downloads_path: Directory to save files

        Returns:
            Dict with download info or None
        """
        file_id = str(uuid.uuid4())[:8]
        loop = asyncio.get_event_loop()

        try:
            if mode == "audio":
                return await self._download_audio(url, file_id, loop, downloads_path)
            else:
                return await self._download_video(url, file_id, loop, downloads_path)

        except Exception as e:
            logger.error(f"Download error: {e}")
            logger.exception("Full traceback:")
            return None

    async def _download_audio(self, url: str, file_id: str, loop, downloads_path: Path) -> Optional[Dict]:
        """Download audio using YT-API with OAuth fallback."""

        # ✅ Agar API kalit bo'lmasa, darhol OAuth ga o'tish
        if not self.api_key:
            logger.warning("⚠️ No RapidAPI key - using pytubefix OAuth directly")
            return await self._pytubefix_fallback_audio(url, file_id, loop, downloads_path)

        # Extract video ID from URL
        video_id = self._extract_video_id(url)
        if not video_id:
            logger.error(f"Could not extract video ID from {url}")
            return None

        logger.info(f"📡 Requesting YT-API audio for video ID: {video_id}")

        # YT-API headers
        headers = {
            "X-RapidAPI-Key": self.api_key,
            "X-RapidAPI-Host": "yt-api.p.rapidapi.com"
        }

        # Query parameters for audio (mp3)
        params = {
            "id": video_id,
            "geo": "US"  # Optional: bypass geo-restrictions
        }

        # Call YT-API
        response = await loop.run_in_executor(
            None,
            lambda: requests.get(
                self.api_url,
                headers=headers,
                params=params,
                timeout=30
            )
        )

        if response.status_code != 200:
            logger.error(f"YT-API error: {response.status_code} - {response.text[:200]}")
            # ⚠️ Fallback to pytubefix OAuth
            logger.warning("⚠️ RapidAPI failed, trying pytubefix OAuth fallback...")
            return await self._pytubefix_fallback_audio(url, file_id, loop, downloads_path)

        data = response.json()

        # Check if API returned error
        if not data.get("status") == "ok":
            error_msg = data.get("msg", "Unknown error")
            logger.error(f"YT-API failed: {error_msg}")
            # ⚠️ Fallback to pytubefix OAuth
            logger.warning("⚠️ RapidAPI failed, trying pytubefix OAuth fallback...")
            return await self._pytubefix_fallback_audio(url, file_id, loop, downloads_path)

        # Get audio formats
        formats = data.get("formats", [])

        # Find best audio format (prefer m4a or mp3)
        audio_url = None
        title = data.get("title", "YouTube Audio")
        duration = data.get("duration", 0)

        # Priority: m4a > mp3 > any audio
        for fmt in formats:
            if fmt.get("hasAudio") and not fmt.get("hasVideo"):
                # Audio-only format
                audio_url = fmt.get("url")
                ext = fmt.get("ext", "m4a")
                logger.info(f"✅ Found audio format: {ext} - {fmt.get('quality', 'unknown')}")
                break

        # Fallback: get adaptive formats (audio stream)
        if not audio_url:
            adaptiveFormats = data.get("adaptiveFormats", [])
            for fmt in adaptiveFormats:
                if fmt.get("hasAudio") and not fmt.get("hasVideo"):
                    audio_url = fmt.get("url")
                    ext = fmt.get("ext", "m4a")
                    logger.info(f"✅ Found adaptive audio: {ext}")
                    break

        if not audio_url:
            logger.error("No audio URL found in YT-API response")
            return None

        logger.info(f"✅ YT-API audio ready: {title[:50]}")

        # ✅ Return direct URL - Telegram will download it
        return {
            "file_path": None,  # No local file
            "direct_url": audio_url,  # Direct download URL
            "title": title[:100],
            "duration": duration,
            "file_id": file_id,
            "ext": ext if 'ext' in locals() else "m4a",
        }

    async def _download_video(self, url: str, file_id: str, loop, downloads_path: Path) -> Optional[Dict]:
        """Download video using YT-API with OAuth fallback."""

        # ✅ Agar API kalit bo'lmasa, darhol OAuth ga o'tish (Shorts uchun!)
        if not self.api_key:
            logger.warning("⚠️ No RapidAPI key - using pytubefix OAuth directly for VIDEO")
            return await self._pytubefix_fallback_video(url, file_id, loop, downloads_path)

        video_id = self._extract_video_id(url)
        if not video_id:
            logger.error(f"Could not extract video ID from {url}")
            return None

        logger.info(f"📡 Requesting YT-API video for video ID: {video_id}")

        headers = {
            "X-RapidAPI-Key": self.api_key,
            "X-RapidAPI-Host": "yt-api.p.rapidapi.com"
        }

        params = {
            "id": video_id,
            "geo": "US"
        }

        response = await loop.run_in_executor(
            None,
            lambda: requests.get(
                self.api_url,
                headers=headers,
                params=params,
                timeout=30
            )
        )

        if response.status_code != 200:
            logger.error(f"YT-API video error: {response.status_code}")
            # ⚠️ Fallback to pytubefix OAuth
            logger.warning("⚠️ RapidAPI failed, trying pytubefix OAuth fallback for VIDEO...")
            return await self._pytubefix_fallback_video(url, file_id, loop, downloads_path)

        data = response.json()

        if not data.get("status") == "ok":
            error_msg = data.get("msg", "Unknown error")
            logger.error(f"YT-API failed: {error_msg}")
            # ⚠️ Fallback to pytubefix OAuth
            logger.warning("⚠️ RapidAPI failed, trying pytubefix OAuth fallback for VIDEO...")
            return await self._pytubefix_fallback_video(url, file_id, loop, downloads_path)

        # Get video formats (prefer 720p or 480p)
        formats = data.get("formats", [])

        video_url = None
        title = data.get("title", "YouTube Video")
        duration = data.get("duration", 0)

        # Priority: 720p > 480p > 360p
        quality_priority = ["720p", "480p", "360p"]

        for quality in quality_priority:
            for fmt in formats:
                if fmt.get("qualityLabel") == quality and fmt.get("hasVideo") and fmt.get("hasAudio"):
                    video_url = fmt.get("url")
                    logger.info(f"✅ Found video format: {quality}")
                    break
            if video_url:
                break

        # Fallback to first available format with video+audio
        if not video_url:
            for fmt in formats:
                if fmt.get("hasVideo") and fmt.get("hasAudio"):
                    video_url = fmt.get("url")
                    logger.info(f"✅ Using fallback video format")
                    break

        if not video_url:
            logger.error("No video URL found in YT-API response")
            return None

        logger.info(f"✅ YT-API video ready: {title[:50]}")

        # ✅ Return direct URL
        return {
            "file_path": None,
            "direct_url": video_url,
            "title": title[:100],
            "duration": duration,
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

    async def _pytubefix_fallback_audio(self, url: str, file_id: str, loop, downloads_path: Path) -> Optional[Dict]:
        """
        Fallback method using pytubefix with OAuth 2.0.
        Bypasses YouTube's PoToken and Sign-in Check restrictions.

        OAuth cache avtomatik ~/.cache/pytubefix/ da saqlanadi.
        """
        if not PYTUBEFIX_AVAILABLE:
            logger.error("⚠️ pytubefix not installed - cannot use OAuth fallback")
            return None

        try:
            logger.info("🔐 Using pytubefix OAuth fallback for YouTube AUDIO download...")

            # Initialize YouTube with OAuth
            def download_audio():
                # ✅ Token faylini aniq ko'rsatish
                token_file = str(self.oauth_token_path) if self.oauth_token_path.exists() else None

                yt = YouTube(
                    url,
                    use_oauth=True,
                    allow_oauth_cache=True,
                    token_file=token_file  # ✅ Token faylini aniq berish
                )

                logger.info(f"📹 Video topildi: {yt.title}")

                # Get audio stream
                audio_stream = yt.streams.get_audio_only()

                if not audio_stream:
                    # Fallback: boshqa audio formatni topish
                    audio_stream = yt.streams.filter(only_audio=True).first()

                if not audio_stream:
                    logger.error("❌ No audio stream found")
                    return None

                logger.info("⬇️ Faylni yuklab olmoqda...")

                # Faylni downloads_path ga yuklab olish
                out_file = audio_stream.download(output_path=str(downloads_path))

                logger.info(f"✅ Fayl yuklandi: {out_file}")

                return {
                    'file_path': out_file,
                    'title': yt.title,
                    'duration': yt.length
                }

            # Run in executor to avoid blocking
            result = await loop.run_in_executor(None, download_audio)

            if not result:
                return None

            logger.info(f"✅ pytubefix OAuth success: {result['title'][:50]}")

            return {
                "file_path": result['file_path'],
                "direct_url": None,  # Diskdan yuboriladi
                "title": result['title'][:100],
                "duration": result['duration'],
                "file_id": file_id,
                "ext": "m4a",
            }

        except Exception as e:
            logger.error(f"❌ pytubefix OAuth fallback (audio) failed: {e}")
            logger.exception("Full traceback:")
            return None

    async def _pytubefix_fallback_video(self, url: str, file_id: str, loop, downloads_path: Path) -> Optional[Dict]:
        """
        Fallback method using pytubefix with OAuth 2.0 for VIDEO (Shorts).
        Bypasses YouTube's PoToken and Sign-in Check restrictions.

        OAuth cache avtomatik ~/.cache/pytubefix/ da saqlanadi.

        Faylni diskga yuklab oladi - Shorts uchun ham ishlaydi!
        """
        if not PYTUBEFIX_AVAILABLE:
            logger.error("⚠️ pytubefix not installed - cannot use OAuth fallback")
            return None

        try:
            logger.info("🔐 Using pytubefix OAuth fallback for YouTube VIDEO download (Shorts compatible)...")

            # Initialize YouTube with OAuth
            def download_video():
                # ✅ Token faylini aniq ko'rsatish
                token_file = str(self.oauth_token_path) if self.oauth_token_path.exists() else None

                yt = YouTube(
                    url,
                    use_oauth=True,
                    allow_oauth_cache=True,
                    token_file=token_file  # ✅ Token faylini aniq berish
                )

                logger.info(f"📹 Video topildi: {yt.title}")

                # Get video stream (progressive - audio + video birga)
                # Shorts uchun 720p yoki eng yaxshi sifat
                video_stream = yt.streams.filter(
                    progressive=True,
                    file_extension='mp4'
                ).order_by('resolution').desc().first()

                if not video_stream:
                    # Fallback: boshqa video formatni topish
                    logger.warning("⚠️ Progressive stream not found, trying adaptive...")
                    video_stream = yt.streams.filter(file_extension='mp4').first()

                if not video_stream:
                    logger.error("❌ No video stream found")
                    return None

                logger.info(f"⬇️ Video yuklab olmoqda... ({video_stream.resolution or 'unknown'})")

                # Faylni downloads_path ga yuklab olish
                out_file = video_stream.download(output_path=str(downloads_path))

                logger.info(f"✅ Video yuklandi: {out_file}")

                return {
                    'file_path': out_file,
                    'title': yt.title,
                    'duration': yt.length
                }

            # Run in executor to avoid blocking
            result = await loop.run_in_executor(None, download_video)

            if not result:
                return None

            logger.info(f"✅ pytubefix OAuth video success: {result['title'][:50]}")

            return {
                "file_path": result['file_path'],
                "direct_url": None,  # Diskdan yuboriladi
                "title": result['title'][:100],
                "duration": result['duration'],
                "file_id": file_id,
                "ext": "mp4",
            }

        except Exception as e:
            logger.error(f"❌ pytubefix OAuth fallback (video) failed: {e}")
            logger.exception("Full traceback:")
            return None