# bot/utils/channel_manager.py
"""Channel subscription manager - dynamically manage required channels."""

import json
import logging
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from aiogram import Bot
from aiogram.types import Chat

logger = logging.getLogger(__name__)


@dataclass
class RequiredChannel:
    """Required channel data structure."""
    channel_id: int
    channel_username: str
    channel_title: str
    added_by: int
    is_active: bool = True

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)


class ChannelManager:
    """Manage required channels for subscription checks."""

    def __init__(self, data_file: str = "data/channels.json"):
        """Initialize channel manager."""
        self.data_file = Path(data_file)
        self.channels: List[RequiredChannel] = []
        self._ensure_data_file()
        self.load_channels()

    def _ensure_data_file(self):
        """Ensure data directory and file exist."""
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.data_file.exists():
            self.data_file.write_text("[]", encoding="utf-8")
            logger.info(f"Created channels data file: {self.data_file}")

    def load_channels(self):
        """Load channels from JSON file."""
        try:
            data = json.loads(self.data_file.read_text(encoding="utf-8"))
            self.channels = [
                RequiredChannel(**channel) for channel in data
            ]
            logger.info(f"Loaded {len(self.channels)} channels")
        except Exception as e:
            logger.error(f"Error loading channels: {e}")
            self.channels = []

    def save_channels(self):
        """Save channels to JSON file."""
        try:
            data = [channel.to_dict() for channel in self.channels]
            self.data_file.write_text(
                json.dumps(data, indent=2, ensure_ascii=False),
                encoding="utf-8"
            )
            logger.info(f"Saved {len(self.channels)} channels")
        except Exception as e:
            logger.error(f"Error saving channels: {e}")

    def get_active_channels(self) -> List[RequiredChannel]:
        """Get only active channels."""
        return [ch for ch in self.channels if ch.is_active]

    def get_all_channels(self) -> List[RequiredChannel]:
        """Get all channels (active and inactive)."""
        return self.channels

    def add_channel(
        self,
        channel_id: int,
        channel_username: str,
        channel_title: str,
        added_by: int
    ) -> Optional[RequiredChannel]:
        """
        Add new required channel.

        Returns:
            RequiredChannel if added successfully, None if already exists
        """
        # Check if already exists
        for channel in self.channels:
            if channel.channel_id == channel_id:
                logger.warning(f"Channel {channel_id} already exists")
                return None

        # Create new channel
        new_channel = RequiredChannel(
            channel_id=channel_id,
            channel_username=channel_username,
            channel_title=channel_title,
            added_by=added_by,
            is_active=True
        )

        self.channels.append(new_channel)
        self.save_channels()

        logger.info(f"Added channel: {channel_username} ({channel_id})")
        return new_channel

    def remove_channel(self, channel_id: int) -> bool:
        """
        Remove channel by ID.

        Returns:
            True if removed, False if not found
        """
        for i, channel in enumerate(self.channels):
            if channel.channel_id == channel_id:
                removed = self.channels.pop(i)
                self.save_channels()
                logger.info(f"Removed channel: {removed.channel_username}")
                return True

        logger.warning(f"Channel {channel_id} not found")
        return False

    def toggle_channel(self, channel_id: int) -> Optional[bool]:
        """
        Toggle channel active status.

        Returns:
            New status if found, None if not found
        """
        for channel in self.channels:
            if channel.channel_id == channel_id:
                channel.is_active = not channel.is_active
                self.save_channels()
                logger.info(
                    f"Toggled channel {channel.channel_username}: "
                    f"active={channel.is_active}"
                )
                return channel.is_active

        logger.warning(f"Channel {channel_id} not found")
        return None

    def get_channel(self, channel_id: int) -> Optional[RequiredChannel]:
        """Get channel by ID."""
        for channel in self.channels:
            if channel.channel_id == channel_id:
                return channel
        return None

    def is_subscription_required(self) -> bool:
        """Check if subscription is required (has active channels)."""
        return len(self.get_active_channels()) > 0


# Global instance
channel_manager = ChannelManager()
