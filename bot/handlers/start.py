# bot/handlers/start.py
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart, Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from bot.keyboards.main_menu import get_main_menu

router = Router()


def get_start_keyboard() -> InlineKeyboardMarkup:
    """Create start command keyboard with buttons."""
    builder = InlineKeyboardBuilder()

    builder.button(text="📖 Qo'llanma", callback_data="help")
    builder.button(text="🎬 Kinolar", callback_data="movies")
    builder.button(text="ℹ️ Bot haqida", callback_data="about")

    builder.adjust(2)  # 2 buttons per row
    return builder.as_markup()


@router.message(CommandStart())
async def command_start(message: Message):
    """Handle /start command with beautiful intro."""

    intro_text = """
🎵 **Xush kelibsiz!**

Bu bot orqali siz:

🔍 **Musiqalarni qidiring** - Oddiy nom yozing
🎬 **Kinolarni topib oling** - Menudan kinolarni tanlang
⚡ **Tezkor yuklab oling** - Soniyalar ichida!
💾 **Sifatli audio** 
🎯 **8 ta variant** - Eng yaxshisini tanlang

**Qanday ishlatish?**

**Musiqa uchun:**
1️⃣ Musiqqa nomini yozing (masalan: "Janona")
2️⃣ 8 ta natijadan tanlang (raqamni bosing)
3️⃣ Audiongizni oling - shu qadar oson! 🎉

**Kino uchun:**
🎬 Kinolar tugmasini bosing

Yoki Instagram/YouTube linkini yuboring!

_Botdan foydalanish bepul va cheksiz!_ ✨
"""

    await message.answer(
        intro_text,
        reply_markup=get_main_menu()
    )

    # Also send inline keyboard
    await message.answer(
        "👇 **Qo'shimcha ma'lumot:**",
        reply_markup=get_start_keyboard()
    )


@router.message(F.text == "ℹ️ Yordam")
async def button_help(message: Message):
    """Handle help button."""
    await command_help(message)


@router.message(F.text == "📊 Statistika")
async def button_stats(message: Message):
    """Handle stats button."""
    from bot.services.movie_storage import movie_storage

    total_movies = movie_storage.get_total_count()

    stats_text = f"""
📊 **Bot Statistikasi**

🎬 Kinolar: **{total_movies} ta**
🎵 Musiqalar: **Cheksiz** 
⚡️ Tezlik: **Ultra tez**


**Imkoniyatlar:**
✅ Musiqa qidirish va yuklab olish
✅ Instagram/YouTube videoları
✅ {total_movies} ta kino
✅ Bepul va cheksiz

_Botdan foydalanganingiz uchun rahmat!_ ❤️
"""

    await message.answer(stats_text)


@router.message(Command("help"))
async def command_help(message: Message):
    """Handle /help command."""

    help_text = """
📖 **Qo'llanma**

**🔍 Musiqqa qidirish:**
• Oddiy musiqqa nomini yozing
• Misol: `Janona`, `Yomg'ir`, `Sevgi`
• 8 ta natija ko'rsatiladi

**🎯 Musiqani tanlash:**
• Matnda musiqqa ma'lumoti ko'rinadi
• Pastda 1-8 raqamlari bor
• Kerakli raqamni bosing

**🔗 Link yuborish:**
• YouTube linki - Audio/Video tanlang
• Instagram linki - Video avtomatik



_Savollar bo'lsa /about buyrug'ini yuboring_
"""

    await message.answer(help_text)


@router.message(Command("about"))
async def command_about(message: Message):
    """Handle /about command."""

    about_text = """
ℹ️ **Bot haqida**

**📊 Xususiyatlar:**
• 🚀 Ultra tez - Cache tizimi
• 💾 Xotira tejamkor - Avtomatik tozalash
• 🎵 Sifatli audio - M4A 128kbps
• 🌐 Ko'p platform - YouTube, Instagram

**🛠 Texnologiyalar:**
• Python 3.12 + aiogram 3.x
• yt-dlp - Video extractor
• Redis - Cache & Storage
• Async/Await - Parallel processing

**📈 Statistika:**
• Ishga tushirilgan: 2026
• Foydalanuvchilar: Minglab
• Yuklab olingan: Yuz minglab audio
• Uptime: 99.9%

**👨‍💻 Developer:**
• Made with ❤️ by @shaxzodbe
• GitHub: github.com/yourrepo
• Support: t.me/support

**🔒 Maxfiylik:**
• Fayllar saqlanmaydi
• Ma'lumotlar shifrlangan
• Loglar anonymous

_Minnatdorchilik uchun: ⭐️ Botni ulashing!_
"""

    await message.answer(about_text)


@router.callback_query(F.data == "help")
async def callback_help(callback: CallbackQuery):
    """Handle help button callback."""
    await callback.answer()

    help_text = """
📖 **Qo'llanma**

**🔍 Musiqqa qidirish:**
• Oddiy musiqqa nomini yozing
• Misol: `Janona`, `Yomg'ir`, `Sevgi`
• 8 ta natija ko'rsatiladi

**🎯 Musiqani tanlash:**
• Matnda musiqqa ma'lumoti ko'rinadi
• Pastda 1-8 raqamlari bor
• Kerakli raqamni bosing

**🔗 Link yuborish:**
• YouTube linki - Audio/Video tanlang
• Instagram linki - Video avtomatik


**💡 Maslahatlar:**
• Aniq nom yozing - natija yaxshiroq
• Ommabop qo'shiqlar tezroq keladi (cache)
• Bot 24/7 ishlaydi

_Bosh menyu: /start_
"""

    await callback.message.edit_text(
        help_text,
        reply_markup=get_back_keyboard()
    )


@router.callback_query(F.data == "about")
async def callback_about(callback: CallbackQuery):
    """Handle about button callback."""
    await callback.answer()

    about_text = """
ℹ️ **Bot haqida**

**📊 Xususiyatlar:**
• 🚀 Ultra tez - Cache tizimi
• 🎵 Sifatli audio 
• 🌐 Ko'p platform - YouTube, Instagram


**📈 Statistika:**
• Ishga tushirilgan: 2026
• Foydalanuvchilar: Minglab
• Yuklab olingan: Yuz minglab audio
• Uptime: 99.9%

**👨‍💻 Developer:**
• Made with ❤️ by @shaxzodbe
• Support: t.me/shaxzodbe

**🔒 Maxfiylik:**


_Minnatdorchilik uchun: ⭐️ Botni ulashing!_
"""

    await callback.message.edit_text(
        about_text,
        reply_markup=get_back_keyboard()
    )


@router.callback_query(F.data == "movies")
async def callback_movies(callback: CallbackQuery, state: FSMContext):
    """Handle movies button - show paginated text-only list and enter browsing mode."""
    from bot.services.movie_storage import movie_storage
    from bot.handlers.movies import format_movie_page, MovieBrowsingStates
    await callback.answer()

    movies = movie_storage.get_all_movies()

    if not movies:
        await callback.message.edit_text(
            "📭 **Hozircha kinolar yo'q.**\n\n"
            "Kino qo'shish uchun admin bilan bog'laning."
        )
        return

    page = 1
    message_text, keyboard = format_movie_page(movies, page=page, page_size=10)

    await state.set_state(MovieBrowsingStates.browsing_movies)
    await state.update_data(movies_page=page)

    await callback.message.edit_text(
        message_text,
        reply_markup=keyboard
    )


@router.callback_query(F.data == "back_start")
async def callback_back_start(callback: CallbackQuery):
    """Handle back to start button."""
    await callback.answer()

    intro_text = """
🎵 **Xush kelibsiz!**

Bu bot orqali siz:

🔍 **Musiqalarni qidiring** - Oddiy nom yozing
🎬 **Kinolarni topib oling** - 🎬 belgisi bilan qidiring
⚡ **Tezkor yuklab oling** - Soniyalar ichida!
💾 **Sifatli audio** - M4A format
🎯 **8 ta variant** - Eng yaxshisini tanlang
📦 **Xotira tejash** - Serverda saqlanmaydi

**Qanday ishlatish?**

**Musiqa uchun:**
1️⃣ Musiqqa nomini yozing (masalan: "Janona")
2️⃣ 8 ta natijadan tanlang (raqamni bosing)
3️⃣ Audiongizni oling - shu qadar oson! 🎉

**Kino uchun:**
🎬 Kinolar tugmasini bosing

Yoki Instagram/YouTube linkini yuboring!

_Botdan foydalanish bepul va cheksiz!_ ✨
"""

    await callback.message.edit_text(
        intro_text,
        reply_markup=get_start_keyboard()
    )


def get_back_keyboard() -> InlineKeyboardMarkup:
    """Create back button keyboard."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="back_start")
    return builder.as_markup()