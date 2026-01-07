# bot/keyboards/subscription.py
"""Subscription keyboard for forcing channel subscription - Dynamic multi-channel support."""

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.utils.channel_manager import channel_manager


def get_subscription_keyboard() -> InlineKeyboardMarkup:
    """
    Create keyboard with subscription buttons for ALL active channels.

    Returns:
        InlineKeyboardMarkup with buttons:
        - One button per active channel (opens channel in Telegram)
        - Check subscription button at the bottom
    """
    builder = InlineKeyboardBuilder()

    # Get all active channels
    active_channels = channel_manager.get_active_channels()

    # Add button for each channel
    for channel in active_channels:
        # Extract username without @ for URL
        username = channel.channel_username.replace("@", "")

        # Add channel button
        builder.button(
            text=f"📢 {channel.channel_title}",
            url=f"https://t.me/{username}"
        )

    # Add check subscription button at the end
    builder.button(
        text="✅ Obunani tekshirish",
        callback_data="check_subscription"
    )

    # Arrange buttons: 1 per row
    builder.adjust(1)

    return builder.as_markup()


def get_subscription_message() -> str:
    """
    Generate subscription message based on active channels.

    Returns:
        str: Subscription message text
    """
    active_channels = channel_manager.get_active_channels()

    if not active_channels:
        return "✅ Botdan foydalanish erkin!"

    if len(active_channels) == 1:
        return (
            "⚠️ **Botdan foydalanish uchun kanalimizga obuna bo'ling!**\n\n"
            "Kanalimizda:\n"
            "🎵 Eng so'nggi musiqalar\n"
            "🎬 Yangi kinolar\n"
            "📢 Bot yangiliklari\n\n"
            "👇 **Quyidagi tugmalardan foydalaning:**"
        )
    else:
        return (
            f"⚠️ **Botdan foydalanish uchun {len(active_channels)} ta kanalimizga obuna bo'ling!**\n\n"
            "Kanallarimizda:\n"
            "🎵 Eng so'nggi musiqalar\n"
            "🎬 Yangi kinolar\n"
            "📢 Bot yangiliklari\n"
            "🎁 Maxsus aksiyalar\n\n"
            "👇 **Barcha kanallarga obuna bo'ling:**"
        )
