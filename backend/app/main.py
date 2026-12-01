import asyncio
import hmac
import logging
from contextlib import asynccontextmanager

from aiogram import F
from aiogram.types import BotCommand, MenuButtonWebApp, Update, WebAppInfo
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import workout, nutrition, payments, payme, arena, user, coach, chat, body
from app.bot.bot_instance import bot, dp
from app.bot.handlers import coach as coach_bot, community, feedback, onboarding, share, start, voice_photo, payments as payments_bot
from app.core.config import settings
from app.core.redis import close_redis
from app.db.seed import seed_reference_data
from app.services.scheduler import run_scheduler


async def setup_bot_ui() -> None:
    """Buyruqlar ro'yxati va Mini App menyu tugmasi (tarmoq xatosi ilovani to'xtatmasin)."""
    try:
        await bot.set_my_commands([
            BotCommand(command="app", description="Mini App"),
            BotCommand(command="trial", description="7-day free PRO"),
            BotCommand(command="invite", description="Invite a friend = +3 days PRO"),
            BotCommand(command="jamoa", description="Community group: weekly challenge"),
            BotCommand(command="pro", description="PRO (Stars)"),
            BotCommand(command="scan", description="Body Scan"),
            BotCommand(command="goal", description="Set goal from inspiration"),
            BotCommand(command="coach", description="Coach cabinet"),
            BotCommand(command="help", description="Help"),
            BotCommand(command="privacy", description="Privacy policy"),
            BotCommand(command="start", description="Start / setup"),
        ])
        if settings.WEBAPP_URL.startswith("https://"):
            await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="Open", web_app=WebAppInfo(url=settings.WEBAPP_URL)))
    except Exception:
        logging.getLogger(__name__).exception("bot UI setup failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: jadvallar, qahramon/mashqlar bazasi, bot routerlari, proaktiv eslatmalar
    if settings.ENVIRONMENT != "development":
        if len(settings.WEBHOOK_SECRET) < 16 or settings.WEBHOOK_SECRET == "change-me-in-production":
            raise RuntimeError("Production'da WEBHOOK_SECRET (>=16 belgi) ni o'zgartiring (.env)")
        if settings.TELEGRAM_BOT_TOKEN.startswith("1234567890:"):
            raise RuntimeError("Production'da haqiqiy TELEGRAM_BOT_TOKEN kerak (.env)")
    # Sxemani har doim Alembic yaratadi (dev: start_dev.sh, prod: Dockerfile) — create_all bilan migratsiya tarixi buzilmasin
    await seed_reference_data()
    # Guruhlarda bot javob bermaydi (AI murabbiy, skan); faqat jamoa guruhi — challenge ✅ larini community router ushlaydi
    dp.message.filter((F.chat.type == "private") | F.chat.func(lambda c: c.id == settings.COMMUNITY_CHAT_ID != 0))
    dp.include_router(community.router)
    dp.include_router(feedback.router)  # asoschi so'roviga javoblar — AI murabbiydan oldin ushlanadi
    dp.include_router(start.router)
    dp.include_router(share.router)  # inline: @bot <taom> → kaloriya kartasi
    dp.include_router(voice_photo.router)
    dp.include_router(payments_bot.router)
    dp.include_router(coach_bot.router)
    dp.include_router(onboarding.router)  # matnli catch-all oxirida bo'lishi shart
    await setup_bot_ui()

    background = [asyncio.create_task(run_scheduler())]
    if settings.ENVIRONMENT == "development":
        if settings.BOT_POLLING:  # lokal rejimda tunnel kerak emas: long polling
            await bot.delete_webhook()
            background.append(asyncio.create_task(dp.start_polling(bot, handle_signals=False)))
    else:
        try:
            await bot.set_webhook(
                f"{settings.WEBAPP_URL}/webhook/telegram",
                secret_token=settings.WEBHOOK_SECRET,
                allowed_updates=dp.resolve_used_update_types(),
            )
        except Exception:  # Telegram vaqtincha javob bermasa API baribir ishlasin
            logging.getLogger(__name__).exception("set_webhook failed")
    yield
    # Shutdown
    for task in background:
        task.cancel()
    await asyncio.gather(*background, return_exceptions=True)
    await close_redis()
    await bot.session.close()


_dev = settings.ENVIRONMENT == "development"
app = FastAPI(
    title=settings.PROJECT_NAME, version="1.0.0", lifespan=lifespan,
    docs_url="/docs" if _dev else None, redoc_url=None, openapi_url="/openapi.json" if _dev else None,
)

# Auth header orqali (X-Telegram-Init-Data), cookie yo'q => credentials kerak emas
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# REST API v1 yo'nalishlari
app.include_router(workout.router, prefix="/api/v1/workouts", tags=["Workouts"])
app.include_router(nutrition.router, prefix="/api/v1/nutrition", tags=["Nutrition"])
app.include_router(payments.router, prefix="/api/v1/payments", tags=["Payments"])
app.include_router(payme.router, prefix="/api/v1/payments", tags=["Payme"])
app.include_router(coach.router, prefix="/api/v1/coach", tags=["Coach"])
app.include_router(chat.router, prefix="/api/v1/chat", tags=["Coach chat"])
app.include_router(arena.router, prefix="/api/v1/arena", tags=["Arena & RPG"])
app.include_router(user.router, prefix="/api/v1/users", tags=["Users"])
app.include_router(body.router, prefix="/api/v1/users", tags=["Body & progress"])


@app.get("/health")
async def health_check():
    return {"status": "ok", "app": settings.PROJECT_NAME}


# Telegram Webhook endpoint (secret_token bilan himoyalangan)
@app.post("/webhook/telegram")
async def telegram_webhook(request: Request):
    if not hmac.compare_digest(
        request.headers.get("X-Telegram-Bot-Api-Secret-Token", ""), settings.WEBHOOK_SECRET
    ):
        raise HTTPException(status_code=403, detail="Bad secret")
    update = Update.model_validate(await request.json(), context={"bot": bot})
    await dp.feed_update(bot, update)
    return {"ok": True}
