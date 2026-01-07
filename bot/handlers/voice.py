# bot/handlers/voice.py
"""Handle voice messages: identify or transcribe and show music search results."""
import os
import uuid
import logging
import shutil
from pathlib import Path

from aiogram import Router, F
from aiogram.types import Message, FSInputFile
from aiogram.fsm.context import FSMContext
from yt_dlp.postprocessor import ffmpeg

from bot.config.constants import MESSAGES
from bot.keyboards.subscription import get_subscription_keyboard, get_subscription_message
from bot.services.extractor import MediaExtractor
from bot.services.voice_recognizer import VoiceProcessor
from bot.services.downloader import MediaDownloader
from bot.utils.audio_cache import audio_cache
from bot.utils.subscription_check import check_user_subscription
from bot.handlers.movies import MovieBrowsingStates

logger = logging.getLogger(__name__)
router = Router()

# Global constants
TMP_DIR = Path("downloads/voice_tmp")
FFMPEG_AVAILABLE = shutil.which("ffmpeg") is not None


def _ensure_folder(path: Path):
    """Create folder if not exists."""
    path.mkdir(parents=True, exist_ok=True)


def _convert_audio(src_path: Path, wav_path: Path, mp3_path: Path):
    """Convert Telegram OGG/OPUS voice to WAV (for STT) and MP3 (for AudD)."""
    # WAV mono 16k for STT
    (
        ffmpeg
        .input(str(src_path))
        .output(str(wav_path), ac=1, ar=16000, format="wav")
        .overwrite_output()
        .run(quiet=True)
    )

    # MP3 128kbps stereo for recognition services
    (
        ffmpeg
        .input(str(src_path))
        .output(str(mp3_path), ac=2, ar=44100, audio_bitrate="128k", format="mp3")
        .overwrite_output()
        .run(quiet=True)
    )


def _cleanup_files(*paths: Path):
    """Cleanup multiple files safely."""
    for p in paths:
        try:
            if p and p.exists():
                p.unlink()
                logger.debug(f"Cleaned up: {p}")
        except Exception as e:
            logger.warning(f"Failed to cleanup {p}: {e}")


@router.message(F.voice)
async def handle_voice_message(message: Message, state: FSMContext):
    """
    Voice message handler:
    1) Download file
    2) Convert to WAV/MP3 (if ffmpeg available)
    3) Try song identification (AudD)
    4) Fallback to transcription (Google STT)
    5) Auto-download best match with cache support
    """
    # ✅ Kinolar bo'limida ovoz ishlamasin
    current_state = await state.get_state()
    if current_state == MovieBrowsingStates.browsing_movies:
        return

    # ✅ Check subscription before allowing voice search
    user_id = message.from_user.id
    is_subscribed = await check_user_subscription(message.bot, user_id)

    if not is_subscribed:
        await message.answer(
            get_subscription_message(),
            reply_markup=get_subscription_keyboard()
        )
        return

    status = await message.answer("🎙️ Ovoz tahlil qilinmoqda...")

    # Check ffmpeg availability (Warning only, continue without conversion)
    if not FFMPEG_AVAILABLE:
        logger.warning("ffmpeg not found - voice recognition may be limited")
        await status.edit_text(
            "⚠️ **ffmpeg topilmadi - funksiyalar cheklangan!**\n\n"
            "Faqat AUDD_API_KEY bilan musiqa aniqlash ishlaydi.\n"
            "STT (ovozni matnga) ishlamaydi.\n\n"
            "Davom ettirilmoqda..."
        )
        # Don't return, continue with limited functionality

    _ensure_folder(TMP_DIR)

    # Generate unique filenames
    file_id = uuid.uuid4().hex
    ogg_path = TMP_DIR / f"{file_id}.ogg"
    wav_path = TMP_DIR / f"{file_id}.wav"
    mp3_path = TMP_DIR / f"{file_id}.mp3"

    try:
        # 1. Download voice file
        await message.bot.download(message.voice.file_id, destination=ogg_path)
        logger.info(f"Voice downloaded: {ogg_path}")

        # 2. Convert formats (only if ffmpeg available)
        if FFMPEG_AVAILABLE:
            try:
                _convert_audio(ogg_path, wav_path, mp3_path)
                logger.info("Audio conversion successful")
            except Exception as e:
                logger.error(f"Audio conversion failed: {e}")
                await status.edit_text(
                    "❌ Audio konvertatsiya xatosi.\n"
                    "Iltimos, qayta urinib ko'ring."
                )
                return
        else:
            logger.warning("Skipping audio conversion - ffmpeg not available")

        # 3. Initialize voice processor
        processor = VoiceProcessor()
        search_query = None

        # 4. Try song identification (AudD) - use best available format
        audio_input = str(mp3_path) if FFMPEG_AVAILABLE and mp3_path.exists() else str(ogg_path)
        identified = processor.identify_song(audio_input)
        if identified:
            artist = identified.get("artist", "").strip()
            title = identified.get("title", "").strip()
            if artist and title:
                search_query = f"{artist} - {title}"
                logger.info(f"✅ AudD identified: {search_query}")

        # 5. Fallback to speech transcription (only if ffmpeg available)
        if not search_query and FFMPEG_AVAILABLE and wav_path.exists():
            transcript = processor.transcribe(str(wav_path))
            if transcript:
                search_query = transcript
                logger.info(f"✅ Transcribed: {search_query}")

        # 6. Check if we got a query
        if not search_query:
            await status.edit_text(
                "❌ Ovozni aniqlab bo'lmadi.\n\n"
                "Iltimos:\n"
                "• Ovozni aniqroq aytib qayta yuboring\n"
                "• Yoki matn shaklida so'rov yuboring"
            )
            return

        # 7. Search for music
        await status.edit_text(f"🔍 Qidirilmoqda: **{search_query}**")

        extractor = MediaExtractor()
        results = await extractor.search(search_query, max_results=8)

        if not results:
            await status.edit_text(
                f"❌ **\"{search_query}\"** uchun natija topilmadi.\n\n"
                "Boshqa so'z bilan qidiring."
            )
            return

        # 8. Get best match (first result)
        best_match = results[0]
        url = best_match.get("url")
        title = best_match.get("title", "Audio")

        if not url:
            await status.edit_text("❌ Mos musiqa URL topilmadi.")
            return

        # 9. Check cache first - INSTANT!
        cached_file_id = audio_cache.get(url)
        if cached_file_id:
            logger.info(f"✅ Cache hit! Sending instantly")
            try:
                await message.answer_audio(
                    cached_file_id,
                    caption=f"✅ {title}\n\n🎙️ Ovozdan topildi: {search_query}"
                )
                await status.delete()
                return
            except Exception as e:
                logger.warning(f"Cache expired: {e}")

        # 10. Download and send
        await status.edit_text("📥 Yuklanmoqda...")

        file_path = None
        try:
            downloader = MediaDownloader()
            result = await downloader.download(url, mode="audio")

            file_path = result["file_path"]
            final_title = result.get("title") or title

            # Send audio
            audio_file = FSInputFile(file_path)
            sent_message = await message.answer_audio(
                audio_file,
                title=final_title,
                caption=f"✅ {final_title}\n\n🎙️ Ovozdan topildi: {search_query}"
            )

            # Cache for future instant sends
            if sent_message.audio:
                audio_cache.store(url, sent_message.audio.file_id)
                logger.info("Cached audio file_id")

            await status.delete()

        except Exception as e:
            logger.error(f"Voice auto-download error: {e}")
            error_text = str(e)[:100].replace('_', '\\_').replace('*', '\\*')
            await status.edit_text(
                f"{MESSAGES['error_generic']}\n\nXato: {error_text}",
                parse_mode=None
            )
        finally:
            # Cleanup downloaded file
            if file_path and os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except:
                    pass

    except Exception as e:
        logger.error(f"Voice handling error: {e}")
        try:
            await status.edit_text(MESSAGES["error_generic"])
        except:
            pass
    finally:
        # Cleanup temp files
        _cleanup_files(ogg_path, wav_path, mp3_path)