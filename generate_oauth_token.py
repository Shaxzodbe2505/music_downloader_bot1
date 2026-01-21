#!/usr/bin/env python3
"""
OAuth Token Generator for YouTube pytubefix

Bu skript YouTube OAuth tokenini generatsiya qiladi.
Bir marta ishga tushirish kifoya.

Qanday ishlatish:
1. Terminalda ishga tushiring: python generate_oauth_token.py
2. Ekranga chiqadigan Google Device kodini ko'chirib oling
3. Brauzerda https://www.google.com/device ga kiring
4. Kodni kiritib, Google akkauntingizga kiring
5. Tasdiqlangandan so'ng, yt_oauth_token.json fayli yaratiladi

Bu fayl YouTube OAuth tokenini saqlaydi va serveringizni YouTube'ga
"tasdiqlangan qurilma" sifatida tanit adi.

⚠️ IMPORTANT: yt_oauth_token.json faylini .gitignore ga qo'shing!
"""

from pytubefix import YouTube
from pathlib import Path
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def generate_oauth_token():
    """Generate OAuth token for YouTube."""

    logger.info("=" * 60)
    logger.info("🔐 YouTube OAuth Token Generator")
    logger.info("=" * 60)
    logger.info("")
    logger.info("Bu skript YouTube OAuth tokenini yaratadi.")
    logger.info("Token faylini bir marta yaratish kifoya.")
    logger.info("")

    # Token file path (loyiha katalogida)
    token_file = Path(__file__).parent / "yt_oauth_token.json"

    if token_file.exists():
        logger.warning("⚠️ yt_oauth_token.json allaqachon mavjud!")
        response = input("Qayta yaratishni xohlaysizmi? (y/n): ").lower()
        if response != 'y':
            logger.info("❌ Bekor qilindi")
            return
        logger.info("♻️ Qayta yaratilmoqda...")

    logger.info("")
    logger.info("=" * 60)
    logger.info("📱 Google Device Code avtorizatsiyasi")
    logger.info("=" * 60)
    logger.info("")
    logger.info("Quyidagi bosqichlarni bajaring:")
    logger.info("1. Pastdagi Device Code ni ko'chirib oling")
    logger.info("2. Brauzerda https://www.google.com/device ga kiring")
    logger.info("3. Kodni joylashtiring va Google akkauntiga kiring")
    logger.info("4. YouTube'ga kirish huquqini bering")
    logger.info("")
    logger.info("-" * 60)

    try:
        # Test YouTube URL (har qanday YouTube video)
        test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

        # Initialize YouTube with OAuth
        # Bu jarayonda terminal oynasida Device Code ko'rinadi
        yt = YouTube(
            test_url,
            use_oauth=True,
            allow_oauth_cache=True,
            token_file=str(token_file)
        )

        # OAuth jarayonini boshlash uchun biror operatsiya bajaramiz
        title = yt.title

        logger.info("")
        logger.info("-" * 60)
        logger.info("")
        logger.info("✅ OAuth token muvaffaqiyatli yaratildi!")
        logger.info(f"📁 Fayl: {token_file}")
        logger.info(f"🎵 Test video: {title}")
        logger.info("")
        logger.info("=" * 60)
        logger.info("✅ TAYYOR! Endi botingiz YouTube bilan ishlashi mumkin.")
        logger.info("=" * 60)
        logger.info("")
        logger.info("⚠️ MUHIM:")
        logger.info("   - yt_oauth_token.json faylini .gitignore ga qo'shing!")
        logger.info("   - Bu faylni boshqalarga yubormang!")
        logger.info("")

    except KeyboardInterrupt:
        logger.info("")
        logger.warning("❌ Foydalanuvchi tomonidan bekor qilindi")
    except Exception as e:
        logger.error("")
        logger.error("=" * 60)
        logger.error("❌ XATOLIK!")
        logger.error("=" * 60)
        logger.error(f"Xato: {e}")
        logger.error("")
        logger.error("Yechim:")
        logger.error("1. Internetingizni tekshiring")
        logger.error("2. pytubefix o'rnatilganligini tekshiring: pip install pytubefix>=6.0.0")
        logger.error("3. Google Device Code ni to'g'ri kiritganingizni tekshiring")
        logger.error("")
        raise


if __name__ == "__main__":
    try:
        generate_oauth_token()
    except Exception:
        exit(1)
