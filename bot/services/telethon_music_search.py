"""Search and download music from Telegram channels using Telethon."""
import asyncio
import logging
import os
from typing import List, Dict, Optional
from telethon import TelegramClient
from telethon.tl.types import MessageMediaDocument, DocumentAttributeAudio

logger = logging.getLogger(__name__)


class TelethonMusicSearch:
    """Search music across Telegram public channels using MTProto API."""

    def __init__(self):
        # Get credentials from environment
        self.api_id = int(os.getenv("TELEGRAM_API_ID", "0"))
        self.api_hash = os.getenv("TELEGRAM_API_HASH", "")
        self.phone = os.getenv("TELEGRAM_PHONE", "")

        if not self.api_id or not self.api_hash:
            logger.error("❌ TELEGRAM_API_ID or TELEGRAM_API_HASH not configured")
            self.client = None
            return

        # Create Telethon client
        self.client = TelegramClient('music_bot_session', self.api_id, self.api_hash)

        # List of public music channels to search
        self.music_channels = [
            "@mp3_musikalar",
            "@uzbek_music_mp3",
            "@music_world_uz",
            "@top_music_uz",
            "@yangi_qoshiqlar",
            "@uzmusic_mp3",
            "@music_download_uz",
        ]

        logger.info(f"✅ Telethon music search initialized with {len(self.music_channels)} channels")

    async def start(self):
        """Start Telethon client."""
        if not self.client:
            return

        try:
            await self.client.start(phone=self.phone)
            logger.info("✅ Telethon client started")
        except Exception as e:
            logger.error(f"❌ Failed to start Telethon: {e}")

    async def stop(self):
        """Stop Telethon client."""
        if self.client:
            await self.client.disconnect()
            logger.info("Telethon client stopped")

    async def search(self, query: str, limit: int = 10) -> List[Dict]:
        """
        Search for music in Telegram channels.

        Args:
            query: Search query (song name)
            limit: Maximum results to return

        Returns:
            List of music results with file info
        """
        if not self.client or not self.client.is_connected():
            logger.error("Telethon client not connected")
            return []

        query_lower = query.lower()
        results = []

        for channel in self.music_channels:
            try:
                channel_results = await self._search_channel(channel, query_lower)
                results.extend(channel_results)

                # Stop if we have enough results
                if len(results) >= limit * 2:  # Get more, then filter
                    break

            except Exception as e:
                logger.warning(f"Error searching channel {channel}: {e}")
                continue

        # Sort by relevance
        results = sorted(results, key=lambda x: x.get('relevance', 0), reverse=True)

        logger.info(f"🔍 Telethon search: '{query}' - {len(results[:limit])} results from {len(self.music_channels)} channels")
        return results[:limit]

    async def _search_channel(self, channel_username: str, query: str) -> List[Dict]:
        """Search a specific channel for music matching query."""
        results = []

        try:
            # Get channel entity
            entity = await self.client.get_entity(channel_username)

            # Search through messages (last 200)
            async for message in self.client.iter_messages(entity, limit=200):
                # Check if message has audio
                if not message.media:
                    continue

                if not isinstance(message.media, MessageMediaDocument):
                    continue

                # Check if it's an audio file
                document = message.media.document
                is_audio = False
                audio_title = ""
                audio_performer = ""
                duration = 0

                for attr in document.attributes:
                    if isinstance(attr, DocumentAttributeAudio):
                        is_audio = True
                        audio_title = attr.title or ""
                        audio_performer = attr.performer or ""
                        duration = attr.duration or 0
                        break

                if not is_audio:
                    # Check file name
                    file_name = ""
                    for attr in document.attributes:
                        if hasattr(attr, 'file_name'):
                            file_name = attr.file_name or ""
                            break

                    # Check if file name suggests audio
                    if not any(ext in file_name.lower() for ext in ['.mp3', '.m4a', '.ogg', '.wav']):
                        continue

                    audio_title = file_name

                # Build title from available info
                title = ""
                if audio_performer and audio_title:
                    title = f"{audio_performer} - {audio_title}"
                elif audio_title:
                    title = audio_title
                elif message.message:
                    title = message.message[:100]
                else:
                    title = "Unknown"

                title_lower = title.lower()

                # Check if query matches
                if query not in title_lower:
                    continue

                # Calculate relevance
                relevance = 50
                if query in title_lower:
                    relevance = 100
                if title_lower.startswith(query):
                    relevance = 200

                results.append({
                    'title': title[:100],
                    'file_id': str(document.id),  # Use document ID
                    'access_hash': str(document.access_hash),  # Needed for download
                    'file_reference': document.file_reference,  # Needed for download
                    'duration': duration,
                    'file_size': document.size,
                    'channel': channel_username,
                    'message_id': message.id,
                    'relevance': relevance,
                    'mime_type': document.mime_type,
                })

        except Exception as e:
            logger.error(f"Error searching channel {channel_username}: {e}")

        return results

    async def download_audio(self, channel: str, message_id: int, file_path: str) -> bool:
        """
        Download audio file from channel message.

        Args:
            channel: Channel username
            message_id: Message ID containing audio
            file_path: Path to save file

        Returns:
            True if successful, False otherwise
        """
        if not self.client or not self.client.is_connected():
            return False

        try:
            entity = await self.client.get_entity(channel)
            message = await self.client.get_messages(entity, ids=message_id)

            if not message or not message.media:
                return False

            # Download file
            await self.client.download_media(message, file=file_path)
            logger.info(f"✅ Downloaded from {channel}: {file_path}")
            return True

        except Exception as e:
            logger.error(f"Error downloading from {channel}/{message_id}: {e}")
            return False
