from aiogram.types import LabeledPrice
import base64

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.bot_instance import bot
from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, lock_user, pro_active
from app.core.ratelimit import rate_limit
from app.db.models import PaymentOrder, User
from app.services.billing import start_trial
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
        "payme_enabled": bool(settings.PAYME_MERCHANT_ID and settings.PAYME_SECRET_KEY),
        "price_uzs": settings.PRO_PRICE_UZS,
        "trial_available": (not user.trial_used) and not pro_active(user),
    }


@router.post("/trial", dependencies=[Depends(rate_limit("trial", 5))])
async def start_free_trial(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """1 haftalik bepul PRO (bir marta)."""
    user = await lock_user(db, user)
    if not start_trial(user):
        raise HTTPException(status_code=409, detail="Trial already used or PRO active")
    return {"status": "success", "pro_expires_at": user.pro_expires_at.isoformat()}


@router.post("/stars/invoice", dependencies=[Depends(rate_limit("checkout", 10))])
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


@router.post("/payme/checkout", dependencies=[Depends(rate_limit("checkout", 10))])
async def create_payme_checkout(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Buyurtma yaratadi va Payme to'lov sahifasi havolasini qaytaradi. PRO Payme callback (PerformTransaction) da yoqiladi."""
    if not (settings.PAYME_MERCHANT_ID and settings.PAYME_SECRET_KEY):
        raise HTTPException(status_code=503, detail="Payme hali sozlanmagan")
    order = PaymentOrder(user_id=user.id, provider="payme", amount_tiyin=settings.PRO_PRICE_UZS * 100)
    db.add(order)
    await db.flush()  # order.id kerak
    params = f"m={settings.PAYME_MERCHANT_ID};ac.order_id={order.id};a={order.amount_tiyin};l={user.lang}"
    host = "checkout.paycom.uz" if settings.ENVIRONMENT == "production" else "checkout.test.paycom.uz"
    return {"checkout_url": f"https://{host}/{base64.b64encode(params.encode()).decode()}", "order_id": order.id}
