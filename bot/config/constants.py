# bot/config/constants.py
"""Application constants."""

# Supported platforms (internal use only)
SUPPORTED_DOMAINS = {
    "youtube.com",
    "youtu.be",
    "m.youtube.com",
    "www.youtube.com",
    "instagram.com",
    "www.instagram.com",
}

# File formats
AUDIO_FORMAT = "mp3"
VIDEO_FORMAT = "mp4"

# User-facing messages (platform-agnostic)
MESSAGES = {
    "start": (
        "👋 Welcome! Send me:\n"
        "• A search query to find audio/video\n"
        "• A direct link to download content\n\n"
        "Use /help for more information."
    ),
    "help": (
        "🎵 **How to use:**\n\n"
        "1️⃣ Send any search query (e.g., 'summer hits 2024')\n"
        "2️⃣ Choose audio or video format\n"
        "3️⃣ Receive your media file\n\n"
        "Or send a direct link to download content.\n\n"
        "⚠️ Limits:\n"
        "• Max file size: 50 MB\n"
        "• Max duration: 10 minutes\n"
        "• Rate limit: 10 requests per 5 minutes"
    ),
    "processing": "⏳ Processing your request...",
    "searching": "🔍 Searching for media...",
    "downloading": "📥 Downloading...",
    "converting": "🔄 Converting audio...",
    "uploading": "📤 Uploading...",
    "rate_limited": "⚠️ Too many requests. Please wait a few minutes.",
    "error_generic": "❌ Unable to process your request. Please try again later.",
    "error_not_found": "❌ No media found matching your query.",
    "error_invalid_link": "❌ Invalid or unsupported link.",
    "error_too_large": "❌ File exceeds maximum size (50 MB).",
    "error_too_long": "❌ Media duration exceeds limit.",
    "success": "✅ Done!",
}

# Callback data prefixes (quality.py ichida ishlatilgan formatga moslashtirish)
CALLBACK_PREFIX = "dl"
CALLBACK_AUDIO = "dl:audio"
CALLBACK_VIDEO = "dl:video"

# Validation patterns
MAX_QUERY_LENGTH = 200
MIN_QUERY_LENGTH = 2