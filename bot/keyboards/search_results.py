# bot/keyboards/search_results.py
"""Keyboard for displaying search results."""
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.utils.url_cache import url_cache


def format_duration(seconds) -> str:
    """Format duration from seconds to MM:SS or HH:MM:SS."""
    if not seconds:
        return "N/A"

    # Convert to int if float
    try:
        seconds = int(seconds)
    except (ValueError, TypeError):
        return "N/A"

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def get_search_results_markup(
        all_results: list,
        page: int,
        page_size: int,
        query_id: str
) -> tuple[str, InlineKeyboardMarkup]:
    """
    Create message text and inline keyboard with paginated search results.

    Args:
        all_results: Full list of search result dictionaries
        page: Current page number (1-based)
        page_size: Items per page (e.g., 8)
        query_id: Cached query ID for navigation callbacks

    Returns:
        Tuple of (message_text, InlineKeyboardMarkup)
    """
    total = len(all_results)
    total_pages = max(1, (total + page_size - 1) // page_size)
    page = max(1, min(page, total_pages))

    start = (page - 1) * page_size
    end = start + page_size
    page_results = all_results[start:end]

    # Build message text with numbered list (absolute numbering)
    message_lines = []
    base_index = start + 1

    for offset, result in enumerate(page_results):
        idx = base_index + offset
        title = result.get("title", "Unknown")
        duration = result.get("duration", 0)
        uploader = result.get("uploader", "Unknown")

        duration_str = format_duration(duration)

        # Format: 1) Title - Uploader [3:45]
        line = f"{idx}) {title}\n \"{uploader}\"  •  |{duration_str}|"
        message_lines.append(line)

    # Add footer with page info
    message_lines.append(f"\nSahifa: {page}/{total_pages}")
    message_text = "\n\n".join(message_lines)

    # Build keyboard with number buttons for the current page
    builder = InlineKeyboardBuilder()

    for offset, result in enumerate(page_results):
        url = result.get("url", "")
        url_id = url_cache.store(url)

        builder.button(
            text=str(base_index + offset),
            callback_data=f"search:{url_id}"
        )

    # Arrange number buttons
    builder.adjust(8)  # show up to 8 number buttons per row

    # Navigation row
    nav_row = []
    if page > 1:
        nav_row.append(
            InlineKeyboardButton(text="◀️ Oldingi", callback_data=f"searchnav:{query_id}:{page - 1}")
        )

    # Add X button in the middle
    nav_row.append(
        InlineKeyboardButton(text="❌", callback_data="search:close")
    )

    if page < total_pages:
        nav_row.append(
            InlineKeyboardButton(text="▶️ Keyingi", callback_data=f"searchnav:{query_id}:{page + 1}")
        )

    if nav_row:
        builder.row(*nav_row)

    return message_text, builder.as_markup()