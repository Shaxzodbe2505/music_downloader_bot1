# 🔄 Multi-Cookie + IPv6 Setup - YouTube Blok Yo'q!

## Strategiya

1. **Ko'plab cookies** - har bir so'rovda boshqa cookie
2. **IPv6 rotation** - har safar boshqa IP address
3. **Random delays** - bot emasligimizni ko'rsatish
4. **Fallback** - bitta ishlamasa, keyingisiga o'tish

---

## 1️⃣ Ko'plab Cookies Tayyorlash

### Har xil kompyuterdan/brauzerdan cookies oling:

**Cookie 1 - Chrome (o'z kompyuteringiz):**
```
1. YouTube.com ga kiring (login)
2. "Get cookies.txt LOCALLY" extension
3. cookies.txt ni `cookies1.txt` deb saqlang
```

**Cookie 2 - Firefox (boshqa kompyuter yoki VPN bilan):**
```
1. VPN yoqing (boshqa mamlakat)
2. YouTube ga yangi akkaunt bilan kiring
3. cookies.txt ni `cookies2.txt` deb saqlang
```

**Cookie 3 - Incognito/boshqa akkaunt:**
```
1. Yana boshqa akkaunt/IP
2. cookies.txt ni `cookies3.txt` deb saqlang
```

### Serverga yuklang:

```bash
scp cookies1.txt root@YOUR-SERVER:/root/music_downloader_bot1/
scp cookies2.txt root@YOUR-SERVER:/root/music_downloader_bot1/
scp cookies3.txt root@YOUR-SERVER:/root/music_downloader_bot1/
```

---

## 2️⃣ IPv6 Setup (Digital Ocean)

### IPv6 ni yoqish:

```bash
# Serverda
# Digital Ocean dropletda IPv6 avtomatik yoqilgan

# Tekshirish
ip -6 addr show scope global

# Natija:
# 2604:a880:400:d0::1234:5001/64
# 2604:a880:400:d0::1234:5002/64
# ...
```

### Agar IPv6 yo'q bo'lsa:

1. Digital Ocean Dashboard → Droplet → Settings
2. **Enable IPv6**
3. Dropletni restart qiling

---

## 3️⃣ Qanday Ishlaydi

**Har bir YouTube download:**

1. Bot random cookies faylni tanlaydi: `cookies2.txt`
2. Bot random IPv6 ni tanlaydi: `2604:a880:400:d0::1234:5002`
3. 1-3 soniya kutadi (random)
4. Yuklab olishni boshlaydi

**YouTube ko'rishi:**
- Har safar boshqa IP
- Har safar boshqa brauzer (cookies boshqa)
- Har safar boshqa vaqt oralig'i

**Natija:** YouTube siz botman deb o'ylamaydi! ✅

---

## 4️⃣ Foydalanish

Bot avtomatik ravishda:
- `cookies*.txt` fayllarni topadi
- IPv6 addresslarni oladi
- Har bir so'rovda rotation qiladi

**Hech narsa qilish shart emas!**

---

## 5️⃣ Monitoring

```bash
# Serverda
tail -f logs/bot.log | grep "Multi-cookie"

# Ko'rinishi:
# Multi-cookie downloader: 3 cookies, 10 IPv6s
# Attempt 1: cookie=cookies2.txt, ipv6=2604:a880:...
# Attempt 2: cookie=cookies1.txt, ipv6=2604:a880:...
```

---

## 6️⃣ Afzalliklari

✅ **YouTube blocks yo'q** - har safar "yangi foydalanuvchi"
✅ **Ko'p so'rov** - cheklash yo'q
✅ **Barqaror** - bitta cookie blocklansa, keyingisi ishlaydi
✅ **Tez** - no VPN lag
✅ **Bepul** - Digital Ocean IPv6 bepul

---

## 7️⃣ Qo'shimcha Maslahatlar

1. **5-10 ta cookies** yig'ing - eng yaxshi
2. **Har oyda yangilang** - cookies eskiradi
3. **Har xil mamlakat** - turli joylardan cookies
4. **Har xil akkaunt** - YouTube family plan ishlatsa yaxshi

---

## 🎯 Natija

**100+ so'rov/kun** - hech qanday block yo'q!

YouTube sizni "oddiy foydalanuvchi" deb ko'radi chunki:
- Har safar boshqa IP (IPv6)
- Har safar boshqa session (cookies)
- Inson kabi harakat qilasiz (random delays)
