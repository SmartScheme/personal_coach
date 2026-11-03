from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "Peak AI Fitness Coach"
    ENVIRONMENT: str = "production"  # "development" faqat lokal .env da: tg_id orqali auth bypass yoqiladi
    TIMEZONE: str = "Asia/Tashkent"  # proaktiv eslatmalar (08:30/14:30/20:30) shu vaqt zonasida
    CORS_ORIGINS: str = "http://localhost:3000"  # vergul bilan ajratilgan; production'da WEBAPP_URL

    # Telegram Bot
    TELEGRAM_BOT_TOKEN: str = "1234567890:ABCdefGHIjklMNOpqrSTUvwxYZ_SampleTok"
    BOT_USERNAME: str = "peak_coach_bot"
    WEBAPP_URL: str = "https://tma.peakcoach.ai"
    WEBHOOK_SECRET: str = "change-me-in-production"  # Telegram webhook secret_token (A-Z a-z 0-9 _ -)
    PRO_PRICE_UZS: int = 69000  # PRO / oy (Payme, so'mda)
    PRO_STARS_PRICE: int = 250  # PRO / oy (Telegram Stars)
    PRO_DAYS: int = 30

    # AI Keys
    OPENAI_API_KEY: str = "YOUR_OPENAI_KEY"
    GROQ_API_KEY: str = "YOUR_GROQ_KEY"

    # Database & Cache
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/peak_fitness"
    REDIS_URL: str = "redis://localhost:6379/0"

    # Payments
    PAYME_MERCHANT_ID: Optional[str] = None
    PAYME_SECRET_KEY: Optional[str] = None
    CLICK_SERVICE_ID: Optional[str] = None
    CLICK_SECRET_KEY: Optional[str] = None

    class Config:
        env_file = (".env", "../.env")  # backend/ ichidan yoki loyiha ildizidan
        extra = "allow"

settings = Settings()
