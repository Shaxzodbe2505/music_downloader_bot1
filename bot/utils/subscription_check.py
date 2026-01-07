# bot/utils/subscription_check.py
"""Channel subscription checker utility - Dynamic multi-channel support."""

import logging
from typing import List, Tuple
from aiogram import Bot
from aiogram.enums import ChatMemberStatus

from bot.utils.channel_manager import channel_manager

logger = logging.getLogger(__name__)


async def check_user_subscription(bot: Bot, user_id: int) -> bool:
    """
    Check if user is subscribed to ALL required active channels.

    Args:
        bot: Bot instance
        user_id: User's Telegram ID

    Returns:
        bool: True if user is subscribed to ALL active channels or no channels required,
              False if not subscribed to at least one channel
    """
    # Get active channels
    active_channels = channel_manager.get_active_channels()

    # If no active channels, allow access
    if not active_channels:
        logger.info(f"User {user_id}: No required channels - access granted")
        return True

    # Check subscription for each active channel
    for channel in active_channels:
        try:
            # Get user's status in the channel
            chat_member = await bot.get_chat_member(
                chat_id=channel.channel_id,
                user_id=user_id
            )

            # Check if user is a member (subscribed)
            subscribed_statuses = [
                ChatMemberStatus.CREATOR,
                ChatMemberStatus.ADMINISTRATOR,
                ChatMemberStatus.MEMBER,
            ]

            is_subscribed = chat_member.status in subscribed_statuses

            if not is_subscribed:
                logger.info(
                    f"User {user_id} NOT subscribed to {channel.channel_username} "
                    f"(status: {chat_member.status})"
                )
                return False  # User not subscribed to this channel

            logger.info(
                f"User {user_id} subscribed to {channel.channel_username} ✅"
            )

        except Exception as e:
            logger.error(
                f"Error checking subscription for user {user_id} "
                f"in channel {channel.channel_username}: {e}"
            )
            # If error checking, deny access (strict mode)
            # Change to True if you want to allow on error
            return False

    # User is subscribed to all active channels
    logger.info(f"User {user_id}: Subscribed to ALL channels ✅")
    return True


async def get_unsubscribed_channels(bot: Bot, user_id: int) -> List[Tuple[str, str]]:
    """
    Get list of channels user is NOT subscribed to.

    Args:
        bot: Bot instance
        user_id: User's Telegram ID

    Returns:
        List of tuples: [(channel_title, channel_username), ...]
    """
    active_channels = channel_manager.get_active_channels()
    unsubscribed = []

    for channel in active_channels:
        try:
            chat_member = await bot.get_chat_member(
                chat_id=channel.channel_id,
                user_id=user_id
            )

            subscribed_statuses = [
                ChatMemberStatus.CREATOR,
                ChatMemberStatus.ADMINISTRATOR,
                ChatMemberStatus.MEMBER,
            ]

            if chat_member.status not in subscribed_statuses:
                unsubscribed.append((channel.channel_title, channel.channel_username))

        except Exception as e:
            logger.error(f"Error checking channel {channel.channel_username}: {e}")
            unsubscribed.append((channel.channel_title, channel.channel_username))

    return unsubscribed
