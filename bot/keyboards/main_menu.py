# bot/keyboards/main_menu.py
"""Main menu reply keyboard for users."""

from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def get_main_menu(show_music: bool = False) -> ReplyKeyboardMarkup:
    """
    Create main menu keyboard.

    Args:
        show_music: If True, show "Musiqa" button (when in movies mode)
                   If False, show "Kinolar" button (when in music mode - default)
    """
    if show_music:
        # User is in Movies mode - show Music button to return
        keyboard = [
            [KeyboardButton(text="🎵 Musiqa")],
            [KeyboardButton(text="ℹ️ Yordam"), KeyboardButton(text="📊 Statistika")]
        ]
        placeholder = "Kinoni tanlang..."
    else:
        # User is in Music mode (default) - show Movies button
        keyboard = [
            [KeyboardButton(text="🎬 Kinolar")],
            [KeyboardButton(text="ℹ️ Yordam"), KeyboardButton(text="📊 Statistika")]
        ]
        placeholder = "Musiqa nomini yozing..."

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        input_field_placeholder=placeholder
    )
