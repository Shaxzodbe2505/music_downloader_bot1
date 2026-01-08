# 🔥 Telethon Setup - Telegram Kanallaridan Musiqa Qidirish

## 1️⃣ Telegram API Credentials Olish

Telethon sizning shaxsiy Telegram akkauntingiz orqali ishlaydi va kanallardan musiqa qidirib topa oladi.

### API ID va API Hash olish:

1. **my.telegram.org** ga kiring
   - Telefon raqamingiz bilan login qiling
   - Kod SMS orqali keladi

2. **API development tools** ga o'ting
   - https://my.telegram.org/apps

3. **Create new application** tugmasini bosing
   - App title: `Music Downloader Bot`
   - Short name: `music_bot`
   - Platform: `Other`

4. **API ID** va **API Hash** oling
   - Misol:
     - API ID: `12345678`
     - API Hash: `0123456789abcdef0123456789abcdef`

5. Bu ma'lumotlarni **SAQLANG** - bu sirli ma'lumotlar!

---

## 2️⃣ .env fayliga qo'shish

**Lokalda va serverda `.env` fayliga qo'shing:**

```env
# Telegram MTProto API (for Telethon)
TELEGRAM_API_ID=12345678
TELEGRAM_API_HASH=0123456789abcdef0123456789abcdef
TELEGRAM_PHONE=+998901234567
```

**Muhim:**
- `TELEGRAM_API_ID` - raqam
- `TELEGRAM_API_HASH` - 32 belgili string
- `TELEGRAM_PHONE` - telefon raqamingiz (+998 bilan)

---

## 3️⃣ Birinchi marta ishga tushirish

Birinchi safar Telethon sizdan **verification code** so'raydi.

### Lokalda:

```bash
python bot/main.py
```

Bot konsolda:
```
Please enter the code you received: 12345
```

SMS orqali kelgan kodni kiriting.

### Serverda:

Serverda interaktiv kod kiritish qiyin. Shuning uchun:

**A-variant: Lokalda session yaratish**

```bash
# Lokalda
python -c "from telethon import TelegramClient; client = TelegramClient('music_bot_session', API_ID, API_HASH); client.start(phone='+998901234567')"
```

Bu `music_bot_session.session` faylini yaratadi.

**Keyin serverga yuklang:**
```bash
scp music_bot_session.session root@YOUR-SERVER:/root/music_downloader_bot1/
```

**B-variant: Serverda interaktiv**

```bash
# Serverda
ssh root@YOUR-SERVER
cd /root/music_downloader_bot1
python3 -c "from telethon import TelegramClient; client = TelegramClient('music_bot_session', API_ID, API_HASH); client.start(phone='+998901234567')"
```

Kod kiriting va session yaratiladi.

---

## 4️⃣ Musiqa kanallari ro'yxati

Bot quyidagi kanallardan qidiradi (o'zingiz qo'shishingiz mumkin):

```
@mp3_musikalar
@uzbek_music_mp3
@music_world_uz
@top_music_uz
@yangi_qoshiqlar
```

**Muhim:** Botni (yoki o'zingizni) bu kanallarga qo'shishingiz kerak!

---

## 5️⃣ Xavfsizlik

⚠️ **MUHIM:**

1. **API credentials** ni hech kimga bermang
2. `.env` faylni git'ga commit qilmang (`.gitignore`da bor)
3. `*.session` fayllarni ham git'ga qo'shmang
4. Session fayl sirli - uni himoyalang

---

## 6️⃣ Limitlar

Telegram limitlari:

- **Qidiruv:** Cheksiz
- **Download:** Kuniga ~30-50 GB
- **API calls:** Sekundiga ~30 ta

Bu limitlar juda yuqori - oddiy bot uchun yetadi.

---

## 7️⃣ Ishlash printsipi

1. Foydalanuvchi qidiruv kiritadi: `Oltin qanot`
2. Bot Telethon orqali kanallardagi barcha postlarni qidiradi
3. Audio fayllar topiladi va ro'yxat ko'rsatiladi
4. Foydalanuvchi tanlagan musiqani bot `file_id` orqali yuboradi (tez!)

---

## 8️⃣ Afzalliklari

✅ **YouTube blocks yo'q** - to'g'ridan-to'g'ri Telegram
✅ **Tez** - file_id orqali instant yuborish
✅ **Bepul** - hech qanday to'lov yo'q
✅ **Katta kanallar** - millionlab musiqa
✅ **Barqaror** - Telegram serverlari

---

## 🚀 Tayyor!

Setup tugagach, bot musiqa qidirishni Telegram kanallaridan boshlaydi!
