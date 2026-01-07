# bot/handlers/admin.py
"""Admin handlers - add/remove movies and manage channels."""
import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.config.settings import settings
from bot.services.movie_storage import movie_storage
from bot.utils.channel_manager import channel_manager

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


class AddChannelStates(StatesGroup):
    """States for adding channel."""
    waiting_for_channel_link = State()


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
    active_channels = len(channel_manager.get_active_channels())
    total_channels = len(channel_manager.get_all_channels())

    admin_text = """
👨‍💼 **Admin Panel**

**Kino boshqaruvi:**
/addmovie - Yangi kino qo'shish
/delmovie - Kinoni o'chirish

**Kanal boshqaruvi:**
/addchannel - Majburiy kanal qo'shish
/channels - Kanallar ro'yxati
/togglechannel - Kanalni yoqish/o'chirish
/delchannel - Kanalni butunlay o'chirish

**Ma'lumot:**
/movies - Barcha kinolar ro'yxati
/stats - Statistika

**Chiqish:**
/logout - Admin paneldan chiqish

**Status:**
• Admin ID: {admin_id}
• Kinolar: {movies} ta
• Kanallar: {active}/{total} faol
""".format(
        admin_id=message.from_user.id,
        movies=movie_storage.get_total_count(),
        active=active_channels,
        total=total_channels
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
    active_channels = len(channel_manager.get_active_channels())
    total_channels = len(channel_manager.get_all_channels())

    stats_text = f"""
📊 **Statistika**

🎬 Jami kinolar: {total} ta
📢 Faol kanallar: {active_channels}/{total_channels} ta

**Komandalar:**
/addmovie - Kino qo'shish
/addchannel - Kanal qo'shish
/movies - Barcha kinolar
/channels - Barcha kanallar
/admin - Admin panel
"""

    await message.answer(stats_text)


# ==================== CHANNEL MANAGEMENT ====================

@router.message(Command("addchannel"))
async def command_add_channel(message: Message, state: FSMContext):
    """Start adding channel process."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Sizda admin huquqi yo'q.")
        return

    if not is_authenticated(message.from_user.id):
        await message.answer("❌ Avval admin panelga kiring: /admin")
        return

    await message.answer(
        "📢 **Majburiy kanal qo'shish**\n\n"
        "1️⃣ Kanal linkini yoki username'ini yuboring:\n\n"
        "Misol:\n"
        "• `@your_channel`\n"
        "• `https://t.me/your_channel`\n\n"
        "⚠️ **Muhim:**\n"
        "• Botni kanalga admin qiling!\n"
        "• Bot postlar yuborish huquqiga ega bo'lishi shart emas\n"
        "• Faqat a'zolarni ko'rish huquqi kerak\n\n"
        "_Bekor qilish: /cancel_"
    )

    await state.set_state(AddChannelStates.waiting_for_channel_link)


@router.message(AddChannelStates.waiting_for_channel_link, F.text)
async def process_channel_link(message: Message, state: FSMContext):
    """Process channel link and add to database."""
    text = message.text.strip()

    # Extract username from link or use as is
    if "t.me/" in text:
        username = text.split("t.me/")[-1].split("/")[0]
        if not username.startswith("@"):
            username = "@" + username
    elif text.startswith("@"):
        username = text
    else:
        username = "@" + text

    # Try to get channel info
    try:
        chat = await message.bot.get_chat(username)

        # Check if it's a channel
        if chat.type not in ["channel", "supergroup"]:
            await message.answer(
                "❌ Bu kanal emas!\n\n"
                "Iltimos kanal linkini yuboring."
            )
            return

        # Check if bot is admin
        try:
            bot_member = await message.bot.get_chat_member(
                chat.id,
                message.bot.id
            )
            if bot_member.status not in ["administrator", "creator"]:
                await message.answer(
                    "❌ Bot bu kanalda admin emas!\n\n"
                    "Iltimos botni kanalga admin qiling va qayta urinib ko'ring."
                )
                return
        except Exception as e:
            logger.error(f"Error checking bot admin status: {e}")
            await message.answer(
                "❌ Botning kanalda admin ekanligini tekshirib bo'lmadi.\n\n"
                "Botni kanalga admin qilganingizga ishonch hosil qiling."
            )
            return

        # Add channel to database
        channel = channel_manager.add_channel(
            channel_id=chat.id,
            channel_username=username,
            channel_title=chat.title or username,
            added_by=message.from_user.id
        )

        if channel:
            await message.answer(
                f"✅ **Kanal qo'shildi!**\n\n"
                f"📢 Nomi: {chat.title}\n"
                f"🔗 Username: {username}\n"
                f"🆔 ID: `{chat.id}`\n"
                f"✅ Status: Faol\n\n"
                f"📊 Jami kanallar: {len(channel_manager.get_all_channels())} ta\n"
                f"📊 Faol kanallar: {len(channel_manager.get_active_channels())} ta"
            )
        else:
            await message.answer("❌ Bu kanal allaqachon ro'yxatda!")

    except Exception as e:
        logger.error(f"Error adding channel: {e}")
        await message.answer(
            f"❌ Kanalni qo'shishda xatolik!\n\n"
            f"Sabab: {str(e)[:100]}\n\n"
            "Tekshiring:\n"
            "• Kanal username to'g'ri yozilgan\n"
            "• Bot kanalda admin\n"
            "• Kanal ochiq (public) yoki botga kirish huquqi berilgan"
        )

    await state.clear()


@router.message(Command("channels"))
async def command_channels_list(message: Message):
    """List all channels."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Sizda admin huquqi yo'q.")
        return

    if not is_authenticated(message.from_user.id):
        await message.answer("❌ Avval admin panelga kiring: /admin")
        return

    channels = channel_manager.get_all_channels()

    if not channels:
        await message.answer(
            "📭 Hozircha majburiy kanallar yo'q.\n\n"
            "Kanal qo'shish: /addchannel"
        )
        return

    lines = ["📢 **Majburiy kanallar ro'yxati:**\n"]

    for channel in channels:
        status = "✅ Faol" if channel.is_active else "❌ O'chirilgan"
        lines.append(
            f"{status}\n"
            f"📢 {channel.channel_title}\n"
            f"🔗 {channel.channel_username}\n"
            f"🆔 `{channel.channel_id}`\n"
        )

    lines.append(
        f"\n📊 Jami: {len(channels)} ta"
        f"\n📊 Faol: {len(channel_manager.get_active_channels())} ta"
    )

    lines.append(
        "\n**Boshqaruv:**\n"
        "/togglechannel - Yoqish/O'chirish\n"
        "/delchannel - Butunlay o'chirish"
    )

    await message.answer("\n".join(lines))


@router.message(Command("togglechannel"))
async def command_toggle_channel(message: Message):
    """Toggle channel active status."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Sizda admin huquqi yo'q.")
        return

    if not is_authenticated(message.from_user.id):
        await message.answer("❌ Avval admin panelga kiring: /admin")
        return

    channels = channel_manager.get_all_channels()

    if not channels:
        await message.answer("📭 Kanallar yo'q.")
        return

    # Show channels with inline keyboard
    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()

    for channel in channels:
        status = "✅" if channel.is_active else "❌"
        builder.button(
            text=f"{status} {channel.channel_title}",
            callback_data=f"toggle_ch:{channel.channel_id}"
        )

    builder.adjust(1)  # 1 button per row

    await message.answer(
        "📢 **Kanalni yoqish/o'chirish:**\n\n"
        "Kerakli kanalni tanlang:",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("toggle_ch:"))
async def callback_toggle_channel(callback: CallbackQuery):
    """Handle toggle channel callback."""
    channel_id = int(callback.data.split(":")[1])

    new_status = channel_manager.toggle_channel(channel_id)

    if new_status is not None:
        channel = channel_manager.get_channel(channel_id)
        status_text = "faollashtirildi ✅" if new_status else "o'chirildi ❌"

        await callback.answer(
            f"{channel.channel_title} {status_text}",
            show_alert=True
        )

        # Update message
        channels = channel_manager.get_all_channels()
        from aiogram.utils.keyboard import InlineKeyboardBuilder

        builder = InlineKeyboardBuilder()

        for ch in channels:
            status = "✅" if ch.is_active else "❌"
            builder.button(
                text=f"{status} {ch.channel_title}",
                callback_data=f"toggle_ch:{ch.channel_id}"
            )

        builder.adjust(1)

        try:
            await callback.message.edit_reply_markup(
                reply_markup=builder.as_markup()
            )
        except:
            pass
    else:
        await callback.answer("❌ Kanal topilmadi!", show_alert=True)


@router.message(Command("delchannel"))
async def command_delete_channel(message: Message):
    """Delete channel from list."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Sizda admin huquqi yo'q.")
        return

    if not is_authenticated(message.from_user.id):
        await message.answer("❌ Avval admin panelga kiring: /admin")
        return

    channels = channel_manager.get_all_channels()

    if not channels:
        await message.answer("📭 O'chiriladigan kanallar yo'q.")
        return

    # Show channels with inline keyboard
    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()

    for channel in channels:
        builder.button(
            text=f"🗑 {channel.channel_title}",
            callback_data=f"delch:{channel.channel_id}"
        )

    builder.adjust(1)

    await message.answer(
        "🗑 **Kanalni butunlay o'chirish:**\n\n"
        "⚠️ Bu kanalni majburiy kanallar ro'yxatidan butunlay olib tashlaydi!\n\n"
        "O'chirmoqchi bo'lgan kanalni tanlang:",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("delch:"))
async def callback_delete_channel(callback: CallbackQuery):
    """Handle delete channel callback."""
    channel_id = int(callback.data.split(":")[1])

    channel = channel_manager.get_channel(channel_id)

    if channel:
        # Ask for confirmation
        from aiogram.utils.keyboard import InlineKeyboardBuilder

        builder = InlineKeyboardBuilder()
        builder.button(
            text="✅ Ha, o'chirish",
            callback_data=f"delch_confirm:{channel_id}"
        )
        builder.button(
            text="❌ Yo'q, bekor qilish",
            callback_data="delch_cancel"
        )
        builder.adjust(2)

        await callback.message.edit_text(
            f"⚠️ **Tasdiqlash:**\n\n"
            f"Haqiqatan ham bu kanalni o'chirmoqchimisiz?\n\n"
            f"📢 {channel.channel_title}\n"
            f"🔗 {channel.channel_username}\n\n"
            f"Bu amalni bekor qilib bo'lmaydi!",
            reply_markup=builder.as_markup()
        )
    else:
        await callback.answer("❌ Kanal topilmadi!", show_alert=True)


@router.callback_query(F.data.startswith("delch_confirm:"))
async def callback_delete_channel_confirm(callback: CallbackQuery):
    """Confirm and delete channel."""
    channel_id = int(callback.data.split(":")[1])

    channel = channel_manager.get_channel(channel_id)

    if channel:
        channel_title = channel.channel_title
        if channel_manager.remove_channel(channel_id):
            await callback.message.edit_text(
                f"✅ **Kanal o'chirildi!**\n\n"
                f"📢 {channel_title}\n\n"
                f"📊 Qolgan kanallar: {len(channel_manager.get_all_channels())} ta"
            )
        else:
            await callback.answer("❌ O'chirishda xatolik!", show_alert=True)
    else:
        await callback.answer("❌ Kanal topilmadi!", show_alert=True)


@router.callback_query(F.data == "delch_cancel")
async def callback_delete_channel_cancel(callback: CallbackQuery):
    """Cancel channel deletion."""
    await callback.message.edit_text("❌ Bekor qilindi.")
    await callback.answer()
