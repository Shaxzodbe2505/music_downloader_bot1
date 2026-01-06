import html
import json
import re
from dataclasses import dataclass
from typing import List, Optional, Iterable
from urllib.parse import urlparse

import requests

try:
    import yt_dlp
except Exception:  # pragma: no cover
    yt_dlp = None  # handled gracefully below


@dataclass
class MediaItem:
    kind: str  # "video" or "image"
    url: str
    filename: Optional[str] = None


_DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


_FB_DOMAINS = (
    "facebook.com",
    "m.facebook.com",
    "fb.watch",
)

_PIN_DOMAINS = (
    "pinterest.com",
    "www.pinterest.com",
    "pin.it",
)


def _is_supported(url: str) -> bool:
    try:
        netloc = urlparse(url).netloc.lower()
    except Exception:
        return False
    return any(netloc.endswith(d) or netloc == d for d in _FB_DOMAINS + _PIN_DOMAINS)


def resolve_media(url: str, timeout: int = 25) -> List[MediaItem]:
    """
    Resolve direct media from a Facebook or Pinterest URL.

    Strategy:
      1) Try yt-dlp (best for FB/Pinterest videos).
      2) Fallback to OpenGraph meta parsing for images/videos.
    """
    if not _is_supported(url):
        raise ValueError("Unsupported platform for media resolution")

    # 1) Try yt-dlp if available
    items: List[MediaItem] = []
    if yt_dlp is not None:
        items = _resolve_with_ytdlp(url)
    # 2) Fallback to OG meta parsing if nothing found
    if not items:
        items = _resolve_with_og(url, timeout=timeout)

    if not items:
        raise ValueError("No downloadable media found for the provided link")

    return items


def _resolve_with_ytdlp(url: str) -> List[MediaItem]:
    items: List[MediaItem] = []

    if yt_dlp is None:
        return items

    # Prefer direct MP4 progressive links; avoid HLS/DASH
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": False,
        "noprogress": True,
        # Prefer progressive MP4 with audio+video over separate streams
        "format": "(b[acodec!=none][vcodec!=none][ext=mp4][protocol^=http]/b[acodec!=none][ext=mp4]/bv*+ba/best[ext=mp4]/best)",
        "http_headers": _DEFAULT_HEADERS,
    }

    def _best_video_from_formats(formats: Iterable[dict]) -> Optional[str]:
        # Prefer progressive mp4 with BOTH video and audio
        cand_av = []
        cand_v = []
        for f in formats or []:
            url = f.get("url")
            ext = (f.get("ext") or "").lower()
            proto = (f.get("protocol") or "").lower()
            vcodec = f.get("vcodec")
            acodec = f.get("acodec")
            if not url or not url.startswith("http"):
                continue
            if proto.startswith(("m3u8", "hls", "dash")):
                continue
            if ext and ext != "mp4":
                continue

            height = f.get("height") or 0
            tbr = f.get("tbr") or 0

            # audio+video stream
            if (vcodec and vcodec != "none") and (acodec and acodec != "none"):
                cand_av.append((height, tbr, url))
            # video-only stream
            elif vcodec and vcodec != "none":
                cand_v.append((height, tbr, url))

        if cand_av:
            cand_av.sort(reverse=True)
            return cand_av[0][2]
        if cand_v:
            cand_v.sort(reverse=True)
            return cand_v[0][2]

        # Fallback to any direct http(s) URL that likely contains audio
        for f in formats or []:
            url = f.get("url")
            proto = (f.get("protocol") or "").lower()
            acodec = f.get("acodec")
            if url and url.startswith("http") and not proto.startswith(("m3u8", "hls", "dash")) and acodec and acodec != "none":
                return url

        # Final fallback: any direct http(s) URL
        for f in formats or []:
            url = f.get("url")
            proto = (f.get("protocol") or "").lower()
            if url and url.startswith("http") and not proto.startswith(("m3u8", "hls", "dash")):
                return url
        return None

    def _collect_from_entry(entry: dict):
        # Video first
        direct = entry.get("url")
        formats = entry.get("formats")
        if formats:
            chosen = _best_video_from_formats(formats)
            if chosen:
                items.append(MediaItem(kind="video", url=chosen))
                return
        if direct and direct.startswith("http"):
            # Sometimes 'url' is already a direct progressive link
            items.append(MediaItem(kind="video", url=direct))
            return
        # Static image (Pinterest pins)
        thumbs = entry.get("thumbnails") or []
        if thumbs:
            # pick largest
            best = sorted(
                [t for t in thumbs if isinstance(t, dict) and t.get("url")],
                key=lambda t: (t.get("height") or 0, t.get("width") or 0),
                reverse=True,
            )
            if best:
                items.append(MediaItem(kind="image", url=best[0]["url"]))

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            info = ydl.extract_info(url, download=False)
        except Exception:
            return items  # fallback will try OG

    if not info:
        return items

    if "entries" in info and isinstance(info["entries"], list):
        for entry in info["entries"]:
            if isinstance(entry, dict):
                _collect_from_entry(entry)
                if len(items) >= 5:
                    break
    elif isinstance(info, dict):
        _collect_from_entry(info)

    return items


def _resolve_with_og(url: str, timeout: int = 20) -> List[MediaItem]:
    items: List[MediaItem] = []
    try:
        resp = requests.get(url, headers=_DEFAULT_HEADERS, timeout=timeout, allow_redirects=True)
        resp.raise_for_status()
        text = resp.text
    except Exception:
        return items

    def _meta(prop: str) -> Optional[str]:
        pattern = re.compile(
            r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]+content=["\']([^"\']+)["\']' % re.escape(prop),
            re.IGNORECASE,
        )
        m = pattern.search(text)
        if m:
            return html.unescape(m.group(1))
        return None

    # Video candidates
    for key in ("og:video:url", "og:video:secure_url", "og:video"):
        v = _meta(key)
        if v and v.startswith("http"):
            items.append(MediaItem(kind="video", url=v))
            break

    # Image fallback
    if not items:
        img = _meta("og:image")
        if img and img.startswith("http"):
            items.append(MediaItem(kind="image", url=img))

    return items
