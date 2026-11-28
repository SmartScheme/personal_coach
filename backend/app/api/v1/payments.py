from typing import Literal, Optional
from aiogram.types import LabeledPrice
import base64

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from aiogram.types import BufferedInputFile, InlineKeyboardButton, InlineKeyboardMarkup
import hmac
import logging
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.bot_instance import bot
from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, lock_user, pro_active
from app.core.ratelimit import rate_limit
from app.db.models import PaymentOrder, User
from app.services.billing import offer_until, price_uzs, start_trial
from app.services.card_pay import ORDER_TTL, admin_ids, card_enabled, create_order, match_notification, order_days
from app.services.limits import KINDS, limit_of
from app.services.messages import msg
from app.services.region_engine import REGION_CONFIGS

router = APIRouter()


def _pricing(user: User) -> dict:
    """Faqat haqiqatda to'lab bo'ladigan narxlar: so'm (karta/Payme) va Stars. Region Telegram tilidan aniqlanadi —
    ingliz/rus tilidagi o'zbek userga $ yoki ₽ ko'rsatilmasin (ular uchun to'lov usuli yo'q)."""
    p = REGION_CONFIGS[user.region]["pricing"].model_dump()
    p["amount_str"] = f"{price_uzs(user):,} so'm".replace(",", " ")
    p["currency"] = "UZS"
    p["stars_price"] = settings.PRO_STARS_PRICE  # invoice aynan shu summani oladi
    return p


@router.get("/config")
async def get_payment_config(user: User = Depends(get_current_user)):
    """
    Foydalanuvchi mintaqasiga qarab narxlarni chiqaradi:
    - O'zbekiston: PRO_PRICE_UZS so'm (karta, Payme, Stars)
    - MDH: 690 ₽ (YooKassa, Stars)
    - Global: $12.99 (Telegram Stars, Stripe)
    """
    return {
        "region": user.region.value,
        "is_pro": pro_active(user),
        "pro_expires_at": user.pro_expires_at.isoformat() if user.pro_expires_at else None,
        "subscription_tier": user.subscription_tier.value,
        "pricing": _pricing(user),
        "launch_offer": settings.PRO_LAUNCH_OFFER,
        "payme_enabled": bool(settings.PAYME_MERCHANT_ID and settings.PAYME_SECRET_KEY),
        "price_uzs": price_uzs(user),
        "regular_price_uzs": settings.PRO_PRICE_UZS,
        "week_price_uzs": settings.PRO_WEEK_PRICE_UZS,
        "offer_until": (lambda u: u.isoformat() if u else None)(offer_until(user)),
        "trial_available": (not user.trial_used) and not pro_active(user),
        "card_enabled": card_enabled(),
        "free_limits": {k: limit_of(k) for k in KINDS},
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
        title="Iron Form AI PRO",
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
    order = PaymentOrder(user_id=user.id, provider="payme", amount_tiyin=price_uzs(user) * 100)
    db.add(order)
    await db.flush()  # order.id kerak
    params = f"m={settings.PAYME_MERCHANT_ID};ac.order_id={order.id};a={order.amount_tiyin};l={user.lang}"
    host = "checkout.paycom.uz" if settings.ENVIRONMENT == "production" else "checkout.test.paycom.uz"
    return {"checkout_url": f"https://{host}/{base64.b64encode(params.encode()).decode()}", "order_id": order.id}


# --- Humo kartaga o'tkazma ---
log = logging.getLogger(__name__)


def _card_view(o: PaymentOrder) -> dict:
    return {
        "order_id": o.id, "amount_uzs": o.amount_tiyin // 100, "state": o.state, "days": order_days(o),
        "card_number": settings.HUMO_CARD_NUMBER, "card_holder": settings.HUMO_CARD_HOLDER,
        "expires_at": (o.created_at + ORDER_TTL).isoformat(),
    }


async def _notify(chat_id: int, text: str, **kw) -> None:
    try:
        await bot.send_message(chat_id, text, **kw)
    except Exception:
        log.exception("card payment notify failed: %s", chat_id)


def _admin_kb(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Pul tushdi", callback_data=f"card_ok:{order_id}"),
        InlineKeyboardButton(text="❌ Tushmadi", callback_data=f"card_no:{order_id}"),
    ]])


async def _my_card_order(db: AsyncSession, user: User, order_id: int) -> PaymentOrder:
    o = await db.get(PaymentOrder, order_id, with_for_update=True)
    if not o or o.provider != "card" or o.user_id != user.id:
        raise HTTPException(status_code=404, detail="Buyurtma topilmadi")
    return o


@router.post("/card/order", dependencies=[Depends(rate_limit("checkout", 10))])
async def card_order(plan: Literal["week", "month"] = Query("month"), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Kartaga o'tkazma uchun o'ziga xos summa (masalan 69 037 so'm): bank xabaridagi summa buyurtmani aniq topadi."""
    if not card_enabled():
        raise HTTPException(status_code=503, detail="Karta orqali to'lov hali sozlanmagan")
    order = await create_order(db, user, plan)
    await db.commit()
    return _card_view(order)


@router.get("/card/{order_id}")
async def card_status(order_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    o = await _my_card_order(db, user, order_id)
    return {**_card_view(o), "is_pro": pro_active(user)}


@router.post("/card/{order_id}/paid", dependencies=[Depends(rate_limit("card_paid", 5))])
async def card_paid(order_id: int, file: Optional[UploadFile] = File(None), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Foydalanuvchi "To'ladim" dedi: bank xabari kelmaguncha admin qo'lda tasdiqlay oladi. Chek faqat adminga ko'rsatiladi, saqlanmaydi."""
    o = await _my_card_order(db, user, order_id)
    if o.state == "paid":
        return _card_view(o)
    if o.state != "pending":
        raise HTTPException(status_code=409, detail="Buyurtma yopilgan. Yangisini oching.")
    o.state = "claimed"
    await db.commit()
    receipt = None
    if file is not None:
        from app.api.v1.nutrition import read_image_upload

        receipt = (await read_image_upload(file)).getvalue()
    caption = (f"💳 Karta to'lovi #{o.id}\n{user.full_name} (tg {user.tg_id})\nSumma: {o.amount_tiyin // 100:,} so'm".replace(",", " ")
               + "\nBank ilovasida shu summa tushganini tekshiring.")
    for admin in admin_ids():
        try:
            if receipt:
                await bot.send_photo(admin, BufferedInputFile(receipt, "chek.jpg"), caption=caption, reply_markup=_admin_kb(o.id))
            else:
                await bot.send_message(admin, caption, reply_markup=_admin_kb(o.id))
        except Exception:
            log.exception("admin notify failed")
    return _card_view(o)


@router.post("/card/notify")
async def card_notify(request: Request, db: AsyncSession = Depends(get_db)):
    """Bank "kartaga tushdi" xabarini qabul qiladi (SMS Forwarder / iPhone Shortcuts). Kalit: X-Notify-Secret yoki ?secret=."""
    secret = settings.CARD_NOTIFY_SECRET
    supplied = request.headers.get("X-Notify-Secret") or request.query_params.get("secret") or ""
    if not secret or not hmac.compare_digest(supplied, secret):
        raise HTTPException(status_code=403, detail="forbidden")
    raw = (await request.body())[:4000].decode("utf-8", "ignore")
    try:
        import json

        data = json.loads(raw)
        text = " ".join(str(v) for v in data.values()) if isinstance(data, dict) else str(data)
    except ValueError:
        text = raw
    orders = await match_notification(db, text)
    await db.commit()
    for o in orders:
        u = await db.get(User, o.user_id) if o.user_id else None
        if u:
            await _notify(u.tg_id, msg("pro_ok", u.lang))
        for admin in admin_ids():
            await _notify(admin, f"✅ Avto-tasdiq: #{o.id}, {o.amount_tiyin // 100} so'm — PRO yoqildi")
    return {"matched": [o.id for o in orders]}
