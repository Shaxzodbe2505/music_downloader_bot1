# bot/models/user_preferences.py
from dataclasses import dataclass
from typing import Optional


@dataclass
class UserPreferences:
    user_id: int
    default_format: str = "audio"  # audio or video
    audio_quality: str = "192k"  # 128k, 192k, 320k
    video_quality: str = "720p"  # 480p, 720p, 1080p
    auto_delete: bool = True
    language: str = "en"

    # Store in Redis
    def to_dict(self) -> dict:
        return {
            "default_format": self.default_format,
            "audio_quality": self.audio_quality,
            "video_quality": self.video_quality,
            "auto_delete": self.auto_delete,
            "language": self.language,
        }