# 🍪 YouTube Cookies Setup Guide

## ❓ Nima uchun cookies kerak?

YouTube serverlardan (VPS/datacenter) kelayotgan so'rovlarni bloklaydi.
Cookies orqali YouTube sizni "haqiqiy foydalanuvchi" deb taniydi.

**Alomat:** `Sign in to confirm you're not a bot` xatoligi

---

## 📥 Cookies qanday olish mumkin?

### **1-usul: Chrome/Edge brauzer (Get cookies.txt kengaytmasi)**

1. **Chrome Web Store**ga kiring:
   ```
   https://chrome.google.com/webstore/category/extensions
   ```

2. **"Get cookies.txt LOCALLY"** kengaytmasini o'rnating
   - Yoki qidiring: `cookies.txt locally`
   - Install qiling

3. **YouTube.com**ga kiring va login qiling
   - Oddiy foydalanuvchi sifatida (botingizning akkaunti emas!)

4. **Kengaytma tugmasini bosing** (Chrome toolbar'da)
   - "Export" tugmasini bosing
   - `cookies.txt` fayli yuklab olinadi

---

### **2-usul: Firefox brauzer**

1. **cookies.txt** kengaytmasini o'rnating:
   ```
   https://addons.mozilla.org/en-US/firefox/addon/cookies-txt/
   ```

2. **YouTube.com**ga kiring

3. **Kengaytma tugmasini bosing**
   - Export cookies
   - Fayl yuklab olinadi

---

### **3-usul: Manual (Python orqali)**

```python
# Agar browserda login qilgan bo'lsangiz
# Browser'dan cookies ni o'qish mumkin

# Chrome uchun:
# C:\Users\<username>\AppData\Local\Google\Chrome\User Data\Default\Cookies

# Lekin kengaytma ishlatish osonroq!
```

---

## 📤 Cookies faylni serverga qanday yuklash?

### **1. Faylni nusxalash:**

```bash
# SCP orqali (local kompyuterdan serverga)
scp cookies.txt root@your-server-ip:/root/music_downloader_bot1/

# Yoki FileZilla, WinSCP kabi dasturlar orqali
```

### **2. Yoki to'g'ridan-to'g'ri yaratish:**

```bash
# Serverga SSH orqali kiring
ssh root@your-server-ip

# Fayl yaratish
nano /root/music_downloader_bot1/cookies.txt

# Ctrl+X, Y, Enter - saqlash
```

---

## ✅ Cookies to'g'ri o'rnatilganini tekshirish

```bash
# Serverda:
cd /root/music_downloader_bot1
ls -la cookies.txt

# Fayl mavjud bo'lishi kerak:
# -rw-r--r-- 1 root root 5678 Jan  7 12:34 cookies.txt
```

---

## 🔄 Botni restart qilish

```bash
pm2 restart my_bot

# Yoki
pm2 restart all
```

---

## 🔍 Loglarni tekshirish

```bash
pm2 logs my_bot --lines 50

# Quyidagi yozuvni ko'rishingiz kerak:
# ✅ Using cookies file: /root/music_downloader_bot1/cookies.txt
```

Agar bu yozuv bo'lmasa:
```
⚠️ No cookies.txt found - YouTube may block requests
```

Demak fayl topilmadi - yo'lni tekshiring!

---

## ⚠️ Muhim eslatmalar

1. **Cookies yangilanadi** - Har 2-3 oyda yangilash kerak
2. **Xavfsizlik** - Cookies shaxsiy ma'lumot, `.gitignore`ga qo'shing
3. **Login** - YouTube'da login qilgan holat kerak
4. **Format** - Netscape format bo'lishi kerak (kengaytma avtomatik qiladi)

---

## 🎯 Cookies.txt namunasi (birinchi qator):

```
# Netscape HTTP Cookie File
# This is a generated file! Do not edit.
.youtube.com	TRUE	/	TRUE	1234567890	CONSENT	PENDING+123
.youtube.com	TRUE	/	FALSE	1234567890	VISITOR_INFO1_LIVE	abcdefghijk
```

---

## 🆘 Agar ishlamasa?

1. **yt-dlp ni yangilang:**
   ```bash
   source /root/music_downloader_bot1/venv/bin/activate
   pip install --upgrade yt-dlp
   pm2 restart my_bot
   ```

2. **Cookies ni qayta oling** - eski bo'lgan bo'lishi mumkin

3. **IP manzilni o'zgartiring** - VPN/Proxy ishlatib ko'ring

4. **Admin bilan bog'laning** 😊

---

## 🎉 Muvaffaqiyat!

Cookies qo'shgandan keyin bot serverda ham kompyuterdagi kabi ishlashi kerak!

**Test:** Musiqa qidiring - xatolik bo'lmasligi kerak ✅
