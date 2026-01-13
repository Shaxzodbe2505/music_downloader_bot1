# bot/handlers/download.py
import logging
import os
import io
import asyncio
import requests
from pathlib import Path
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile, BufferedInputFile
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.keyboards.quality import get_download_markup
from bot.keyboards.search_results import get_search_results_markup
from bot.keyboards.subscription import get_subscription_keyboard, get_subscription_message
from bot.config.constants import MESSAGES
from bot.services.downloader import MediaDownloader
from bot.services.extractor import MediaExtractor
from bot.services.instagram_downloader import InstagramDownloader
from bot.services.rapidapi_youtube import RapidAPIYouTubeDownloader
from bot.services.rapidapi_social_downloader import RapidAPISocialDownloader
from bot.services.youtube_multi_cookie_downloader import YouTubeMultiCookieDownloader
from bot.utils.url_cache import url_cache
from bot.utils.audio_cache import audio_cache
from bot.utils.search_cache import search_cache
from bot.utils.subscription_check import check_user_subscription
from bot.handlers.movies import MovieBrowsingStates
from bot.utils.media_resolver_yt import resolve_media

logger = logging.getLogger(__name__)
router = Router()


class DownloadStates(StatesGroup):
    waiting_for_url = State()


def is_instagram_url(url: str) -> bool:
    """Check if URL is from Instagram."""
    instagram_domains = ["instagram.com", "www.instagram.com"]
    return any(domain in url.lower() for domain in instagram_domains)

def is_youtube_url(url: str) -> bool:
    """Check if URL is from YouTube."""
    youtube_domains = ["youtube.com", "www.youtube.com", "youtu.be", "m.youtube.com"]
    return any(domain in url.lower() for domain in youtube_domains)

def is_facebook_or_pinterest_url(url: str) -> bool:
    """Check if URL is from Facebook or Pinterest."""
    domains = [
        "facebook.com",
        "m.facebook.com",
        "fb.watch",
        "pinterest.com",
        "www.pinterest.com",
        "pin.it",
    ]
    lu = url.lower()
    return any(d in lu for d in domains)



def cleanup_file(file_path: str):
    """Delete file from disk."""
    try:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Cleaned up file: {file_path}")
    except Exception as e:
        logger.error(f"Error cleaning up file {file_path}: {e}")


async def _send_local_file(message: Message, file_path: str, title: str):
    """Send a local file choosing appropriate method by extension."""
    ext = Path(file_path).suffix.lower()
    audio_exts = {".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg", ".oga"}
    image_exts = {".jpg", ".jpeg", ".png", ".gif", ".webp"}

    media_file = FSInputFile(file_path)
    if ext in audio_exts:
        await message.answer_audio(
            media_file,
            title=title,
            caption=f"✅ {title}"
        )
    elif ext in image_exts:
        await message.answer_photo(
            media_file,
            caption=f"✅ {title}"
        )
    else:
        await message.answer_video(
            media_file,
            caption=f"✅ {title}"
        )


# bot/handlers/download.py
# ... barcha import va funksiyalar bir xil ...

@router.message(F.text)
async def handle_text(message: Message, state: FSMContext):
    """Handle text messages (URLs or search queries)."""

    # ✅ Kinolar bo'limida bo'lsa, musiqa qidirmasin
    current_state = await state.get_state()
    if current_state == MovieBrowsingStates.browsing_movies:
        return  # Ignore music search in movies mode

    # ✅ Check subscription before allowing music/video search
    user_id = message.from_user.id
    is_subscribed = await check_user_subscription(message.bot, user_id)

    if not is_subscribed:
        await message.answer(
            get_subscription_message(),
            reply_markup=get_subscription_keyboard()
        )
        return

    text = message.text.strip()

    # Check if it's a URL
    if text.startswith(("http://", "https://", "www.")):
        # ✅ Instagram va YouTube video/shorts/rasm - RapidAPI Social orqali!
        # ❗ O'ZGARISH: /watch dan tashqari, /shorts va boshqa YouTube URL'lar ham qo'shildi
        if is_instagram_url(text) or is_youtube_url(text):
            status_msg = await message.answer(MESSAGES["downloading"])

            try:
                # ✅ RapidAPI Social Media Downloader - Instagram, YouTube (Shorts ham), TikTok uchun
                social_downloader = RapidAPISocialDownloader()
                media_info = await social_downloader.download_info(text)

                if not media_info:
                    raise Exception("Media yuklab bo'lmadi")

                download_url = media_info["url"]
                title = media_info.get("title", "Media")
                media_type = media_info.get("type", "video")

                # ✅ Download to memory (RAM) and send as stream - NO DISK!
                logger.info(f"📥 Downloading from URL to memory: {download_url[:100]}")

                loop = asyncio.get_event_loop()

                # Headers to bypass IP restrictions
                download_headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': '*/*',
                    'Accept-Language': 'en-US,en;q=0.9',
                    'Accept-Encoding': 'identity',
                    'Origin': 'https://www.youtube.com',
                    'Referer': 'https://www.youtube.com/',
                    'Sec-Fetch-Dest': 'video',
                    'Sec-Fetch-Mode': 'no-cors',
                    'Sec-Fetch-Site': 'cross-site',
                }

                # Download file to memory
                response = await loop.run_in_executor(
                    None,
                    lambda: requests.get(
                        download_url,
                        headers=download_headers,
                        timeout=120,
                        stream=True,
                        allow_redirects=True
                    )
                )

                if response.status_code != 200:
                    logger.error(f"Download failed: HTTP {response.status_code}")
                    logger.error(f"Response headers: {dict(response.headers)}")
                    raise Exception(f"Download failed: HTTP {response.status_code}")

                # Read content to memory (bytes)
                content = await loop.run_in_executor(None, lambda: response.content)
                logger.info(f"✅ Downloaded to memory: {len(content)} bytes")

                # Create BufferedInputFile (in-memory file)
                if media_type == "image":
                    filename = f"{title[:50]}.jpg"
                    buffer = BufferedInputFile(content, filename=filename)
                    await message.answer_photo(
                        buffer,
                        caption=f"✅ {title}"
                    )
                else:
                    filename = f"{title[:50]}.mp4"
                    buffer = BufferedInputFile(content, filename=filename)

                    # Retry mechanism for flood control
                    max_retries = 3
                    retry_delay = 2

                    for attempt in range(max_retries):
                        try:
                            await message.answer_video(
                                buffer,
                                caption=f"✅ {title}",
                                supports_streaming=True,
                                read_timeout=120,
                                write_timeout=120,
                                connect_timeout=30
                            )
                            break  # Success!
                        except Exception as send_error:
                            if "flood control" in str(send_error).lower() or "retry after" in str(send_error).lower():
                                if attempt < max_retries - 1:
                                    import re
                                    match = re.search(r'retry after (\d+)', str(send_error), re.IGNORECASE)
                                    wait_time = int(match.group(1)) if match else retry_delay
                                    logger.info(f"⏳ Flood control: waiting {wait_time}s")
                                    await asyncio.sleep(wait_time)
                                else:
                                    raise
                            else:
                                raise

                await status_msg.delete()

            except Exception as e:
                logger.error(f"Social media download error: {e}")
                error_text = str(e)[:100].replace('_', '\\_').replace(' ', '\\ ').replace('[', '\\[').replace('`',
                                                                                                              '\\`')
                try:
                    await status_msg.edit_text(
                        f"{MESSAGES['error_generic']}\n\nXato: {error_text}",
                        parse_mode=None
                    )
                except:
                    await message.answer(MESSAGES['error_generic'])

        # ... qolgan kodlar bir xil (Facebook, Pinterest, va boshqa linklar) ...
        elif is_facebook_or_pinterest_url(text):
            # Facebook/Pinterest linklar uchun to'g'ridan-to'g'ri media yuborish
            status_msg = await message.answer(MESSAGES["downloading"])
            try:
                media_items = resolve_media(text)
                if not media_items:
                    raise Exception("No media found")

                sent = 0
                for item in media_items:
                    if sent >= 3:
                        break
                    try:
                        # Avval URL orqali yuborishga harakat qilamiz (eng tezkor)
                        if item.kind == "image":
                            await message.answer_photo(item.url, caption="✅")
                        elif item.kind == "video":
                            await message.answer_video(item.url, caption="✅", supports_streaming=True)
                        else:
                            continue
                        sent += 1
                    except Exception:
                        # Agar URLdan to'g'ridan-to'g'ri yuborish ishlamasa, baytlar orqali yuboramiz
                        try:
                            resp = requests.get(item.url, timeout=40)
                            resp.raise_for_status()
                            data = resp.content
                            filename = "image.jpg" if item.kind == "image" else "video.mp4"
                            buf = BufferedInputFile(data, filename=filename)
                            if item.kind == "image":
                                await message.answer_photo(buf, caption="✅")
                            else:
                                await message.answer_video(buf, caption="✅", supports_streaming=True)
                            sent += 1
                        except Exception as ex:
                            logger.warning(f"Failed to send media fallback: {ex}")

                await status_msg.delete()
            except Exception as e:
                safe_msg = str(e).encode('ascii', 'ignore').decode()
                logger.error("FB/Pinterest download error: %s", safe_msg)
                try:
                    await status_msg.edit_text(MESSAGES["error_generic"], parse_mode=None)
                except Exception:
                    await message.answer(MESSAGES["error_generic"])
        else:
            # Har qanday boshqa link uchun ham to'g'ridan-to'g'ri yuklab yuborish
            status_msg = await message.answer(MESSAGES["downloading"])
            file_path = None
            try:
                # ✅ YouTube uchun RapidAPI + fallback
                if is_youtube_url(text):
                    from bot.config.settings import settings
                    yt_downloader = RapidAPIYouTubeDownloader()

                    # Try video first, then audio
                    result = await yt_downloader.download(text, mode="video", downloads_path=settings.DOWNLOADS_PATH)
                    if not result:
                        result = await yt_downloader.download(text, mode="audio", downloads_path=settings.DOWNLOADS_PATH)

                    # Fallback to multi-cookie yt-dlp
                    if not result:
                        logger.warning("RapidAPI failed, trying multi-cookie yt-dlp...")
                        yt_multi = YouTubeMultiCookieDownloader()
                        result = await yt_multi.download(text, mode="audio", downloads_path=settings.DOWNLOADS_PATH)

                    if not result:
                        raise Exception("YouTube yuklab bo'lmadi")
                else:
                    # Boshqa linklar uchun oddiy downloader
                    downloader = MediaDownloader()

                    # 1) Video sifatida urinamiz
                    try:
                        result = await downloader.download(text, mode="video")
                    except Exception:
                        result = None

                    # 2) Agar video bo'lmasa, audio sifatida urinamiz
                    if not result:
                        result = await downloader.download(text, mode="audio")

                file_path = result["file_path"]
                title = result.get("title", "Media")

                await _send_local_file(message, file_path, title)

                await status_msg.delete()
            except Exception as e:
                # So'nggi chora: URLni to'g'ridan-to'g'ri yuborib ko'ramiz
                try:
                    if any(text.lower().endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".gif", ".webp")):
                        await message.answer_photo(text, caption="✅")
                    else:
                        await message.answer_video(text, caption="✅", supports_streaming=True)
                    await status_msg.delete()
                except Exception:
                    safe_msg = str(e).encode('ascii', 'ignore').decode()
                    logger.error("Direct link download error: %s", safe_msg)
                    try:
                        await status_msg.edit_text(MESSAGES["error_generic"], parse_mode=None)
                    except Exception:
                        await message.answer(MESSAGES["error_generic"])
            finally:
                cleanup_file(file_path)
    else:
        # Treat as search query
        status_msg = await message.answer(MESSAGES["searching"])

        try:
            extractor = MediaExtractor()
            # Kengaytirilgan qidiruv: bir martada 40 tagacha natija olib, sahifalab ko'rsatamiz
            all_results = await extractor.search(text, max_results=40)

            if not all_results:
                await status_msg.edit_text(MESSAGES["error_not_found"])
                return

            # Natijalarni keshga saqlaymiz va 1-sahifani ko'rsatamiz
            query_id = search_cache.store(text, all_results)
            page = 1
            page_size = 8

            message_text, keyboard = get_search_results_markup(
                all_results, page=page, page_size=page_size, query_id=query_id
            )

            # ✅ Qidiruv natijalarini ko'rsatish (sahifalangan, 8 tadan)
            await status_msg.edit_text(
                f"🎵 Natijalar: \"{text}\"\n\n{message_text}\n\n👇 Raqamni tanlang:",
                reply_markup=keyboard,
                parse_mode=None
            )

        except Exception as e:
            logger.error(f"Search error: {e}")
            await status_msg.edit_text(MESSAGES["error_generic"])


@router.callback_query(F.data.startswith("search:"))
async def handle_search_result_callback(callback: CallbackQuery, state: FSMContext):
    """Handle search result selection - download audio directly."""
    data_parts = callback.data.split(":", 1)

    if len(data_parts) != 2:
        await callback.answer("Xatolik yuz berdi", show_alert=True)
        return

    url_id = data_parts[1]

    # ✅ Close tugmasi bosilganda qidiruv natijalarini o'chirish
    if url_id == "close":
        try:
            await callback.message.delete()
            await callback.answer("❌ Qidiruv natijalari yopildi")
        except Exception as e:
            logger.error(f"Error deleting search results: {e}")
            await callback.answer("Xatolik yuz berdi", show_alert=True)
        return

    # Retrieve URL from cache
    url = url_cache.get(url_id)
    if not url:
        await callback.answer("URL topilmadi. Qayta urinib ko'ring.", show_alert=True)
        return

    # Check cache first - INSTANT!
    cached_file_id = audio_cache.get(url)
    if cached_file_id:
        logger.info(f"Cache hit! Sending cached audio instantly")
        try:
            # Send from cache - ULTRA TEZ! No download!
            await callback.message.answer_audio(
                cached_file_id,
                caption="✅ (Cache)"
            )
            # ✅ Qidiruv natijalarini O'CHIRMASLIK
            await callback.answer("✅ Yuborildi!")
            return
        except Exception as e:
            logger.warning(f"Cache failed, downloading: {e}")
            # Cache expired or invalid, continue to download

    # ✅ Yuklanish xabari berish (qidiruv natijalari o'chmasin)
    await callback.answer("⏳ Yuklanmoqda...", show_alert=False)

    # ✅ Alohida yuklanish xabari yuborish
    download_msg = await callback.message.answer(MESSAGES["downloading"])

    file_path = None
    try:
        # ✅ YouTube uchun RapidAPI ishlatish, fallback yt-dlp
        if is_youtube_url(url):
            from bot.config.settings import settings

            # Try RapidAPI first
            yt_downloader = RapidAPIYouTubeDownloader()
            result = await yt_downloader.download(url, mode="audio", downloads_path=settings.DOWNLOADS_PATH)

            # Fallback to multi-cookie yt-dlp if RapidAPI fails
            if not result:
                logger.warning("RapidAPI failed, trying multi-cookie yt-dlp...")
                yt_multi = YouTubeMultiCookieDownloader()
                result = await yt_multi.download(url, mode="audio", downloads_path=settings.DOWNLOADS_PATH)

                if not result:
                    raise Exception("YouTube yuklab bo'lmadi (RapidAPI va multi-cookie yt-dlp)")
        else:
            # Boshqa linklar uchun oddiy downloader
            downloader = MediaDownloader()
            result = await downloader.download(url, mode="audio")

        title = result["title"]

        # Send audio to user
        # ✅ Check if it's a direct URL (RapidAPI) or local file
        if result.get("direct_url"):
            # RapidAPI - send URL directly (Telegram downloads it)
            # ✅ Retry mechanism for flood control
            max_retries = 3
            retry_delay = 2
            sent_message = None

            for attempt in range(max_retries):
                try:
                    sent_message = await callback.message.answer_audio(
                        result["direct_url"],
                        title=title,
                        caption=f"✅ {title}",
                        read_timeout=90,  # ✅ 90 soniya timeout
                        write_timeout=90,
                        connect_timeout=30
                    )
                    break  # Success!
                except Exception as send_error:
                    if "flood control" in str(send_error).lower() or "retry after" in str(send_error).lower():
                        if attempt < max_retries - 1:
                            # Extract wait time from error if possible
                            import re
                            match = re.search(r'retry after (\d+)', str(send_error), re.IGNORECASE)
                            wait_time = int(match.group(1)) if match else retry_delay
                            logger.info(f"⏳ Flood control: waiting {wait_time}s before retry {attempt+1}/{max_retries}")
                            await asyncio.sleep(wait_time)
                        else:
                            raise  # Last attempt failed
                    else:
                        raise  # Not a flood control error

            file_path = None  # No local file to cleanup
        else:
            # Local file - send from disk
            file_path = result["file_path"]
            audio_file = FSInputFile(file_path)
            sent_message = await callback.message.answer_audio(
                audio_file,
                title=title,
                caption=f"✅ {title}"
            )

        # Cache the file_id for future instant sends!
        if sent_message.audio:
            audio_cache.store(url, sent_message.audio.file_id)
            logger.info(f"Cached audio file_id for future use")

        # ✅ Faqat yuklanish xabarini o'chirish
        await download_msg.delete()

    except Exception as e:
        logger.error(f"Search result download error: {e}")
        # Escape special characters for Markdown
        error_text = str(e)[:100].replace('_', '\\_').replace('', '\\').replace('[', '\\[').replace('`', '\\`')
        await download_msg.edit_text(
            f"{MESSAGES['error_generic']}\n\nXato: {error_text}",
            parse_mode=None
        )
    finally:
        # Faylni darhol o'chirish
        cleanup_file(file_path)


@router.callback_query(F.data.startswith("searchnav:"))
async def handle_search_pagination(callback: CallbackQuery):
    """
    Handle pagination for search results: 'searchnav:<query_id>:<page>'
    """
    try:
        _, qid, page_str = callback.data.split(":", 2)
        page = int(page_str)
    except Exception:
        await callback.answer()
        return

    cached = search_cache.get(qid)
    if not cached:
        await callback.answer("⏳ Qidiruv muddati tugagan. Qayta izlang.", show_alert=True)
        return

    all_results = cached.get("results", [])
    text, kb = get_search_results_markup(
        all_results, page=page, page_size=8, query_id=qid
    )

    await callback.answer()
    try:
        await callback.message.edit_text(
            f"🎵 Natijalar: \"{cached.get('query', '')}\"\n\n{text}\n\n👇 Raqamni tanlang:",
            reply_markup=kb,
            parse_mode=None
        )
    except Exception:
        # Fallback: send new message if edit fails
        await callback.message.answer(
            f"🎵 Natijalar: \"{cached.get('query', '')}\"\n\n{text}\n\n👇 Raqamni tanlang:",
            reply_markup=kb
        )


@router.callback_query(F.data.startswith("dl"))
async def handle_download_callback(callback: CallbackQuery, state: FSMContext):
    """Handle download format selection."""
    data_parts = callback.data.split(":", 2)

    if len(data_parts) != 2:
        await callback.answer("Xatolik yuz berdi", show_alert=True)
        return

    # Parse callback data: "dl_audio:url_id" or "dl_video:url_id"
    callback_type = data_parts[0]  # "dl_audio" or "dl_video"
    url_id = data_parts[1]

    # Determine mode from callback type
    mode = "audio" if "audio" in callback_type else "video"

    # Retrieve URL from cache
    url = url_cache.get(url_id)
    if not url:
        await callback.answer("URL topilmadi. Qayta urinib ko'ring.", show_alert=True)
        return

    await callback.answer()
    await callback.message.edit_text(MESSAGES["downloading"])

    file_path = None
    try:
        downloader = MediaDownloader()
        result = await downloader.download(url, mode=mode)

        file_path = result["file_path"]
        title = result["title"]

        # Send file to user using FSInputFile
        media_file = FSInputFile(file_path)
        if mode == "audio":
            await callback.message.answer_audio(
                media_file,
                title=title,
                caption=f"✅ {title}"
            )
        else:
            await callback.message.answer_video(
                media_file,
                caption=f"✅ {title}"
            )

        await callback.message.answer(MESSAGES["success"])

    except Exception as e:
        logger.error(f"Download error: {e}")
        # Escape special characters for Markdown
        error_text = str(e)[:100].replace('_', '\\_').replace(' ', ' ').replace('[', '\\[').replace('`', '\\`')
        await callback.message.answer(
            f"{MESSAGES['error_generic']}\n\nXato: {error_text}",
            parse_mode=None  # Disable Markdown for error messages
        )
    finally:
        # Faylni darhol o'chirish
        cleanup_file(file_path)