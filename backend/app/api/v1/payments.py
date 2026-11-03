from aiogram.types import LabeledPrice
from fastapi import APIRouter, Depends

from app.bot.bot_instance import bot
from app.core.config import settings
from app.core.deps import get_current_user, pro_active
from app.db.models import User
from app.services.region_engine import REGION_CONFIGS

router = APIRouter()


@router.get("/config")
async def get_payment_config(user: User = Depends(get_current_user)):
    """
    Foydalanuvchi mintaqasiga qarab narxlarni chiqaradi:
    - O'zbekiston: 69,000 so'm (Payme, Click, Stars)
    - MDH: 690 ₽ (YooKassa, Stars)
    - Global: $12.99 (Telegram Stars, Stripe)
    """
    return {
        "region": user.region.value,
        "is_pro": pro_active(user),
        "pro_expires_at": user.pro_expires_at.isoformat() if user.pro_expires_at else None,
        "subscription_tier": user.subscription_tier.value,
        "pricing": REGION_CONFIGS[user.region]["pricing"].model_dump(),
    }


@router.post("/stars/invoice")
async def create_stars_invoice(user: User = Depends(get_current_user)):
    """TMA uchun Telegram Stars invoice havolasi (tg.openInvoice). PRO bot'dagi successful_payment orqali yoqiladi."""
    link = await bot.create_invoice_link(
        title="Peak PRO",
        description=f"{settings.PRO_DAYS} kunlik PRO: cheksiz reja, ovqat KBJU, progressiv yuklama",
        payload=f"pro:{user.tg_id}",
        provider_token="",  # Stars (XTR) uchun bo'sh
        currency="XTR",
        prices=[LabeledPrice(label="PRO", amount=settings.PRO_STARS_PRICE)],
    )
    return {"invoice_link": link}
