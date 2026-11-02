from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from aiogram.types import Update

from app.core.config import settings
from app.core.database import init_db
from app.core.redis import get_redis, close_redis
from app.bot.bot_instance import bot, dp
from app.bot.handlers import start, voice_photo
from app.api.v1 import workout, nutrition, payments, arena, user

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Baza va Bot routerlarini ishga tushirish
    await init_db()
    dp.include_router(start.router)
    dp.include_router(voice_photo.router)
    yield
    # Shutdown
    await close_redis()
    await bot.session.close()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    lifespan=lifespan
)

# CORS sozlamalari (Mini App uchun)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# REST API v1 yo'nalishlari
app.include_router(workout.router, prefix="/api/v1/workouts", tags=["Workouts"])
app.include_router(nutrition.router, prefix="/api/v1/nutrition", tags=["Nutrition"])
app.include_router(payments.router, prefix="/api/v1/payments", tags=["Payments"])
app.include_router(arena.router, prefix="/api/v1/arena", tags=["Arena & RPG"])
app.include_router(user.router, prefix="/api/v1/users", tags=["Users"])

@app.get("/health")
async def health_check():
    return {"status": "ok", "app": settings.PROJECT_NAME}

# Telegram Webhook endpoint
@app.post("/webhook/telegram")
async def telegram_webhook(request: Request):
    data = await request.json()
    update = Update.model_validate(data, context={"bot": bot})
    await dp.feed_update(bot, update)
    return {"ok": True}
