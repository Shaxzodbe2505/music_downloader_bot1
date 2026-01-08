"""Search and download music from Telegram channels - no YouTube blocks!"""
import asyncio
import logging
from typing import List, Dict, Optional
from aiogram import Bot
from aiogram.types import Message
from aiogram.exceptions import TelegramAPIError

logger = logging.getLogger(__name__)


class TelegramMusicSearch:
    """Search music across Telegram public channels."""

    def __init__(self, bot: Bot):
        self.bot = bot

        # List of public music channels to search
        # Add more channels as needed
        self.music_channels = [
            "@mp3_musikalar",
            "@uzbek_music_mp3",
            "@music_world_uz",
            "@top_music_uz",
            "@yangi_qoshiqlar",
        ]

        logger.info(f"✅ Telegram music search initialized with {len(self.music_channels)} channels")

    async def search(self, query: str, limit: int = 10) -> List[Dict]:
        """
        Search for music in Telegram channels.

        Args:
            query: Search query (song name)
            limit: Maximum results to return

        Returns:
            List of music results with file_id and metadata
        """
        query_lower = query.lower()
        results = []

        for channel in self.music_channels:
            try:
                # Get recent messages from channel
                channel_results = await self._search_channel(channel, query_lower, limit)
                results.extend(channel_results)

                # Stop if we have enough results
                if len(results) >= limit:
                    break

            except Exception as e:
                logger.warning(f"Error searching channel {channel}: {e}")
                continue

        # Sort by relevance (exact matches first)
        results = sorted(results, key=lambda x: x.get('relevance', 0), reverse=True)

        logger.info(f"🔍 Telegram search: '{query}' - {len(results[:limit])} results")
        return results[:limit]

    async def _search_channel(self, channel_username: str, query: str, limit: int) -> List[Dict]:
        """Search a specific channel for music."""
        results = []

        try:
            # Get chat info
            chat = await self.bot.get_chat(channel_username)

            # Search through recent messages (last 100)
            # Note: This requires bot to be a member of the channel
            messages = []
            offset = 0

            # Get recent messages (iterate backwards)
            for _ in range(5):  # Get 5 batches of ~20 messages each
                try:
                    # Get message history
                    history = await self.bot.get_updates(offset=offset, limit=20)

                    if not history:
                        break

                    messages.extend(history)
                    offset = history[-1].update_id + 1

                except Exception:
                    break

            # Search through messages for audio files
            for message in messages:
                if not message.message:
                    continue

                msg = message.message

                # Check if message has audio
                if not msg.audio and not msg.document:
                    continue

                # Get title/caption
                title = ""
                if msg.audio:
                    title = msg.audio.title or msg.audio.file_name or ""
                elif msg.document:
                    title = msg.document.file_name or ""

                if msg.caption:
                    title = f"{title} {msg.caption}"

                title_lower = title.lower()

                # Check if query matches title
                if query not in title_lower:
                    continue

                # Calculate relevance score
                relevance = 100
                if title_lower.startswith(query):
                    relevance = 200  # Higher for exact match at start

                # Extract file info
                if msg.audio:
                    file_id = msg.audio.file_id
                    duration = msg.audio.duration
                    file_size = msg.audio.file_size
                elif msg.document:
                    file_id = msg.document.file_id
                    duration = 0
                    file_size = msg.document.file_size
                else:
                    continue

                results.append({
                    'title': title[:100],
                    'file_id': file_id,
                    'duration': duration,
                    'file_size': file_size,
                    'channel': channel_username,
                    'relevance': relevance,
                    'message_id': msg.message_id,
                })

                if len(results) >= limit:
                    break

        except TelegramAPIError as e:
            if "chat not found" in str(e).lower():
                logger.warning(f"Channel {channel_username} not found or bot not a member")
            else:
                logger.error(f"Telegram API error searching {channel_username}: {e}")
        except Exception as e:
            logger.error(f"Error searching channel {channel_username}: {e}")

        return results

    async def get_audio_by_file_id(self, file_id: str) -> Optional[bytes]:
        """
        Download audio file by file_id.

        Args:
            file_id: Telegram file_id

        Returns:
            Audio file bytes or None
        """
        try:
            file = await self.bot.get_file(file_id)
            file_bytes = await self.bot.download_file(file.file_path)
            return file_bytes.read()
        except Exception as e:
            logger.error(f"Error downloading file {file_id}: {e}")
            return None
