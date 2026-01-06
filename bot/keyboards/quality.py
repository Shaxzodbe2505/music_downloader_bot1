# bot/keyboards/quality.py
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardMarkup
from bot.config.constants import CALLBACK_AUDIO, CALLBACK_VIDEO
from bot.utils.url_cache import url_cache


def get_download_markup(url: str) -> InlineKeyboardMarkup:
    """
    Create inline keyboard for download format selection.

    Args:
        url: Media URL to download

    Returns:
        InlineKeyboardMarkup with audio and video options
    """
    # Store URL in cache and get short ID
    url_id = url_cache.store(url)

    builder = InlineKeyboardBuilder()

    # Use short URL ID instead of full URL in callback data
    builder.button(
        text="🎵 Audio (MP3)",
        callback_data=f"{CALLBACK_AUDIO}:{url_id}"
    )
    builder.button(
        text="🎬 Video (MP4)",
        callback_data=f"{CALLBACK_VIDEO}:{url_id}"
    )

    builder.adjust(2)  # Tugmalarni yonma-yon chiqarish
    return builder.as_markup()