# 🚀 RapidAPI Setup - YouTube 100% Ishlaydi

## Nega RapidAPI?
- ✅ YouTube blocks yo'q
- ✅ Cookies kerak emas
- ✅ Proxy kerak emas
- ✅ 100% barqaror
- ✅ Arzon ($5-10/oy)

## 1️⃣ RapidAPI akkaunt ochish

1. **Ro'yxatdan o'ting:**
   https://rapidapi.com/auth/sign-up

2. **Tasdiqlang:** Email'ingizni tekshiring

## 2️⃣ YouTube API'ga obuna bo'ling

### Variant A: YouTube to MP3 (Audio uchun)
1. https://rapidapi.com/ytjar/api/youtube-mp36
2. **"Subscribe to Test"** tugmasini bosing
3. **Basic plan** tanlang (500 requests/oy - **FREE!**)
4. Yoki **Pro plan** ($5/oy - 3000 requests)

### Variant B: YouTube Video Download (Video + Audio)
1. https://rapidapi.com/ytjar/api/youtube-video-download-info
2. **"Subscribe to Test"** tugmasini bosing
3. **Basic plan** tanlang (100 requests/oy - **FREE!**)
4. Yoki **Pro plan** ($10/oy - 1000 requests)

## 3️⃣ API Key olish

1. API sahifasida **"Endpoints"** bo'limiga o'ting
2. O'ng tarafda **"X-RapidAPI-Key"** ko'rinadi
3. Key'ni nusxalang (masalan: `abc123def456...`)

## 4️⃣ .env fayliga qo'shish

**Lokalda** (kompyuterda):
```bash
# .env fayliga qo'shing:
RAPIDAPI_KEY=YOUR_KEY_HERE
```

**Serverda:**
```bash
ssh root@YOUR-SERVER-IP
cd /root/music_downloader_bot1
nano .env

# Qo'shing:
RAPIDAPI_KEY=YOUR_KEY_HERE

# Saqlang: Ctrl+O, Enter, Ctrl+X
```

## 5️⃣ Botni restart qiling

```bash
pm2 restart my_bot
pm2 logs my_bot
```

## 6️⃣ Test qiling

Telegram botda:
1. Qidiruv: `imagine dragons believer`
2. Natijani tanlang
3. ✅ Yuklab olishi kerak!

---

## 💰 Narxlar

### FREE plan:
- YouTube MP3: 500 requests/oy - **$0**
- YouTube Video: 100 requests/oy - **$0**

### PRO plan:
- YouTube MP3: 3000 requests/oy - **$5/oy**
- YouTube Video: 1000 requests/oy - **$10/oy**

---

## ⚡ Afzalliklari

1. **Tezlik** - RapidAPI serverlari juda tez
2. **Barqarorlik** - 99.9% uptime
3. **Qo'llab-quvvatlash** - 24/7 support
4. **Monitoring** - Har bir request'ni ko'ra olasiz

---

## 🔧 Muammolar

### "Rate limit exceeded"
- FREE plan limitiga yetgansiz
- **Yechim:** Pro plan sotib oling yoki keyingi oy kuting

### "Invalid API key"
- Key noto'g'ri yoki eskirgan
- **Yechim:** RapidAPI'da yangi key oling

### "API not subscribed"
- API'ga obuna bo'lmagan
- **Yechim:** RapidAPI'da "Subscribe" tugmasini bosing

---

## 📊 Qancha request kerak?

- 100 foydalanuvchi/kun × 5 qo'shiq = **500 requests/kun**
- **15,000 requests/oy** kerak bo'ladi

**Tavsiya:** Pro plan ($5-10/oy) yoki ikki akkaunt oching (FREE+FREE)
