from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "Peak AI Fitness Coach"
    ENVIRONMENT: str = "development"

    # Telegram Bot
    TELEGRAM_BOT_TOKEN: str = "1234567890:ABCdefGHIjklMNOpqrSTUvwxYZ_SampleTok"
    WEBAPP_URL: str = "https://tma.peakcoach.ai"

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
        env_file = ".env"
        extra = "allow"

settings = Settings()
