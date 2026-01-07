# bot/config/settings.py
from dataclasses import dataclass, field
from pathlib import Path
from typing import Set
import os
from dotenv import load_dotenv

load_dotenv()


def _get_admin_ids() -> Set[int]:
    """Parse admin user IDs from environment variable."""
    admin_ids_str = os.getenv("ADMIN_USER_IDS", "")
    if not admin_ids_str:
        return set()
    return set(int(uid) for uid in admin_ids_str.split(",") if uid.strip())


@dataclass
class Settings:
    """Application configuration from environment variables."""

    # Base directory (project root)
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent

    # Bot credentials
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

    # Redis configuration
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")

    # Rate limiting
    RATE_LIMIT_REQUESTS: int = int(os.getenv("RATE_LIMIT_REQUESTS", "10"))
    RATE_LIMIT_WINDOW: int = int(os.getenv("RATE_LIMIT_WINDOW", "300"))

    # File constraints
    MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
    MAX_DURATION_SECONDS: int = int(os.getenv("MAX_DURATION_SECONDS", "600"))
    MAX_VIDEO_DURATION: int = int(os.getenv("MAX_VIDEO_DURATION", "300"))

    # Paths
    DOWNLOADS_PATH: Path = Path(os.getenv("DOWNLOADS_PATH", "./downloads"))
    LOGS_PATH: Path = Path(os.getenv("LOGS_PATH", "./logs"))

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Admin users (comma-separated IDs)
    ADMIN_USER_IDS: Set[int] = field(default_factory=_get_admin_ids)

    # Download configuration
    DOWNLOAD_TIMEOUT: int = int(os.getenv("DOWNLOAD_TIMEOUT", "300"))
    MAX_CONCURRENT_DOWNLOADS: int = int(os.getenv("MAX_CONCURRENT_DOWNLOADS", "3"))

    # Cleanup settings
    FILE_CLEANUP_INTERVAL: int = int(os.getenv("FILE_CLEANUP_INTERVAL", "300"))
    FILE_MAX_AGE: int = int(os.getenv("FILE_MAX_AGE", "300"))

    def __post_init__(self):
        """Validate and create necessary directories."""
        if not self.BOT_TOKEN:
            raise ValueError("BOT_TOKEN environment variable is required")

        self.DOWNLOADS_PATH.mkdir(parents=True, exist_ok=True)
        self.LOGS_PATH.mkdir(parents=True, exist_ok=True)


settings = Settings()