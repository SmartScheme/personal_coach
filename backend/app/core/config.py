from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "Iron Form AI"
    ENVIRONMENT: str = "production"  # "development" faqat lokal .env da: tg_id orqali auth bypass yoqiladi
    DEV_AUTH_BYPASS: bool = True  # development'da ?tg_id= bilan kirish; ochiq tunnel orqali sinashda False qiling
    TIMEZONE: str = "Asia/Tashkent"  # proaktiv eslatmalar (08:30/14:30/20:30) shu vaqt zonasida
    CORS_ORIGINS: str = "http://localhost:3000"  # vergul bilan ajratilgan; production'da WEBAPP_URL

    # Telegram Bot
    TELEGRAM_BOT_TOKEN: str = "1234567890:ABCdefGHIjklMNOpqrSTUvwxYZ_SampleTok"
    BOT_POLLING: bool = True  # lokal sinov serverlari uchun false: bitta token bilan ikki polling to'qnashmasin
    BOT_USERNAME: str = "peak_coach_bot"
    WEBAPP_URL: str = "https://tma.peakcoach.ai"
    WEBHOOK_SECRET: str = "change-me-in-production"  # Telegram webhook secret_token (A-Z a-z 0-9 _ -)
    PRO_PRICE_UZS: int = 67000  # PRO / oy (Payme va karta, so'mda)
    COMMUNITY_URL: str = "https://t.me/+Nsw2N1mNy9xkNDQy"  # foydalanuvchilar guruhi (haftalik challenge)
    COMMUNITY_CHAT_ID: int = 0  # bot guruhga admin qilingach logdan olinadi; 0 — guruh funksiyalari o'chiq
    OFFER_PRICE_UZS: int = 49000  # trial tugagandan keyin 24 soat amal qiladigan birinchi oy narxi
    PRO_LAUNCH_OFFER: bool = True  # "Birinchi mijozlar uchun maxsus narx" belgisi; narx oshganda false qiling
    PRO_STARS_PRICE: int = 250  # PRO / oy (Telegram Stars)
    PRO_DAYS: int = 30
    PRO_WEEK_PRICE_UZS: int = 9900  # arzon kirish: 7 kunlik PRO (karta) — to'lashni sinab ko'rish to'sig'i past bo'lsin
    PRO_WEEK_DAYS: int = 7
    # Bepul foydalanuvchi limitlari (PRO — cheksiz)
    FREE_FOOD_PHOTOS_PER_DAY: int = 3
    FREE_CHAT_PER_DAY: int = 5
    FREE_SCANS_PER_MONTH: int = 1

    # AI: OpenAI-mos har qanday provayder. Bo'sh qoldirsangiz OpenAI ishlatiladi.
    # Misollar: Ollama http://localhost:11434/v1 | GitHub Models https://models.github.ai/inference | Groq https://api.groq.com/openai/v1
    AI_BASE_URL: Optional[str] = None
    AI_API_KEY: Optional[str] = None  # bo'sh bo'lsa OPENAI_API_KEY ishlatiladi
    AI_VISION_MODEL: str = "gpt-4o"  # rasm tahlili (skan) uchun vision-model
    AI_CHAT_MODEL: str = "gpt-4o-mini"  # suhbat va ovqat matni

    # Ovoz -> matn: Azure AI Speech (Fast Transcription) ustuvor, bo'lmasa Groq Whisper
    AZURE_SPEECH_API_KEY: Optional[str] = None
    AZURE_SPEECH_REGION: Optional[str] = None  # masalan: uaenorth, westeurope

    # AI Keys
    OPENAI_API_KEY: str = "YOUR_OPENAI_KEY"
    GROQ_API_KEY: str = "YOUR_GROQ_KEY"

    # Database & Cache
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/peak_fitness"
    REDIS_URL: str = "redis://localhost:6379/0"

    # Payments
    # Humo kartaga to'g'ridan-to'g'ri o'tkazma (karta bo'sh bo'lsa bu usul o'chiq)
    HUMO_CARD_NUMBER: Optional[str] = None
    HUMO_CARD_HOLDER: Optional[str] = None
    ADMIN_TG_IDS: str = ""  # vergul bilan: karta to'lovlarini tasdiqlaydigan Telegram ID'lar
    CARD_NOTIFY_SECRET: Optional[str] = None  # bank xabarini uzatuvchi (SMS Forwarder) uchun maxfiy kalit
    PAYME_MERCHANT_ID: Optional[str] = None
    PAYME_SECRET_KEY: Optional[str] = None
    CLICK_SERVICE_ID: Optional[str] = None
    CLICK_SECRET_KEY: Optional[str] = None

    class Config:
        env_file = (".env", "../.env")  # backend/ ichidan yoki loyiha ildizidan
        extra = "allow"

settings = Settings()
