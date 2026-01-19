# bot/handlers/download.py
import logging
import os
import io
import asyncio
import requests
import yt_dlp
import json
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
            caption="👉@yukla_tube_bot"
        )
    elif ext in image_exts:
        await message.answer_photo(
            media_file,
            caption="👉@yukla_tube_bot"
        )
    else:
        await message.answer_video(
            media_file,
            caption="👉@yukla_tube_bot"
        )


async def download_youtube_shorts(message: Message, url: str, status_msg: Message):
    """
    YouTube Shorts videolarini yuklash - 5 ta usul bilan.
    """

    # ===== USUL 1: Y2Mate API (ENG ISHONCHLI, BEPUL) =====
    try:
        logger.info("🎬 Method 1: Y2Mate API")

        # Video ID ni extract qilish
        import re
        video_id = None

        shorts_match = re.search(r'/shorts/([a-zA-Z0-9_-]+)', url)
        if shorts_match:
            video_id = shorts_match.group(1)

        if not video_id:
            youtu_be_match = re.search(r'youtu\.be/([a-zA-Z0-9_-]+)', url)
            if youtu_be_match:
                video_id = youtu_be_match.group(1)

        if not video_id:
            watch_match = re.search(r'[?&]v=([a-zA-Z0-9_-]+)', url)
            if watch_match:
                video_id = watch_match.group(1)

        if not video_id:
            raise Exception("Video ID topilmadi")

        logger.info(f"📹 Video ID: {video_id}")

        # Y2Mate API chaqiruvi
        api_url = "https://www.y2mate.com/mates/analyzeV2/ajax"

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': '*/*',
            'Origin': 'https://www.y2mate.com',
            'Referer': 'https://www.y2mate.com/',
        }

        data = {
            'k_query': f'https://www.youtube.com/watch?v={video_id}',
            'k_page': 'home',
            'hl': 'en',
            'q_auto': '0'
        }

        loop = asyncio.get_event_loop()

        logger.info(f"📡 Y2Mate API ga murojaat qilinmoqda...")

        # Step 1: Analyze video
        response = await loop.run_in_executor(
            None,
            lambda: requests.post(api_url, headers=headers, data=data, timeout=30)
        )

        logger.info(f"📥 Y2Mate API javob kodi: {response.status_code}")

        if response.status_code == 200:
            analyze_data = response.json()
            logger.info(f"✅ Analyze successful")

            if analyze_data.get('status') == 'ok':
                links = analyze_data.get('links', {})
                title = analyze_data.get('title', 'YouTube Shorts')

                # 720p yoki eng yaxshi sifatni topish
                download_key = None

                # Try 720p first
                if 'mp4' in links and '720' in links['mp4']:
                    download_key = links['mp4']['720']['k']
                    logger.info("✅ 720p topildi")
                # Then 480p
                elif 'mp4' in links and '480' in links['mp4']:
                    download_key = links['mp4']['480']['k']
                    logger.info("✅ 480p topildi")
                # Then 360p
                elif 'mp4' in links and '360' in links['mp4']:
                    download_key = links['mp4']['360']['k']
                    logger.info("✅ 360p topildi")
                # Any available
                elif 'mp4' in links:
                    for quality in links['mp4'].values():
                        if isinstance(quality, dict) and 'k' in quality:
                            download_key = quality['k']
                            logger.info("✅ Available quality topildi")
                            break

                if download_key:
                    # Step 2: Get download link
                    convert_url = "https://www.y2mate.com/mates/convertV2/index"

                    convert_data = {
                        'vid': video_id,
                        'k': download_key
                    }

                    logger.info(f"📡 Download link olinyapti...")

                    convert_response = await loop.run_in_executor(
                        None,
                        lambda: requests.post(convert_url, headers=headers, data=convert_data, timeout=30)
                    )

                    if convert_response.status_code == 200:
                        convert_result = convert_response.json()

                        if convert_result.get('status') == 'ok':
                            download_url = convert_result.get('dlink')

                            if download_url:
                                logger.info(f"✅ Download URL topildi")

                                # Telegram ga yuborish
                                await message.answer_video(
                                    download_url,
                                    caption=f"🎬 {title[:100]}\n\n👉@yukla_tube_bot",
                                    supports_streaming=True,
                                    read_timeout=120,
                                    write_timeout=120,
                                    connect_timeout=30
                                )

                                await status_msg.delete()
                                logger.info("✅ YouTube Shorts muvaffaqiyatli yuborildi!")
                                return True

            raise Exception("Y2Mate download link topilmadi")

        else:
            raise Exception(f"Y2Mate API error: {response.status_code}")

    except Exception as e1:
        logger.warning(f"⚠️ Usul 1 (Y2Mate) ishlamadi: {e1}")

        # ===== USUL 2: SnapSave API (Zaxira) =====
        try:
            logger.info("🎬 Method 2: SnapSave API")

            # Video ID topish
            import re
            video_id = None

            shorts_match = re.search(r'/shorts/([a-zA-Z0-9_-]+)', url)
            if shorts_match:
                video_id = shorts_match.group(1)

            if not video_id:
                raise Exception("Video ID topilmadi")

            api_url = "https://snapsave.app/action.php"

            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Content-Type': 'application/x-www-form-urlencoded',
                'Accept': '*/*',
                'Origin': 'https://snapsave.app',
                'Referer': 'https://snapsave.app/',
            }

            data = {
                'url': f'https://www.youtube.com/watch?v={video_id}'
            }

            loop = asyncio.get_event_loop()

            logger.info(f"📡 SnapSave API ga murojaat qilinmoqda...")

            response = await loop.run_in_executor(
                None,
                lambda: requests.post(api_url, headers=headers, data=data, timeout=30)
            )

            logger.info(f"📥 SnapSave API javob kodi: {response.status_code}")

            if response.status_code == 200:
                # Parse HTML response for download links
                html = response.text

                # Extract download link using regex
                download_match = re.search(r'href="([^"]+)"[^>]*>720p', html, re.IGNORECASE)
                if not download_match:
                    download_match = re.search(r'href="([^"]+)"[^>]*>480p', html, re.IGNORECASE)
                if not download_match:
                    download_match = re.search(r'href="([^"]+)"[^>]*>360p', html, re.IGNORECASE)

                if download_match:
                    download_url = download_match.group(1)

                    if download_url.startswith('//'):
                        download_url = 'https:' + download_url

                    logger.info(f"✅ SnapSave download URL topildi")

                    await message.answer_video(
                        download_url,
                        caption="🎬 YouTube Shorts\n\n👉@yukla_tube_bot",
                        supports_streaming=True,
                        read_timeout=120,
                        write_timeout=120,
                        connect_timeout=30
                    )

                    await status_msg.delete()
                    logger.info("✅ YouTube Shorts (SnapSave) yuborildi!")
                    return True

            raise Exception("SnapSave ishlamadi")

        except Exception as e2:
            logger.warning(f"⚠️ Usul 2 (SnapSave) ishlamadi: {e2}")

            # ===== USUL 3: Social Media Downloader API =====
            try:
                logger.info("🎬 Method 3: Social Media Video Downloader API")

                api_key = os.getenv("RAPIDAPI_KEY")
                if not api_key:
                    raise Exception("RAPIDAPI_KEY yo'q")

                api_url = "https://social-media-video-downloader.p.rapidapi.com/smvd/get/all"

                headers = {
                    "x-rapidapi-key": api_key,
                    "x-rapidapi-host": "social-media-video-downloader.p.rapidapi.com"
                }

                params = {"url": url}

                loop = asyncio.get_event_loop()

                response = await loop.run_in_executor(
                    None,
                    lambda: requests.get(api_url, headers=headers, params=params, timeout=30)
                )

                if response.status_code == 200:
                    data = response.json()

                    if data.get("success") and data.get("links"):
                        links = data["links"]
                        title = data.get("title", "YouTube Shorts")

                        video_link = None

                        for link in links:
                            if link.get("render") == "video":
                                video_link = link.get("link")
                                break

                        if not video_link and links:
                            video_link = links[0].get("link")

                        if video_link:
                            await message.answer_video(
                                video_link,
                                caption=f"🎬 {title[:100]}\n\n👉@yukla_tube_bot",
                                supports_streaming=True,
                                read_timeout=120,
                                write_timeout=120,
                                connect_timeout=30
                            )

                            await status_msg.delete()
                            return True

                raise Exception("RapidAPI ishlamadi")

            except Exception as e3:
                logger.warning(f"⚠️ Usul 3 (RapidAPI) ishlamadi: {e3}")

                # ===== USUL 4: yt-dlp with fresh cookies =====
                try:
                    logger.info("🎬 Method 4: yt-dlp with cookies")

                    from bot.config.settings import settings
                    yt_multi = YouTubeMultiCookieDownloader()

                    result = await yt_multi.download(
                        url,
                        mode="video",
                        downloads_path=settings.DOWNLOADS_PATH
                    )

                    if result and result.get("file_path"):
                        file_path = result["file_path"]
                        title = result.get("title", "YouTube Shorts")

                        media_file = FSInputFile(file_path)
                        await message.answer_video(
                            media_file,
                            caption=f"🎬 {title[:100]}\n\n👉@yukla_tube_bot"
                        )

                        await status_msg.delete()
                        cleanup_file(file_path)

                        logger.info("✅ YouTube Shorts (yt-dlp) yuborildi!")
                        return True
                    else:
                        raise Exception("yt-dlp natija bermadi")

                except Exception as e4:
                    logger.error(f"❌ Barcha usullar ishlamadi!")
                    logger.error(f"Usul 1 (Y2Mate): {e1}")
                    logger.error(f"Usul 2 (SnapSave): {e2}")
                    logger.error(f"Usul 3 (RapidAPI): {e3}")
                    logger.error(f"Usul 4 (yt-dlp): {e4}")

                    error_text = f"YouTube Shorts yuklab bo'lmadi.\n\n1. Y2Mate: {str(e1)[:35]}\n2. SnapSave: {str(e2)[:35]}\n3. RapidAPI: {str(e3)[:35]}\n4. yt-dlp: {str(e4)[:35]}"

                    await status_msg.edit_text(
                        error_text[:500],
                        parse_mode=None
                    )

                    return False


@router.message(F.text)
async def handle_text(message: Message, state: FSMContext):
    """Handle text messages (URLs or search queries)."""

    current_state = await state.get_state()
    if current_state == MovieBrowsingStates.browsing_movies:
        return

    user_id = message.from_user.id
    is_subscribed = await check_user_subscription(message.bot, user_id)

    if not is_subscribed:
        await message.answer(
            get_subscription_message(),
            reply_markup=get_subscription_keyboard()
        )
        return

    text = message.text.strip()

    if text.startswith(("http://", "https://", "www.")):

        # ✅ INSTAGRAM - VIDEO yuklash (RapidAPI Social)
        if is_instagram_url(text):
            status_msg = await message.answer(MESSAGES["downloading"])

            try:
                # ✅ RapidAPI Social Media Downloader (VIDEO qaytaradi)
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
                        caption="👉@yukla_tube_bot"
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
                                caption="👉@yukla_tube_bot",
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

        # ✅ YOUTUBE SHORTS - VIDEO yuklash (3 fallback usul)
        elif is_youtube_url(text) and ("/shorts/" in text):
            status_msg = await message.answer(MESSAGES["downloading"])

            success = await download_youtube_shorts(message, text, status_msg)

            if not success:
                logger.error("YouTube Shorts yuklanmadi")

        # ✅ YOUTUBE /watch?v= - AUDIO yuklash (musiqa uchun)
        elif is_youtube_url(text):
            status_msg = await message.answer(MESSAGES["downloading"])
            file_path = None

            try:
                from bot.config.settings import settings

                # 1) Try RapidAPI for AUDIO (musiqa)
                yt_downloader = RapidAPIYouTubeDownloader()
                result = await yt_downloader.download(text, mode="audio", downloads_path=settings.DOWNLOADS_PATH)

                if result and result.get("direct_url"):
                    # ✅ Audio URL mavjud - yuborish
                    logger.info(f"✅ Got RapidAPI audio URL: {result.get('title')}")

                    max_retries = 3
                    retry_delay = 2

                    for attempt in range(max_retries):
                        try:
                            await message.answer_audio(
                                result["direct_url"],
                                title=result.get("title", "YouTube Audio"),
                                caption="👉@yukla_tube_bot",
                                read_timeout=90,
                                write_timeout=90,
                                connect_timeout=30
                            )
                            break
                        except Exception as send_error:
                            error_str = str(send_error).lower()
                            if "flood control" in error_str or "retry after" in error_str:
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
                    return

                # 3) Fallback to yt-dlp (disk file)
                if not result or not result.get("direct_url"):
                    logger.warning("RapidAPI failed, trying yt-dlp...")
                    yt_multi = YouTubeMultiCookieDownloader()

                    result = await yt_multi.download(text, mode="video", downloads_path=settings.DOWNLOADS_PATH)
                    if not result:
                        result = await yt_multi.download(text, mode="audio", downloads_path=settings.DOWNLOADS_PATH)

                    if not result:
                        raise Exception("YouTube yuklab bo'lmadi (RapidAPI va yt-dlp)")

                    # Send from disk
                    file_path = result["file_path"]
                    title = result.get("title", "YouTube Media")

                    await _send_local_file(message, file_path, title)
                    await status_msg.delete()

            except Exception as e:
                logger.error(f"YouTube download error: {e}")
                import traceback
                logger.error(f"Traceback: {traceback.format_exc()}")

                error_text = str(e)[:100].replace('_', '\\_').replace(' ', '\\ ').replace('[', '\\[')
                try:
                    await status_msg.edit_text(
                        f"{MESSAGES['error_generic']}\n\nXato: {error_text}",
                        parse_mode=None
                    )
                except:
                    await message.answer(MESSAGES['error_generic'])
            finally:
                cleanup_file(file_path)

        # Facebook/Pinterest
        elif is_facebook_or_pinterest_url(text):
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
                        if item.kind == "image":
                            await message.answer_photo(item.url, caption="👉@yukla_tube_bot")
                        elif item.kind == "video":
                            await message.answer_video(item.url, caption="👉@yukla_tube_bot", supports_streaming=True)
                        else:
                            continue
                        sent += 1
                    except Exception:
                        try:
                            resp = requests.get(item.url, timeout=40)
                            resp.raise_for_status()
                            data = resp.content
                            filename = "image.jpg" if item.kind == "image" else "video.mp4"
                            buf = BufferedInputFile(data, filename=filename)
                            if item.kind == "image":
                                await message.answer_photo(buf, caption="👉@yukla_tube_bot")
                            else:
                                await message.answer_video(buf, caption="👉@yukla_tube_bot", supports_streaming=True)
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

        # Boshqa linklar
        else:
            status_msg = await message.answer(MESSAGES["downloading"])
            file_path = None
            try:
                downloader = MediaDownloader()

                try:
                    result = await downloader.download(text, mode="video")
                except Exception:
                    result = None

                if not result:
                    result = await downloader.download(text, mode="audio")

                file_path = result["file_path"]
                title = result.get("title", "Media")

                await _send_local_file(message, file_path, title)

                await status_msg.delete()
            except Exception as e:
                try:
                    if any(text.lower().endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".gif", ".webp")):
                        await message.answer_photo(text, caption="👉@yukla_tube_bot")
                    else:
                        await message.answer_video(text, caption="👉@yukla_tube_bot", supports_streaming=True)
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
        # Qidiruv
        status_msg = await message.answer(MESSAGES["searching"])

        try:
            extractor = MediaExtractor()
            all_results = await extractor.search(text, max_results=40)

            if not all_results:
                await status_msg.edit_text(MESSAGES["error_not_found"])
                return

            query_id = search_cache.store(text, all_results)
            page = 1
            page_size = 8

            message_text, keyboard = get_search_results_markup(
                all_results, page=page, page_size=page_size, query_id=query_id
            )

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

    if url_id == "close":
        try:
            await callback.message.delete()
            await callback.answer("❌ Qidiruv natijalari yopildi")
        except Exception as e:
            logger.error(f"Error deleting search results: {e}")
            await callback.answer("Xatolik yuz berdi", show_alert=True)
        return

    url = url_cache.get(url_id)
    if not url:
        await callback.answer("URL topilmadi. Qayta urinib ko'ring.", show_alert=True)
        return

    cached_file_id = audio_cache.get(url)
    if cached_file_id:
        logger.info(f"Cache hit! Sending cached audio instantly")
        try:
            await callback.message.answer_audio(
                cached_file_id,
                caption="👉@yukla_tube_bot"
            )
            await callback.answer("✅ Yuborildi!")
            return
        except Exception as e:
            logger.warning(f"Cache failed, downloading: {e}")

    await callback.answer("⏳ Yuklanmoqda...", show_alert=False)
    download_msg = await callback.message.answer(MESSAGES["downloading"])

    file_path = None
    try:
        if is_youtube_url(url):
            from bot.config.settings import settings

            yt_downloader = RapidAPIYouTubeDownloader()
            result = await yt_downloader.download(url, mode="audio", downloads_path=settings.DOWNLOADS_PATH)

            if not result:
                logger.warning("RapidAPI failed, trying multi-cookie yt-dlp...")
                yt_multi = YouTubeMultiCookieDownloader()
                result = await yt_multi.download(url, mode="audio", downloads_path=settings.DOWNLOADS_PATH)

                if not result:
                    raise Exception("YouTube yuklab bo'lmadi")
        else:
            downloader = MediaDownloader()
            result = await downloader.download(url, mode="audio")

        title = result["title"]

        max_retries = 3
        retry_delay = 2
        sent_message = None

        if result.get("direct_url"):
            for attempt in range(max_retries):
                try:
                    sent_message = await callback.message.answer_audio(
                        result["direct_url"],
                        title=title,
                        caption="👉@yukla_tube_bot",
                        read_timeout=90,
                        write_timeout=90,
                        connect_timeout=30
                    )
                    break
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

            file_path = None
        else:
            file_path = result["file_path"]
            audio_file = FSInputFile(file_path)
            sent_message = await callback.message.answer_audio(
                audio_file,
                title=title,
                caption="👉@yukla_tube_bot"
            )

        if sent_message.audio:
            audio_cache.store(url, sent_message.audio.file_id)
            logger.info(f"Cached audio file_id")

        await download_msg.delete()

    except Exception as e:
        logger.error(f"Search result download error: {e}")
        error_text = str(e)[:100].replace('_', '\\_').replace(' ', '\\ ').replace('[', '\\[').replace('`', '\\`')
        await download_msg.edit_text(
            f"{MESSAGES['error_generic']}\n\nXato: {error_text}",
            parse_mode=None
        )
    finally:
        cleanup_file(file_path)


@router.callback_query(F.data.startswith("searchnav:"))
async def handle_search_pagination(callback: CallbackQuery):
    """Handle pagination for search results."""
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

    callback_type = data_parts[0]
    url_id = data_parts[1]

    mode = "audio" if "audio" in callback_type else "video"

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

        media_file = FSInputFile(file_path)
        if mode == "audio":
            await callback.message.answer_audio(
                media_file,
                title=title,
                caption="👉@yukla_tube_bot"
            )
        else:
            await callback.message.answer_video(
                media_file,
                caption="👉@yukla_tube_bot"
            )

        await callback.message.answer(MESSAGES["success"])

    except Exception as e:
        logger.error(f"Download error: {e}")
        error_text = str(e)[:100].replace('_', '\\_').replace(' ', '\\ ').replace('[', '\\[').replace('`', '\\`')
        await callback.message.answer(
            f"{MESSAGES['error_generic']}\n\nXato: {error_text}",
            parse_mode=None
        )
    finally:
        cleanup_file(file_path)