from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.db.models import User, SubscriptionTier
from app.services.region_engine import REGION_CONFIGS

router = APIRouter()

@router.get("/config")
async def get_payment_config(
    tg_id: int = Query(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Foydalanuvchi mintaqasiga qarab narxlarni chiqaradi:
    - O'zbekiston: 69,000 so'm (Payme, Click, Stars)
    - MDH: 690 ₽ (YooKassa, Stars)
    - Global: $12.99 (Telegram Stars, Stripe)
    """
    stmt = select(User).where(User.tg_id == tg_id)
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    reg_conf = REGION_CONFIGS[user.region]
    pricing = reg_conf["pricing"]

    return {
        "region": user.region.value,
        "is_pro": user.is_pro,
        "subscription_tier": user.subscription_tier.value,
        "pricing": pricing.model_dump()
    }


@router.post("/stars/success")
async def telegram_stars_success(
    tg_id: int = Query(...),
    db: AsyncSession = Depends(get_db)
):
    """Telegram Stars orqali to'lov muvaffaqiyatli o'tganda obunani faollashtirish"""
    stmt = select(User).where(User.tg_id == tg_id)
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_pro = True
    user.subscription_tier = SubscriptionTier.PRO
    await db.commit()

    return {"status": "success", "message": "PRO subscription activated via Telegram Stars ⭐️"}
