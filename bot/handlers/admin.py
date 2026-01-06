# bot/handlers/admin.py
"""Admin handlers - add/remove movies."""
import logging
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.config.settings import settings
from bot.services.movie_storage import movie_storage

logger = logging.getLogger(__name__)
router = Router()


class AdminLoginStates(StatesGroup):
    """States for admin login."""
    waiting_for_password = State()


class AddMovieStates(StatesGroup):
    """States for adding movie."""
    waiting_for_link = State()
    waiting_for_description = State()


class DeleteMovieStates(StatesGroup):
    """States for deleting movie."""
    waiting_for_movie_id = State()


# Admin password
ADMIN_PASSWORD = "124578Kozimjon@#!"

# Store authenticated admin sessions
authenticated_admins = set()


def is_admin(user_id: int) -> bool:
    """Check if user is admin."""
    admin_ids = settings.ADMIN_USER_IDS
    return user_id in admin_ids


def is_authenticated(user_id: int) -> bool:
    """Check if admin is authenticated."""
    return user_id in authenticated_admins


@router.message(Command("admin"))
async def command_admin(message: Message, state: FSMContext):
    """Show admin panel or request password."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Sizda admin huquqi yo'q.")
        return

    # Check if already authenticated
    if is_authenticated(message.from_user.id):
        await show_admin_panel(message)
        return

    # Request password
    await message.answer(
        "🔐 **Admin Panel kirish**\n\n"
        "Parolni kiriting:\n\n"
        "_Bekor qilish: /cancel_"
    )
    await state.set_state(AdminLoginStates.waiting_for_password)


@router.message(AdminLoginStates.waiting_for_password, F.text)
async def process_admin_password(message: Message, state: FSMContext):
    """Process admin password."""
    password = message.text.strip()

    # Delete password message for security
    try:
        await message.delete()
    except:
        pass

    if password == ADMIN_PASSWORD:
        # Authenticate admin
        authenticated_admins.add(message.from_user.id)
        await state.clear()
        await message.answer("✅ Muvaffaqiyatli kirildi!")
        await show_admin_panel(message)
    else:
        await message.answer(
            "❌ Parol noto'g'ri!\n\n"
            "Qayta urinish: /admin"
        )
        await state.clear()


async def show_admin_panel(message: Message):
    """Show admin panel."""
    admin_text = """
👨‍💼 **Admin Panel**

**Kino boshqaruvi:**
/addmovie - Yangi kino qo'shish
/delmovie - Kinoni o'chirish

**Kinolar:**
/movies - Barcha kinolar ro'yxati
/stats - Statistika

**Chiqish:**
/logout - Admin paneldan chiqish

**Ma'lumot:**
• Kinolar: `data/movies.json`
• Admin ID: {admin_id}
• Jami kinolar: {total} ta
""".format(
        admin_id=message.from_user.id,
        total=movie_storage.get_total_count()
    )

    await message.answer(admin_text)


@router.message(Command("logout"))
async def command_logout(message: Message):
    """Logout from admin panel."""
    if not is_admin(message.from_user.id):
        return

    if message.from_user.id in authenticated_admins:
        authenticated_admins.remove(message.from_user.id)
        await message.answer("✅ Admin paneldan chiqdingiz.")
    else:
        await message.answer("❌ Siz admin panelga kirmagansiz.")


@router.message(Command("addmovie"))
async def command_add_movie(message: Message, state: FSMContext):
    """Start adding movie process."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Sizda admin huquqi yo'q.")
        return

    if not is_authenticated(message.from_user.id):
        await message.answer("❌ Avval admin panelga kiring: /admin")
        return

    await message.answer(
        "🎬 **Kino qo'shish**\n\n"
        "1️⃣ Telegram kanal post linkini yuboring.\n\n"
        "Misol:\n"
        "`https://t.me/kino_channel/123`\n\n"
        "_Bekor qilish: /cancel_"
    )

    await state.set_state(AddMovieStates.waiting_for_link)


@router.message(AddMovieStates.waiting_for_link, F.text)
async def process_movie_link(message: Message, state: FSMContext):
    """Process Telegram post link."""
    link = message.text.strip()

    # Basic validation
    if not link.startswith("https://t.me/"):
        await message.answer(
            "❌ Noto'g'ri link!\n\n"
            "Link `https://t.me/` bilan boshlanishi kerak.\n\n"
            "Misol: `https://t.me/kino_channel/123`"
        )
        return

    # Save link
    await state.update_data(post_link=link)

    await message.answer(
        "✅ Link qabul qilindi!\n\n"
        "2️⃣ Endi kino haqida tavsif yozing:\n\n"
        "Misol:\n"
        "_Avatar (2009) - Fantastika janrida ajoyib film. "
        "IMDB: 7.9/10. Jake Sully paralimpiyalik sobiq dengiz piyodasi..._\n\n"
        "_Bekor qilish: /cancel_"
    )

    await state.set_state(AddMovieStates.waiting_for_description)


@router.message(AddMovieStates.waiting_for_description, F.text)
async def process_movie_description(message: Message, state: FSMContext):
    """Process movie description."""
    description = message.text.strip()
    data = await state.get_data()
    post_link = data.get("post_link")

    # Add to storage
    movie = movie_storage.add_movie(post_link=post_link, description=description)

    if movie:
        await message.answer(
            f"✅ **Kino qo'shildi!**\n\n"
            f"🎬 ID: #{movie.id}\n"
            f"🔗 Link: {post_link}\n"
            f"📝 Tavsif: {description[:50]}...\n\n"
            f"📊 Jami kinolar: {movie_storage.get_total_count()} ta"
        )
    else:
        await message.answer("❌ Bu link allaqachon mavjud yoki xatolik yuz berdi.")

    await state.clear()


@router.message(Command("delmovie"))
async def command_delete_movie(message: Message, state: FSMContext):
    """Start deleting movie process."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Sizda admin huquqi yo'q.")
        return

    if not is_authenticated(message.from_user.id):
        await message.answer("❌ Avval admin panelga kiring: /admin")
        return

    movies = movie_storage.get_all_movies()

    if not movies:
        await message.answer("📭 O'chiriladigan kinolar yo'q.")
        return

    # Show movies list
    lines = ["🗑 **Kinoni o'chirish**\n"]
    for movie in movies[:20]:  # Show first 20
        lines.append(f"{movie.id}. {movie.description[:60]}...")

    lines.append("\n📝 O'chirmoqchi bo'lgan kino ID raqamini yuboring:")
    lines.append("_Bekor qilish: /cancel_")

    await message.answer("\n".join(lines))
    await state.set_state(DeleteMovieStates.waiting_for_movie_id)


@router.message(DeleteMovieStates.waiting_for_movie_id, F.text)
async def process_delete_movie(message: Message, state: FSMContext):
    """Process movie deletion."""
    try:
        movie_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Noto'g'ri format! Faqat raqam kiriting.")
        return

    # Get movie
    movie = movie_storage.get_movie_by_id(movie_id)
    if not movie:
        await message.answer(f"❌ #{movie_id} kino topilmadi.")
        return

    # Delete movie
    if movie_storage.remove_movie(movie_id):
        await message.answer(
            f"✅ **Kino o'chirildi!**\n\n"
            f"🎬 ID: #{movie_id}\n"
            f"📝 {movie.description[:50]}...\n\n"
            f"📊 Qolgan kinolar: {movie_storage.get_total_count()} ta"
        )
    else:
        await message.answer("❌ Kinoni o'chirishda xatolik.")

    await state.clear()


@router.message(Command("cancel"))
async def command_cancel(message: Message, state: FSMContext):
    """Cancel current operation."""
    await state.clear()
    await message.answer("❌ Bekor qilindi.")


@router.message(Command("movies"))
async def command_movies_list(message: Message):
    """List all movies (admin only)."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Sizda admin huquqi yo'q.")
        return

    if not is_authenticated(message.from_user.id):
        await message.answer("❌ Avval admin panelga kiring: /admin")
        return

    movies = movie_storage.get_all_movies()

    if not movies:
        await message.answer("📭 Hozircha kinolar yo'q.")
        return

    # Group by 20
    for i in range(0, len(movies), 20):
        chunk = movies[i:i+20]
        lines = [f"🎬 **Kinolar ro'yxati** ({i+1}-{min(i+len(chunk), len(movies))}):\n"]

        for movie in chunk:
            lines.append(f"{movie.id}. {movie.description[:60]}...")

        await message.answer("\n".join(lines))


@router.message(Command("stats"))
async def command_stats(message: Message):
    """Show statistics."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Sizda admin huquqi yo'q.")
        return

    if not is_authenticated(message.from_user.id):
        await message.answer("❌ Avval admin panelga kiring: /admin")
        return

    total = movie_storage.get_total_count()

    stats_text = f"""
📊 **Statistika**

🎬 Jami kinolar: {total} ta

**Komandalar:**
/addmovie - Kino qo'shish
/movies - Barcha kinolar
/admin - Admin panel
"""

    await message.answer(stats_text)
