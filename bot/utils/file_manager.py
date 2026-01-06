# bot/utils/file_manager.py
import asyncio
import logging
from pathlib import Path
from datetime import datetime, timedelta
from bot.config.settings import settings

logger = logging.getLogger(__name__)


class FileManager:
    """Manage downloaded files and cleanup."""

    async def cleanup_old_files(self, max_age: int):
        """
        Remove files older than max_age seconds.

        Args:
            max_age: Maximum age of files in seconds
        """
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._cleanup_old_files_sync, max_age)

    def _cleanup_old_files_sync(self, max_age: int):
        """Synchronous cleanup of old files."""
        downloads_path = settings.DOWNLOADS_PATH

        if not downloads_path.exists():
            return

        now = datetime.now()
        cutoff_time = now - timedelta(seconds=max_age)

        deleted_count = 0
        for file_path in downloads_path.glob("*"):
            if not file_path.is_file():
                continue

            try:
                file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                if file_time < cutoff_time:
                    file_path.unlink()
                    deleted_count += 1
                    logger.debug(f"Deleted old file: {file_path.name}")
            except Exception as e:
                logger.error(f"Error deleting file {file_path}: {e}")

        if deleted_count > 0:
            logger.info(f"Cleaned up {deleted_count} old files")

    async def cleanup_all(self):
        """Remove all downloaded files."""
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._cleanup_all_sync)

    def _cleanup_all_sync(self):
        """Synchronous cleanup of all files."""
        downloads_path = settings.DOWNLOADS_PATH

        if not downloads_path.exists():
            return

        deleted_count = 0
        for file_path in downloads_path.glob("*"):
            if not file_path.is_file():
                continue

            try:
                file_path.unlink()
                deleted_count += 1
            except Exception as e:
                logger.error(f"Error deleting file {file_path}: {e}")

        if deleted_count > 0:
            logger.info(f"Deleted {deleted_count} files during cleanup")