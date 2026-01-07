# bot/handlers/movies.py
"""Movie handlers - list and send movies (text-only list with pagination)."""
import logging
import math
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from bot.services.movie_storage import movie_storage

logger = logging.getLogger(__name__)
router = Router()


class MovieBrowsingStates(StatesGroup):
    """States for browsing movies."""
    browsing_movies = State()


def _extract_title(description: str, max_len: int = 80) -> str:
    """Extract a concise title from movie description."""
    if not description:
        return "No title"
    first_line = description.splitlines()[0].strip()
    title = first_line if first_line else description.strip()
    title = title.replace("*", "").replace("_", "").replace("`", "")
    return (title[:max_len] + "...") if len(title) > max_len else title


def format_movie_page(movies: list, page: int = 1, page_size: int = 10) -> tuple[str, InlineKeyboardMarkup]:
    """Format movies into a single text page with pagination buttons."""
    if not movies:
        return "❌ Hozircha kinolar yo'q.", None

    # Sort by ID to keep stable order
    movies_sorted = sorted(movies, key=lambda m: (m.id or 0))

    total = len(movies_sorted)
    total_pages = max(1, math.ceil(total / page_size))
    page = max(1, min(page, total_pages))

    start = (page - 1) * page_size
    end = start + page_size
    page_items = movies_sorted[start:end]

    lines = [f"🎬 Kinolar (Jami: {total} ta) | Sahifa: {page}/{total_pages}\n"]
    for m in page_items:
        title = _extract_title(m.description)
        lines.append(f"{m.id}. {title}")

    lines.append("\nID yuboring (masalan: 1) va men shu kinoni yuboraman.")
    message_text = "\n".join(lines)

    # Build pagination keyboard
    kb = InlineKeyboardBuilder()
    # Prev/Next in one row if available
    row = []
    if page > 1:
        row.append(InlineKeyboardButton(text="◀️ Oldingi", callback_data=f"movies_page:{page-1}"))
    if page < total_pages:
        row.append(InlineKeyboardButton(text="▶️ Keyingi", callback_data=f"movies_page:{page+1}"))
    if row:
        kb.row(*row)

    # No exit button needed - user can use bottom menu to switch modes

    return message_text, kb.as_markup()


async def _send_movie_by_id(bot: Bot, chat_id: int, movie_id: int) -> str | None:
    """Copy movie by its ID to the target chat. Returns error text or None on success."""
    movie = movie_storage.get_movie_by_id(movie_id)
    if not movie:
        return "❌ Kino topilmadi."

    try:
        link = (movie.post_link or "").strip()
        if not link:
            return "❌ Kino linki topilmadi."

        # Remove query parameters
        if "?" in link:
            link = link.split("?", 1)[0]

        parts = link.split("/")
        # Last part -> message id
        try:
            message_id = int(parts[-1])
        except (ValueError, IndexError):
            return "❌ Link noto'g'ri formatlangan."

        # Determine chat id
        if "/c/" in link:
            # Private channel: https://t.me/c/1234567890/123
            try:
                channel_id = parts[-2]
            except IndexError:
                return "❌ Private kanal ID topilmadi."
            from_chat_id = f"-100{channel_id}"
        else:
            # Public channel: https://t.me/channel_name/123
            try:
                channel_username = parts[-2]
            except IndexError:
                return "❌ Kanal nomi topilmadi."
            from_chat_id = f"@{channel_username}"

        await bot.copy_message(
            chat_id=chat_id,
            from_chat_id=from_chat_id,
            message_id=message_id,
            caption=f"🎬 Kino #{movie.id}\n\n{movie.description}"
        )
        return None
    except Exception as e:
        logger.error(f"Movie send error: {e}")
        return f"❌ Kinoni yuborishda xatolik.\n\n_Xatolik: {str(e)[:100]}_"


@router.message(F.text == "🎬 Kinolar")
async def handle_movies_list(message: Message, state: FSMContext):
    """Show movies as text-only list with pagination (10 per page)."""
    from bot.keyboards.main_menu import get_main_menu

    status_msg = await message.answer("📋 Kinolar ro'yxatini tayyorlayapman...")

    try:
        movies = movie_storage.get_all_movies()

        if not movies:
            await status_msg.edit_text(
                "📭 **Hozircha kinolar yo'q.**\n\n"
                "Kino qo'shish uchun admin bilan bog'laning."
            )
            return

        page = 1
        message_text, keyboard = format_movie_page(movies, page=page, page_size=10)

        await status_msg.edit_text(
            message_text,
            reply_markup=keyboard
        )

        # Enter browsing mode and store current page
        await state.set_state(MovieBrowsingStates.browsing_movies)
        await state.update_data(movies_page=page)

        # Change menu to show Music button instead of Movies
        await message.answer(
            "🎬 **Kinolar rejimiga o'tdingiz!**\n\n"
            "Yuqoridagi ro'yxatdan kino ID sini yuboring.\n\n"
            "💡 Musiqa qidirish uchun pastdagi **🎵 Musiqa** tugmasini bosing.",
            reply_markup=get_main_menu(show_music=True)  # Show Music button
        )

    except Exception as e:
        logger.error(f"Movies list error: {e}")
        await status_msg.edit_text("❌ Xatolik yuz berdi. Qayta urinib ko'ring.")


@router.callback_query(F.data.startswith("movies_page:"))
async def handle_movies_pagination(callback: CallbackQuery, state: FSMContext):
    """Handle pagination buttons."""
    await callback.answer()
    try:
        _, page_str = callback.data.split(":", 1)
        page = int(page_str)
    except Exception:
        return

    movies = movie_storage.get_all_movies()
    if not movies:
        await callback.message.edit_text("📭 **Hozircha kinolar yo'q.**")
        await state.clear()
        return

    text, kb = format_movie_page(movies, page=page, page_size=10)
    await callback.message.edit_text(text, reply_markup=kb)
    await state.update_data(movies_page=page)


@router.callback_query(F.data == "exit_movies")
async def handle_exit_movies(callback: CallbackQuery, state: FSMContext):
    """Exit movies browsing mode."""
    await callback.answer()
    await state.clear()
    await callback.message.edit_text(
        "✅ Kinolar bo'limidan chiqdingiz.\n\n"
        "Endi musiqa qidirishingiz mumkin!"
    )


@router.message(MovieBrowsingStates.browsing_movies, F.text.regexp(r"^\d+$"))
async def handle_movie_id_input(message: Message, bot: Bot, state: FSMContext):
    """When browsing movies, treat numeric text as movie ID and send that movie."""
    movie_id = int(message.text.strip())

    status = await message.answer("📤 Kinoni yuboryapman...")
    try:
        error = await _send_movie_by_id(bot, message.chat.id, movie_id)
        if error:
            await status.edit_text(error)
        else:
            await status.delete()
            # Keep browsing state and the list message intact
    except Exception as e:
        logger.error(f"Movie ID send error: {e}")
        try:
            await status.edit_text("❌ Xatolik yuz berdi.")
        except:
            pass


@router.callback_query(F.data.startswith("movie:"))
async def handle_movie_selection(callback: CallbackQuery, bot: Bot, state: FSMContext):
    """Backward compatibility: handle old numeric-buttons callback if exists."""
    data_parts = callback.data.split(":", 1)
    if len(data_parts) != 2:
        await callback.answer("Xatolik yuz berdi", show_alert=True)
        return

    try:
        movie_id = int(data_parts[1])
    except ValueError:
        await callback.answer("Xatolik yuz berdi", show_alert=True)
        return

    await callback.answer()
    # Don't delete the list message; just send the movie
    status_msg = await callback.message.answer("📤 Kinoni yuboryapman...")

    error = await _send_movie_by_id(bot, callback.message.chat.id, movie_id)
    if error:
        try:
            await status_msg.edit_text(error)
        except:
            pass
    else:
        try:
            await status_msg.delete()
        except:
            pass
