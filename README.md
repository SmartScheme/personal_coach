# ⚡️ PEAK AI FITNESS COACH & TELEGRAM MINI APP (TMA)
## 🚀 LOYIHANI ISHGA TUSHIRISH VA FOYDALANISH QO'LLANMASI (README)

Ushbu loyiha O'zbekiston va Xalqaro bozor uchun mo'ljallangan, Telegram ichidan chiqmasdan ishlaydigan **All-in-One Cho'ntakdagi AI Murabbiy** ekotizimidir.

---

### 📁 Loyiha Strukturasi:
- `backend/` — FastAPI REST API + Aiogram 3 Telegram Bot + AI Vision & STT (Groq / OpenAI).
- `webapp/` — Next.js 14 + Tailwind CSS Telegram Mini App (Dark Mode, One-Thumb UX).
- `start_dev.sh` — 1-bosishda butun loyihani (Redis, Backend, TMA) ishga tushiruvchi skript.
- `Desktop/PEAK_AI_FITNESS_COACH_MASTER_SYSTEM.md` — To'liq biznes va arxitektura topshirig'i.

---

### ⚙️ Tezkor Ishga Tushirish (3 Qadam):

1. **Sozlamalarni kiritish:**
   `.env.example` dan `.env` nusxasini oling:
   ```bash
   cp .env.example .env
   ```
   Va `.env` fayliga o'zingizning Telegram Bot Tokeningiz va AI kalitlaringizni yozing:
   - `TELEGRAM_BOT_TOKEN=...`
   - `OPENAI_API_KEY=...`
   - `GROQ_API_KEY=...`

2. **Loyiha serverlarini yoqish:**
   ```bash
   ./start_dev.sh
   ```

3. **Havolalar:**
   - 📡 **Backend API & Swagger:** [http://localhost:8000/docs](http://localhost:8000/docs)
   - 📱 **Telegram Mini App (TMA):** [http://localhost:3000](http://localhost:3000)

---

### 💎 Asosiy Funksiyalar:
- **Hero / Archetype Mode:** Toji Fushiguro, Baki Hanma, Guts, CBum proporsiyalari.
- **Titan Standarti (Intensivlik):** Easy (6 ta) $\rightarrow$ Survival (10 ta mashq + Drop-set + Superset).
- **Avtomat Razminka:** Og'ir toshlar uchun 20kg bo'sh grif, 55% va 80% ishchi vaznli warm-up setlar.
- **RAM-Only AI Body Scanner:** 100% maxfiy tana yog' foizi va posture diagnostikasi.
- **Vision Calorie Tracker:** O'zbek taomlari (to'y oshi, somsa, sho'rva) va global menyu.
- **Muscle Recovery Heatmap:** Mushaklar tiklanishining qizil/sariq/yashil xaritasi.
- **Retention & Habit Loop:** Duolingo olov streeki, Muscle decay signallari va 30 kunlik timelapse.

---

### 🧪 Testlar
Python **3.12** tavsiya etiladi (`requirements.txt` versiyalari shunga mos).
```bash
cd backend && pip install -r requirements-dev.txt && pytest
```

### 🔐 Autentifikatsiya
Mini App har so'rovda `X-Telegram-Init-Data` sarlavhasini yuboradi, backend uni HMAC-SHA256 bilan tekshiradi (`backend/app/core/deps.py`).
Lokal sinov uchun `.env` da `ENVIRONMENT=development` va `DEV_TG_ID=<sizning telegram id>` qo'ying — shunda TMA brauzerda ham ochiladi (production'da bu o'chiq).

### 🚢 Production (Docker Compose + avtomatik SSL)
1. `.env` da `DOMAIN`, `POSTGRES_PASSWORD`, `WEBAPP_URL=https://<DOMAIN>`, `WEBHOOK_SECRET`, bot va AI kalitlarini to'ldiring (`ENVIRONMENT` compose'da `production` qilib qo'yiladi).
2. `docker compose -f docker-compose.prod.yml --env-file .env up -d --build`
3. Caddy SSL ni o'zi oladi; bot webhook'i backend ishga tushganda o'rnatiladi.

### ✅ Spetsifikatsiya holati (`PEAK_AI_FITNESS_COACH_MASTER_SYSTEM.md`)
| Bo'lim | Holat |
| :--- | :--- |
| 5 qahramon (Fight Club bilan), 80 mashq seed (ishga tushganda avtomat) | ✅ |
| Titan 4 rejim (6/7/8/10), razminka, superset juftlik, 1-Tap almashtirish | ✅ |
| Heatmap (0–40 / 41–80 / 81–100) va mashq yakunida charchoq yozilishi | ✅ |
| RAM-only Body Scan, Groq ovoz, ovqat Vision, Xolodilnik | ✅ (OpenAI/Groq kalitlari bilan) |
| Streak/Freeze, decay alert, 08:30 / 14:30 / 20:30 eslatmalar | ✅ |
| Freemium: 1-kun bepul, keyin PRO (402 paywall), Telegram Stars | ✅ |
| TMA sahifalari backend'ga ulangan (dashboard, workout, nutrition, profile) | ✅ |
| Arena (daraja/XP, 1v1 duel + do'st havolasi, Boss Fight, PR ulashish), dashboard Body Scan kartochkasi | ✅ haqiqiy ma'lumot |
| Payme / Click to'lovlari | ❌ ulanmagan |
| Alembic migratsiyalari (hozir `create_all`) | ❌ |
| Virtual Avatar, 30-kunlik Timelapse, B2B Coach Cabinet, Cloudflare R2 videolar | ❌ |
