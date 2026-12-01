<div align="center">

# ⚡️ PEAK — AI Fitness Coach (Telegram Mini App)

**Cho'ntakdagi AI murabbiy: mashq rejasi, rasmdan kaloriya, tana skaneri, streak va arena. Hammasi Telegram ichida.**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![aiogram](https://img.shields.io/badge/aiogram-3-26A5E4?logo=telegram&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-14-000000?logo=nextdotjs&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

</div>

Ushbu loyiha O'zbekiston va xalqaro bozor uchun mo'ljallangan, Telegram ichidan chiqmasdan ishlaydigan **All-in-One cho'ntakdagi AI murabbiy** ekotizimidir. Interfeys 3 tilda: o'zbek, rus, ingliz.

---

### 📁 Loyiha Strukturasi:
- `backend/` — FastAPI REST API + Aiogram 3 Telegram Bot + AI Vision & STT (Groq / OpenAI).
- `webapp/` — Next.js 14 + Tailwind CSS Telegram Mini App (Dark Mode, One-Thumb UX).
- `start_dev.sh` — 1-bosishda butun loyihani (Redis, Backend, TMA) ishga tushiruvchi skript.
- `docs/` — arxitektura va mahsulot hujjatlari; `DEPLOY.md` — serverga chiqarish qo'llanmasi.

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
- **Maqsad tana turi:** 7 ta universal tur (erkak va ayollar uchun): Atletik V-shakl, Kuch va massa, Funksional jangchi, Klassik estetika, Quruq relyef, Atletik qum soati, Tonusli va ozg'in — har biriga o'z mashg'ulot va ovqat strategiyasi.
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
| 5 qahramon, 80 mashq seed (ishga tushganda avtomat) | ✅ |
| Onboarding: til → qahramon → (ixtiyoriy) AI skan → maqsad/daraja/jihoz/bel/jins → bo'y-vazn-yosh → KBJU | ✅ AI kalitisiz ham ishlaydi |
| Titan 4 rejim (darajaga mos 4–10 mashq), razminka, superset, 1-Tap almashtirish, bel/jihoz filtri | ✅ |
| Heatmap (0–40 / 41–80 / 81–100), mashq yakunida charchoq | ✅ |
| RAM-only Body Scan, `/scan` bilan qayta skan va o'zgarishni solishtirish | ✅ (OpenAI kaliti bilan) |
| Ovqat Vision, matn bilan kiritish, Xolodilnik, ovozli xabar → murabbiy (Groq + OpenAI) | ✅ (kalitlar bilan) |
| Streak/Freeze, decay alert, 08:30/14:30/20:30 eslatmalar, obuna tugashiga 3 kun qolganda natija hisoboti | ✅ |
| Virtual Avatar (olov + oqsil + mashq muntazamligi) | ✅ |
| Arena: daraja/XP, 1v1 duel (havola orqali), Boss Fight, PR ulashish | ✅ |
| Freemium: 1-kun bepul, keyin PRO (402), Telegram Stars | ✅ |
| Payme Merchant API (JSON-RPC) + checkout | ✅ protokol bo'yicha sinalgan; jonli uchun Payme merchant akkaunti kerak |
| Alembic migratsiyalari (`alembic upgrade head` konteynerda avtomat) | ✅ |
| Click to'lovi | ❌ (hozircha kerak emas) |
| B2B Coach Cabinet: `/coach` bilan yoqiladi, shogirdlar havola orqali ulanadi (25 tagacha), `/students` va Mini App `/coach` sahifasi | ✅ |
| AI so'rovlariga rate-limit (API 12/daq, bot 15/daq), 3 tilli bot xabarlari, CI (GitHub Actions) | ✅ |
| Mashq animatsiyasi: 80 mashq uchun 2 kadrli harakat (free-exercise-db, Unlicense, `webapp/public/exercises/`) | ✅ (WebM video emas, kadrlar almashadi) |
| Mini App 3 tilda (uz/ru/en): til profil sozlamasidan, Telegram tilidan yoki botdagi tanlovdan olinadi | ✅ |

### 💳 Payme ulash
1. merchant.paycom.uz da kassa oching, "Endpoint URL" = `https://<DOMAIN>/api/v1/payments/payme`.
2. `.env`: `PAYME_MERCHANT_ID`, `PAYME_SECRET_KEY` (Payme bergan kalit), `PRO_PRICE_UZS`.
3. Test rejimda (`ENVIRONMENT` != production) checkout `checkout.test.paycom.uz` ga yo'naltiradi.

### 🤖 Qaysi funksiya AI kalitisiz ishlaydi
| Kalitsiz ✅ | Kalit kerak 🔑 |
| :--- | :--- |
| Onboarding (tugmali), KBJU hisobi, reja, heatmap, arena, duel, Payme/Stars | Rasmdan Body Scan |
| Matn bilan ovqat kiritish (30 ga yaqin o'zbek/global taom, mahalliy baza) va "Xolodilnik" | Ovqat **rasmi** tahlili |
| | Erkin AI suhbat (murabbiy); ovozli xabar uchun Azure AI Speech (`AZURE_SPEECH_API_KEY` + `AZURE_SPEECH_REGION` (uz/ru/en avto-tanlanadi)) yoki Groq Whisper (`GROQ_API_KEY`) |

Provayder `.env` dagi `AI_BASE_URL` / `AI_API_KEY` orqali almashtiriladi (OpenAI, GitHub Models, Groq, Ollama). Lokal 1B model o'zbek tilida yaroqsiz javob beradi — tavsiya etilmaydi.

### 👥 Trener kabineti (B2B)
1. Trener botga `/coach` yozadi → shogirdlar uchun havola oladi (`https://t.me/<bot>?start=coach_<kod>`).
2. Shogird havolani bosadi → trenerga biriktiriladi, trenerga xabar boradi.
3. Trener `/students` yoki Mini App'dagi `/coach` sahifasida shogirdlar olovi va faolligini ko'radi (🟢 ≤1 kun, 🟡 ≤3, 🔴 undan ko'p).

### 🚢 Serverga chiqarish
To'liq qadamma-qadam qo'llanma: [DEPLOY.md](DEPLOY.md) (BotFather, `.env`, Docker Compose + SSL, Payme, backup).

### 📲 Mini App'ni Telegram ichida sinash (lokalda)
Telegram faqat **ochiq HTTPS** manzilni ochadi, shuning uchun `WEBAPP_URL=https://your-domain.com` (soxta) bo'lsa, tugma hech narsa ochmaydi.
Lokal sinash uchun:
```bash
brew install ngrok && ngrok config add-authtoken <sizning token>   # bir marta
TUNNEL=1 ./start_dev.sh
```
Skript ngrok manzilini o'zi `WEBAPP_URL` ga qo'yadi, backend va Mini App'ni ishga tushiradi (`/api` bitta domen orqali ishlaydi).
Ochiq manzilda `?tg_id=` bilan kirish avtomat o'chiriladi (faqat Telegram imzosi o'tadi).
