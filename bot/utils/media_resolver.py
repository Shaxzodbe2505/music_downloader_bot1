import re
import json
import html
from dataclasses import dataclass
from typing import List, Optional
from urllib.parse import urlparse, urljoin

import requests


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


def _is_domain(url: str, domains: tuple[str, ...]) -> bool:
    try:
        netloc = urlparse(url).netloc.lower()
    except Exception:
        return False
    return any(netloc.endswith(d) or netloc == d for d in domains)


def resolve_media(url: str, timeout: int = 20) -> List[MediaItem]:
    """
    Resolve direct media (videos/images) from a Facebook or Pinterest URL.

    Returns a list of MediaItem with direct media urls.
    Raises ValueError if platform unsupported or no media found.
    """
    if _is_domain(url, _FB_DOMAINS):
        items = _resolve_facebook(url, timeout=timeout)
    elif _is_domain(url, _PIN_DOMAINS):
        items = _resolve_pinterest(url, timeout=timeout)
    else:
        raise ValueError("Unsupported platform for media resolution")

    if not items:
        raise ValueError("No downloadable media found for the provided link")

    return items
import re
import json
import html
from dataclasses import dataclass
from typing import List, Optional
from urllib.parse import urlparse, urljoin

import requests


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


def _is_domain(url: str, domains: tuple[str, ...]) -> bool:
    try:
        netloc = urlparse(url).netloc.lower()
    except Exception:
        return False
    return any(netloc.endswith(d) or netloc == d for d in domains)


def resolve_media(url: str, timeout: int = 20) -> List[MediaItem]:
    """
    Resolve direct media (videos/images) from a Facebook or Pinterest URL.

    Returns a list of MediaItem with direct media urls.
    Raises ValueError if platform unsupported or no media found.
    """
    if _is_domain(url, _FB_DOMAINS):
        items = _resolve_facebook(url, timeout=timeout)
    elif _is_domain(url, _PIN_DOMAINS):
        items = _resolve_pinterest(url, timeout=timeout)
    else:
        raise ValueError("Unsupported platform for media resolution")

    if not items:
        raise ValueError("No downloadable media found for the provided link")

    return items


def _http_get(url: str, timeout: int = 20, allow_redirects: bool = True) -> requests.Response:
    resp = requests.get(url, headers=_DEFAULT_HEADERS, timeout=timeout, allow_redirects=allow_redirects)
    resp.raise_for_status()
    return resp


def _extract_meta_content(html_text: str, property_name: str) -> Optional[str]:
    # Match <meta property="og:video:url" content="..."> or name="..."
    pattern = re.compile(
        r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]+content=["\']([^"\']+)["\']' % re.escape(property_name),
        re.IGNORECASE,
    )
    m = pattern.search(html_text)
    if m:
        return html.unescape(m.group(1))
    return None


def _resolve_facebook(url: str, timeout: int = 20) -> List[MediaItem]:
    """
    Try to extract media from public Facebook post/video URLs.
    Strategies:
      - og:video, og:video:url, og:video:secure_url
      - og:image for photo posts
      - embedded JSON fields: "hd_src", "sd_src", "playable_url"
    """
    # Follow short fb.watch and redirect chains
    resp = _http_get(url, timeout=timeout, allow_redirects=True)
    text = resp.text

    items: list[MediaItem] = []

    # Try OpenGraph video tags
    for key in ("og:video:url", "og:video:secure_url", "og:video"):
        vid = _extract_meta_content(text, key)
        if vid:
            items.append(MediaItem(kind="video", url=vid))

    # If no video found, attempt JSON keys that FB often embeds
    if not items:
        # Unescape JS-escaped URLs
        # Look for hd_src, sd_src, playable_url
        candidates = []
        for key in ("hd_src", "sd_src", "playable_url", "playable_url_quality_hd", "playable_url_quality_sd"):
            # "hd_src":"https:\\/\\/video.xx.fbcdn.net\\/..."
            pattern = re.compile(rf'"{key}"\s*:\s*"([^"]+)"')
            for m in pattern.finditer(text):
                val = m.group(1)
                val = val.encode("utf-8").decode("unicode_escape")
                val = val.replace("\\/", "/")
                val = html.unescape(val)
                if val.startswith("http"):
                    candidates.append(val)

        # prefer hd first
        seen = set()
        for u in candidates:
            if u not in seen:
                items.append(MediaItem(kind="video", url=u))
                seen.add(u)

    # Try image if video not found (photo posts)
    if not items:
        img = _extract_meta_content(text, "og:image")
        if img:
            items.append(MediaItem(kind="image", url=img))

    return items


def _resolve_pinterest(url: str, timeout: int = 20) -> List[MediaItem]:
    """
    Extract media from Pinterest pin URLs.
    Strategies:
      - Follow pin.it short links
      - Parse __PWS_DATA__ JSON for videos/images if present
      - Fallback to OpenGraph meta tags: og:video / og:image
    """
    # Follow shorteners (pin.it)
    resp = _http_get(url, timeout=timeout, allow_redirects=True)
    final_url = resp.url
    text = resp.text

    items: list[MediaItem] = []

    # Attempt to parse embedded JSON
    # <script id="__PWS_DATA__" type="application/json"> ... </script>
    m = re.search(
        r'<script[^>]+id=["\']__PWS_DATA__["\'][^>]*>\s*({.*?})\s*</script>',
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if m:
        try:
            data = json.loads(m.group(1))
            # Heuristic: search for media contents deep in the dict
            items.extend(_extract_media_from_pws_data(data))
        except Exception:
            pass

    # Fallback: OpenGraph tags
    if not items:
        vid = _extract_meta_content(text, "og:video") or _extract_meta_content(text, "og:video:url")
        if vid:
            items.append(MediaItem(kind="video", url=vid))

    if not items:
        img = _extract_meta_content(text, "og:image")
        if img:
            items.append(MediaItem(kind="image", url=img))

    # Normalize relative URLs, just in case
    normed: list[MediaItem] = []
    for it in items:
        if it.url.startswith("//"):
            parsed = urlparse(final_url)
            it.url = f"{parsed.scheme}:{it.url}"
        elif it.url.startswith("/"):
            it.url = urljoin(final_url, it.url)
        normed.append(it)
    return normed


def _extract_media_from_pws_data(data: dict) -> List[MediaItem]:
    """
    Traverse Pinterest PWS JSON to find video/image URLs.
    This is heuristic and may vary as Pinterest changes structure.
    """
    found: list[MediaItem] = []

    def walk(obj):
        if isinstance(obj, dict):
            # Common keys where URLs may be stored
            # e.g., {"url": "...", "video_list": {"V_720P": {"url": "..."}}, "images": {"orig": {"url": "..."}}}
            if "video_list" in obj and isinstance(obj["video_list"], dict):
                for v in obj["video_list"].values():
                    if isinstance(v, dict):
                        u = v.get("url")
                        if isinstance(u, str) and u.startswith("http"):
                            found.append(MediaItem(kind="video", url=u))
            if "images" in obj and isinstance(obj["images"], dict):
                for v in obj["images"].values():
                    if isinstance(v, dict):
                        u = v.get("url")
                        if isinstance(u, str) and u.startswith("http"):
                            found.append(MediaItem(kind="image", url=u))
            # Generic "url" fields with hints
            if "url" in obj and isinstance(obj["url"], str):
                u = obj["url"]
                if u.startswith("http"):
                    # Guess type by extension pattern
                    if re.search(r"\.(mp4|mov|m4v|webm)(\?|$)", u, re.I):
                        found.append(MediaItem(kind="video", url=u))
                    elif re.search(r"\.(jpe?g|png|gif|webp)(\?|$)", u, re.I):
                        found.append(MediaItem(kind="image", url=u))
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for v in obj:
                walk(v)

    walk(data)

    # Deduplicate while preserving order
    dedup: list[MediaItem] = []
    seen = set()
    for it in found:
        key = (it.kind, it.url)
        if key not in seen:
            dedup.append(it)
            seen.add(key)
    return dedup

def _http_get(url: str, timeout: int = 20, allow_redirects: bool = True) -> requests.Response:
    resp = requests.get(url, headers=_DEFAULT_HEADERS, timeout=timeout, allow_redirects=allow_redirects)
    resp.raise_for_status()
    return resp


def _extract_meta_content(html_text: str, property_name: str) -> Optional[str]:
    # Match <meta property="og:video:url" content="..."> or name="..."
    pattern = re.compile(
        r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]+content=["\']([^"\']+)["\']' % re.escape(property_name),
        re.IGNORECASE,
    )
    m = pattern.search(html_text)
    if m:
        return html.unescape(m.group(1))
    return None


def _resolve_facebook(url: str, timeout: int = 20) -> List[MediaItem]:
    """
    Try to extract media from public Facebook post/video URLs.
    Strategies:
      - og:video, og:video:url, og:video:secure_url
      - og:image for photo posts
      - embedded JSON fields: "hd_src", "sd_src", "playable_url"
    """
    # Follow short fb.watch and redirect chains
    resp = _http_get(url, timeout=timeout, allow_redirects=True)
    text = resp.text

    items: list[MediaItem] = []

    # Try OpenGraph video tags
    for key in ("og:video:url", "og:video:secure_url", "og:video"):
        vid = _extract_meta_content(text, key)
        if vid:
            items.append(MediaItem(kind="video", url=vid))

    # If no video found, attempt JSON keys that FB often embeds
    if not items:
        # Unescape JS-escaped URLs
        # Look for hd_src, sd_src, playable_url
        candidates = []
        for key in ("hd_src", "sd_src", "playable_url", "playable_url_quality_hd", "playable_url_quality_sd"):
            # "hd_src":"https:\\/\\/video.xx.fbcdn.net\\/..."
            pattern = re.compile(rf'"{key}"\s*:\s*"([^"]+)"')
            for m in pattern.finditer(text):
                val = m.group(1)
                val = val.encode("utf-8").decode("unicode_escape")
                val = val.replace("\\/", "/")
                val = html.unescape(val)
                if val.startswith("http"):
                    candidates.append(val)

        # prefer hd first
        seen = set()
        for u in candidates:
            if u not in seen:
                items.append(MediaItem(kind="video", url=u))
                seen.add(u)

    # Try image if video not found (photo posts)
    if not items:
        img = _extract_meta_content(text, "og:image")
        if img:
            items.append(MediaItem(kind="image", url=img))

    return items


def _resolve_pinterest(url: str, timeout: int = 20) -> List[MediaItem]:
    """
    Extract media from Pinterest pin URLs.
    Strategies:
      - Follow pin.it short links
      - Parse __PWS_DATA__ JSON for videos/images if present
      - Fallback to OpenGraph meta tags: og:video / og:image
    """
    # Follow shorteners (pin.it)
    resp = _http_get(url, timeout=timeout, allow_redirects=True)
    final_url = resp.url
    text = resp.text

    items: list[MediaItem] = []

    # Attempt to parse embedded JSON
    # <script id="__PWS_DATA__" type="application/json"> ... </script>
    m = re.search(
        r'<script[^>]+id=["\']__PWS_DATA__["\'][^>]*>\s*({.*?})\s*</script>',
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if m:
        try:
            data = json.loads(m.group(1))
            # Heuristic: search for media contents deep in the dict
            items.extend(_extract_media_from_pws_data(data))
        except Exception:
            pass

    # Fallback: OpenGraph tags
    if not items:
        vid = _extract_meta_content(text, "og:video") or _extract_meta_content(text, "og:video:url")
        if vid:
            items.append(MediaItem(kind="video", url=vid))

    if not items:
        img = _extract_meta_content(text, "og:image")
        if img:
            items.append(MediaItem(kind="image", url=img))

    # Normalize relative URLs, just in case
    normed: list[MediaItem] = []
    for it in items:
        if it.url.startswith("//"):
            parsed = urlparse(final_url)
            it.url = f"{parsed.scheme}:{it.url}"
        elif it.url.startswith("/"):
            it.url = urljoin(final_url, it.url)
        normed.append(it)
    return normed


def _extract_media_from_pws_data(data: dict) -> List[MediaItem]:
    """
    Traverse Pinterest PWS JSON to find video/image URLs.
    This is heuristic and may vary as Pinterest changes structure.
    """
    found: list[MediaItem] = []

    def walk(obj):
        if isinstance(obj, dict):
            # Common keys where URLs may be stored
            # e.g., {"url": "...", "video_list": {"V_720P": {"url": "..."}}, "images": {"orig": {"url": "..."}}}
            if "video_list" in obj and isinstance(obj["video_list"], dict):
                for v in obj["video_list"].values():
                    if isinstance(v, dict):
                        u = v.get("url")
                        if isinstance(u, str) and u.startswith("http"):
                            found.append(MediaItem(kind="video", url=u))
            if "images" in obj and isinstance(obj["images"], dict):
                for v in obj["images"].values():
                    if isinstance(v, dict):
                        u = v.get("url")
                        if isinstance(u, str) and u.startswith("http"):
                            found.append(MediaItem(kind="image", url=u))
            # Generic "url" fields with hints
            if "url" in obj and isinstance(obj["url"], str):
                u = obj["url"]
                if u.startswith("http"):
                    # Guess type by extension pattern
                    if re.search(r"\.(mp4|mov|m4v|webm)(\?|$)", u, re.I):
                        found.append(MediaItem(kind="video", url=u))
                    elif re.search(r"\.(jpe?g|png|gif|webp)(\?|$)", u, re.I):
                        found.append(MediaItem(kind="image", url=u))
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for v in obj:
                walk(v)

    walk(data)

    # Deduplicate while preserving order
    dedup: list[MediaItem] = []
    seen = set()
    for it in found:
        key = (it.kind, it.url)
        if key not in seen:
            dedup.append(it)
            seen.add(key)
    return dedup
