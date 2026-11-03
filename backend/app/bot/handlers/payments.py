from aiogram import F, Router
from aiogram.types import LabeledPrice, Message, PreCheckoutQuery
from aiogram.filters import Command
import logging

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.database import async_session_maker
from app.db.models import PaymentOrder, User
from app.services.billing import grant_pro, start_trial
from app.services.messages import msg

log = logging.getLogger(__name__)
router = Router()


@router.message(Command("pro"))
async def handle_pro(message: Message):
    """Telegram Stars orqali PRO obuna invoice'ini yuboradi"""
    await message.answer_invoice(
        title="Peak PRO",
        description=f"{settings.PRO_DAYS} kunlik PRO obuna",
        payload=f"pro:{message.from_user.id}",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label="PRO", amount=settings.PRO_STARS_PRICE)],
    )


@router.message(Command("trial"))
async def handle_trial(message: Message):
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == message.from_user.id).with_for_update())).scalar_one_or_none()
        if not user:
            await message.answer("/start")
            return
        ok = start_trial(user)
        lang = user.lang
        await session.commit()
    await message.answer(msg("trial_ok" if ok else "trial_used", lang))


@router.pre_checkout_query()
async def handle_pre_checkout(query: PreCheckoutQuery):
    # Faqat o'zi uchun (payload tg_id bilan mos) va to'g'ri summa
    ok = query.invoice_payload == f"pro:{query.from_user.id}" and query.total_amount == settings.PRO_STARS_PRICE
    await query.answer(ok=ok, error_message=None if ok else "Invalid invoice")


@router.message(F.successful_payment)
async def handle_successful_payment(message: Message):
    """To'lov tasdiqlangach PRO yoqiladi. telegram_payment_charge_id bo'yicha takroriy update PRO'ni ikki marta bermaydi."""
    payment = message.successful_payment
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == message.from_user.id).with_for_update())).scalar_one_or_none()
        if not user:
            log.error("Stars payment from unknown user: charge_id=%s tg_id=%s", payment.telegram_payment_charge_id, message.from_user.id)
            return
        try:
            async with session.begin_nested():
                session.add(PaymentOrder(user_id=user.id, provider="stars", amount_tiyin=payment.total_amount, state="paid",
                                         payme_id=payment.telegram_payment_charge_id, payme_state=2))
                await session.flush()
        except IntegrityError:
            return  # bu to'lov allaqachon qayta ishlangan
        grant_pro(user)
        lang = user.lang
        await session.commit()
    await message.answer(msg("pro_ok", lang))
