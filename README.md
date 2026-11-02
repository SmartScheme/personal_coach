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
