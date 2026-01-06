# bot/keyboards/main_menu.py
"""Main menu reply keyboard for users."""

from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def get_main_menu() -> ReplyKeyboardMarkup:
    """Create main menu keyboard."""
    keyboard = [
        [KeyboardButton(text="🎬 Kinolar")],
        [KeyboardButton(text="ℹ️ Yordam"), KeyboardButton(text="📊 Statistika")]
    ]

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        input_field_placeholder="Musiqa nomini yozing..."
    )
