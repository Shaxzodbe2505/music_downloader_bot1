# 🔧 YouTube Download Fix - Server uchun

## Muammo
YouTube serverdan kelgan so'rovlarni "bot" deb tanib, blocklaydi:
```
ERROR: [youtube] Sign in to confirm you're not a bot
```

## ✅ Yechim: Fresh Cookies + Proxy

### 1️⃣ Kompyuterda yangi cookies oling

**Chrome/Edge:**
1. YouTube.com ga kiring (login qiling!)
2. "Get cookies.txt LOCALLY" extension'ni o'rnating:
   https://chrome.google.com/webstore/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc
3. YouTube sahifasida extension'ni bosing
4. `cookies.txt` yuklab oling

**Firefox:**
1. YouTube.com ga kiring
2. "cookies.txt" extension'ni o'rnating:
   https://addons.mozilla.org/en-US/firefox/addon/cookies-txt/
3. YouTube sahifasida extension → Export cookies

### 2️⃣ Serverga yuklang

**Windows PowerShell / Git Bash:**
```bash
scp cookies.txt root@YOUR-SERVER-IP:/root/music_downloader_bot1/
```

**Linux/Mac:**
```bash
scp cookies.txt root@YOUR-SERVER-IP:/root/music_downloader_bot1/
```

### 3️⃣ Serverda tekshiring

```bash
ssh root@YOUR-SERVER-IP

cd /root/music_downloader_bot1

# Fayl borligini tekshiring
ls -lah cookies.txt

# Ichidagi ma'lumot to'g'ri ekanligini tekshiring (1-5 qator)
head -5 cookies.txt

# Botni restart qiling
pm2 restart my_bot

# Loglarni kuzating
pm2 logs my_bot --lines 50
```

### 4️⃣ Test qiling

Telegram botga:
1. Qidiruv: `imagine dragons believer`
2. Birinchi natijani tanlang
3. Agar yuklab olsa - ishladi! ✅

---

## 🔄 Cookies har 2-3 oyda yangilanishi kerak

Agar YouTube yana blocklasa, cookies'ni qayta yangilang (yuqoridagi qadamlar).

---

## 🎯 Hozirgi arxitektura

1. **Qidiruv** - ScrapingBee API (YouTube blocks'dan aylanadi)
2. **Yuklab olish** - yt-dlp + cookies + proxy rotation
3. **Instagram** - instaloader/yt-dlp
4. **Boshqa** - yt-dlp

---

## ⚠️ Agar hali ham ishlamasa

Serveringizning IP manzili YouTube tomonidan bloklangan bo'lishi mumkin.

**Yechim:** VPN yoki premium proxy xizmati kerak.
