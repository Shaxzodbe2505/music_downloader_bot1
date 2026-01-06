import asyncio
import io
import re
from typing import Iterable, List, Tuple

import requests
from aiogram import Router, F
from aiogram.types import Message, BufferedInputFile

from bot.utils.media_resolver import resolve_media, MediaItem


router = Router(name="facebook_pinterest_downloader")


_URL_REGEX = re.compile(r"https?://[^\s]+")

_FB_PIN_DOMAIN_REGEX = re.compile(
    r"https?://(?:www\.)?(?:m\.)?(?:facebook\.com|fb\.watch|pinterest\.[a-z.]+)/\S*",
    re.IGNORECASE,
)


def _find_urls(text: str) -> List[str]:
    return _URL_REGEX.findall(text or "")


def _filter_supported(urls: Iterable[str]) -> List[str]:
    return [u for u in urls if _FB_PIN_DOMAIN_REGEX.match(u)]


def _filename_from_url(url: str, fallback: str) -> str:
    # Try to guess filename from path
    name = url.rsplit("/", 1)[-1]
    name = name.split("?")[0].split("#")[0]
    if not name or "." not in name:
        return fallback
    return name


def _download_bytes(url: str, timeout: int = 30) -> Tuple[bytes, str, str]:
    """
    Download content and return (bytes, filename, content_type)
    """
    resp = requests.get(
        url,
        stream=True,
        timeout=timeout,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": url,
        },
    )
    resp.raise_for_status()
    content_type = resp.headers.get("Content-Type", "").lower()
    # Buffer into memory; for very large files you may want temp files
    data = resp.content

    # filename heuristic from disposition or URL
    filename = "media"
    disp = resp.headers.get("Content-Disposition")
    if disp:
        m = re.search(r'filename\*=UTF-8\'\'([^;]+)', disp)
        if not m:
            m = re.search(r'filename="?([^";]+)"?', disp)
        if m:
            filename = m.group(1)

    if filename == "media":
        filename = _filename_from_url(url, "media")

    # Ensure extension by content-type if missing
    if "." not in filename:
        if "video" in content_type:
            ext = "mp4" if "mp4" in content_type else "mp4"
            filename = f"{filename}.{ext}"
        elif "image" in content_type:
            if "jpeg" in content_type or "jpg" in content_type:
                ext = "jpg"
            elif "png" in content_type:
                ext = "png"
            elif "webp" in content_type:
                ext = "webp"
            elif "gif" in content_type:
                ext = "gif"
            else:
                ext = "jpg"
            filename = f"{filename}.{ext}"

    return data, filename, content_type


@router.message(F.text.func(lambda t: bool(t) and _FB_PIN_DOMAIN_REGEX.search(t)))
async def handle_fb_pinterest_links(message: Message):
    """
    Detect Facebook/Pinterest links in a message, resolve direct media, download and send.
    """
    urls = _filter_supported(_find_urls(message.text or ""))
    if not urls:
        return

    # Process each supported URL found; limit to a few to avoid flooding
    max_links = 3
    processed = 0
    for url in urls:
        if processed >= max_links:
            break
        processed += 1

        try:
            media_items = resolve_media(url)
        except Exception as e:
            # Notify user about failure for this URL but continue others
            await message.reply(f"Ushbu havola uchun media topilmadi yoki qo'llab-quvvatlanmaydi:\n{url}")
            continue

        # Limit number of media per link to avoid flooding
        to_send = media_items[:5]
        for item in to_send:
            try:
                data, filename, ctype = _download_bytes(item.url)
                buf = BufferedInputFile(io.BytesIO(data).getvalue(), filename=filename)

                if item.kind == "image":
                    await message.answer_photo(buf, caption="Rasm yuklandi ✅")
                elif item.kind == "video":
                    # Note: For very large videos, Telegram might require streaming by URL or file size limits
                    await message.answer_video(buf, caption="Video yuklandi ✅", supports_streaming=True)
                else:
                    await message.reply(f"Topilgan media tipi qo'llab-quvvatlanmaydi: {item.kind}")
                # Be a bit polite to avoid rate limiting
                await asyncio.sleep(0.4)
            except Exception:
                # Try fallback: send by URL if direct upload failed
                try:
                    if item.kind == "image":
                        await message.answer_photo(item.url, caption="Rasm yuklandi ✅ (URL orqali)")
                    elif item.kind == "video":
                        await message.answer_video(item.url, caption="Video yuklandi ✅ (URL orqali)", supports_streaming=True)
                    else:
                        await message.reply("Media yuborishda xatolik yuz berdi.")
                except Exception:
                    await message.reply("Media yuklab yuborishda xatolik yuz berdi.")
