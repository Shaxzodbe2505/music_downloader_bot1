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
    "searching": "🔍",
    "downloading": "⏳",
    "converting": "🔄 Converting audio...",
    "uploading": "📤 Uploading...",
    "rate_limited": "⚠️ Too many requests. Please wait a few minutes.",
    "error_generic": "So'rovingizni ko'rib bo'lmadi. Keyinroq qayta urinib koring",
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

# Channel subscription settings
REQUIRED_CHANNEL = "@your_channel_username"  # O'zingizning kanal username'ingizni kiriting (@ bilan)
REQUIRED_CHANNEL_ID = -1001234567890  # Kanal ID raqamini kiriting (manfiy bo'lishi kerak)

# Subscription messages
SUBSCRIPTION_MESSAGES = {
    "not_subscribed": (
        "⚠️ **Botdan foydalanish uchun kanalimizga obuna bo'ling!**\n\n"
        "Kanalimizda:\n"
        "🎵 Eng so'nggi musiqalar\n"
        "🎬 Yangi kinolar\n"
        "📢 Bot yangiliklari\n\n"
        "👇 **Quyidagi tugmalardan foydalaning:**"
    ),
    "check_subscription": "✅ Obuna tekshirilmoqda...",
    "subscription_verified": "✅ Obuna tasdiqlandi! Davom eting...",
}