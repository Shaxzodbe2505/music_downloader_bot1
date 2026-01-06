# bot/services/voice_recognizer.py
"""Voice processing service: identify song via AudD (no ffmpeg, no STT)."""
import os
import logging
from typing import Optional, Dict

import requests

logger = logging.getLogger(__name__)


class VoiceProcessor:
    """Identify song using AudD from Telegram OGG/OPUS voice files."""

    AUDD_API_URL = "https://api.audd.io/"
    AUDD_TIMEOUT = 30

    def __init__(self):
        self.audd_api_key = os.getenv("AUDD_API_KEY")
        if self.audd_api_key:
            logger.info("AudD API key found - song identification enabled")
        else:
            logger.info("AudD API key not found - voice recognition disabled")

    def identify_song(self, audio_path: str) -> Optional[Dict[str, str]]:
        """
        Identify song using AudD API with raw OGG/OPUS file.
        Returns dict {'artist': str, 'title': str} or None.
        """
        if not self.audd_api_key:
            logger.warning("AUDD_API_KEY is not set.")
            return None

        if not os.path.exists(audio_path):
            logger.error(f"Audio file not found: {audio_path}")
            return None

        try:
            with open(audio_path, "rb") as f:
                files = {"file": f}
                data = {
                    "api_token": self.audd_api_key,
                    "method": "recognize",
                    "return": "apple_music,spotify",
                }
                resp = requests.post(self.AUDD_API_URL, data=data, files=files, timeout=self.AUDD_TIMEOUT)
                resp.raise_for_status()
                payload = resp.json()
        except requests.exceptions.Timeout:
            logger.warning("AudD API request timed out")
            return None
        except requests.exceptions.RequestException as e:
            logger.warning(f"AudD API request failed: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected AudD error: {e}")
            return None

        if not isinstance(payload, dict):
            logger.warning("Invalid AudD response format")
            return None

        result = payload.get("result")
        if not result:
            logger.info("AudD could not identify the song")
            return None

        artist = (result.get("artist") or "").strip()
        title = (result.get("title") or "").strip()
        if artist or title:
            return {"artist": artist, "title": title}
        return None