"""Payme Merchant API (JSON-RPC 2.0): https://developer.help.paycom.uz/protokol-merchant-api"""
import base64
import hmac
import time
from typing import Optional

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.db.models import PaymentOrder, User
from app.services.billing import grant_pro, revoke_pro

router = APIRouter()

EXPIRE_MS = 12 * 3600 * 1000  # yaratilgan tranzaksiya 12 soat ichida bajarilishi shart


class PaymeError(Exception):
    def __init__(self, code: int, uz: str, ru: str = "", en: str = "", data: Optional[str] = None):
        self.code, self.data = code, data
        self.message = {"uz": uz, "ru": ru or uz, "en": en or uz}


E_AUTH = lambda: PaymeError(-32504, "Ruxsat yo'q", "Недостаточно привилегий", "Insufficient privileges")
E_AMOUNT = lambda: PaymeError(-31001, "Noto'g'ri summa", "Неверная сумма", "Wrong amount")
E_NO_ORDER = lambda: PaymeError(-31050, "Buyurtma topilmadi", "Заказ не найден", "Order not found", "order_id")
E_ORDER_STATE = lambda: PaymeError(-31051, "Buyurtma holati noto'g'ri", "Неверное состояние заказа", "Invalid order state", "order_id")
E_NO_TX = lambda: PaymeError(-31003, "Tranzaksiya topilmadi", "Транзакция не найдена", "Transaction not found")
E_CANT = lambda: PaymeError(-31008, "Amalni bajarib bo'lmaydi", "Невозможно выполнить операцию", "Unable to perform operation")
E_BUSY = lambda: PaymeError(-31099, "Buyurtma band", "Заказ занят", "Order is busy", "order_id")


def _now_ms() -> int:
    return int(time.time() * 1000)


def _authorize(request: Request) -> None:
    key = settings.PAYME_SECRET_KEY
    header = request.headers.get("Authorization", "")
    if not key or not header.startswith("Basic "):
        raise E_AUTH()
    try:
        supplied = base64.b64decode(header[6:]).decode()
    except Exception:
        raise E_AUTH()
    if not hmac.compare_digest(supplied, f"Paycom:{key}"):
        raise E_AUTH()


async def _order_by_account(db: AsyncSession, params: dict) -> PaymentOrder:
    oid = (params.get("account") or {}).get("order_id")
    if not str(oid).isdigit():
        raise E_NO_ORDER()
    order = (await db.execute(select(PaymentOrder).where(PaymentOrder.id == int(oid)).with_for_update())).scalar_one_or_none()
    if not order or order.provider != "payme":
        raise E_NO_ORDER()
    if params.get("amount") != order.amount_tiyin:
        raise E_AMOUNT()
    return order


async def _tx(db: AsyncSession, payme_id: str) -> PaymentOrder:
    order = (await db.execute(select(PaymentOrder).where(PaymentOrder.payme_id == payme_id).with_for_update())).scalar_one_or_none()
    if not order:
        raise E_NO_TX()
    return order


def _created(o: PaymentOrder) -> dict:
    return {"create_time": o.payme_create_time, "transaction": str(o.id), "state": o.payme_state}


async def _expire(db: AsyncSession, o: PaymentOrder) -> None:
    o.payme_state, o.payme_reason, o.payme_cancel_time, o.state = -1, 4, _now_ms(), "cancelled"
    await db.commit()  # xatodan oldin holat saqlansin
    raise E_CANT()


async def check_perform(db: AsyncSession, p: dict) -> dict:
    order = await _order_by_account(db, p)
    if order.state != "pending" or order.payme_id:
        raise E_ORDER_STATE()
    return {"allow": True}


async def create(db: AsyncSession, p: dict) -> dict:
    existing = (await db.execute(select(PaymentOrder).where(PaymentOrder.payme_id == p.get("id")).with_for_update())).scalar_one_or_none()
    if existing:
        if existing.payme_state != 1:
            raise E_CANT()
        if _now_ms() - existing.payme_create_time > EXPIRE_MS:
            await _expire(db, existing)
        return _created(existing)
    order = await _order_by_account(db, p)
    if order.state != "pending":
        raise E_ORDER_STATE()
    if order.payme_id:
        raise E_BUSY()
    order.payme_id, order.payme_state, order.payme_create_time = p["id"], 1, int(p.get("time") or _now_ms())
    return _created(order)


async def perform(db: AsyncSession, p: dict) -> dict:
    o = await _tx(db, p.get("id"))
    if o.payme_state == 1:
        if _now_ms() - o.payme_create_time > EXPIRE_MS:
            await _expire(db, o)
        user = (await db.execute(select(User).where(User.id == o.user_id).with_for_update())).scalar_one_or_none()
        if user is None:  # hisob o'chirilgan: pul yechilmasin
            await _expire(db, o)
        grant_pro(user)
        o.payme_state, o.payme_perform_time, o.state = 2, _now_ms(), "paid"
    elif o.payme_state != 2:
        raise E_CANT()
    return {"transaction": str(o.id), "perform_time": o.payme_perform_time, "state": o.payme_state}


async def cancel(db: AsyncSession, p: dict) -> dict:
    o = await _tx(db, p.get("id"))
    if o.payme_state in (1, 2):
        if o.payme_state == 2:  # pul qaytariladi => PRO kunlari qaytarib olinadi
            user = (await db.execute(select(User).where(User.id == o.user_id).with_for_update())).scalar_one_or_none()
            if user:
                revoke_pro(user)
        o.payme_state = -1 if o.payme_state == 1 else -2
        o.payme_reason, o.payme_cancel_time, o.state = p.get("reason"), _now_ms(), "cancelled"
    return {"transaction": str(o.id), "cancel_time": o.payme_cancel_time, "state": o.payme_state}


async def check_tx(db: AsyncSession, p: dict) -> dict:
    o = await _tx(db, p.get("id"))
    return {
        "create_time": o.payme_create_time,
        "perform_time": o.payme_perform_time or 0,
        "cancel_time": o.payme_cancel_time or 0,
        "transaction": str(o.id),
        "state": o.payme_state,
        "reason": o.payme_reason,
    }


async def statement(db: AsyncSession, p: dict) -> dict:
    rows = (
        await db.execute(
            select(PaymentOrder).where(
                PaymentOrder.payme_id.is_not(None),
                PaymentOrder.payme_create_time >= int(p.get("from", 0)),
                PaymentOrder.payme_create_time <= int(p.get("to", _now_ms())),
            ).order_by(PaymentOrder.payme_create_time)
        )
    ).scalars().all()
    return {
        "transactions": [
            {
                "id": o.payme_id, "time": o.payme_create_time, "amount": o.amount_tiyin, "account": {"order_id": str(o.id)},
                "create_time": o.payme_create_time, "perform_time": o.payme_perform_time or 0, "cancel_time": o.payme_cancel_time or 0,
                "transaction": str(o.id), "state": o.payme_state, "reason": o.payme_reason,
            }
            for o in rows
        ]
    }


HANDLERS = {
    "CheckPerformTransaction": check_perform,
    "CreateTransaction": create,
    "PerformTransaction": perform,
    "CancelTransaction": cancel,
    "CheckTransaction": check_tx,
    "GetStatement": statement,
}


@router.post("/payme")
async def payme_endpoint(request: Request, db: AsyncSession = Depends(get_db)):
    """Payme serverlari shu manzilga so'rov yuboradi. Javob doim HTTP 200 (xato JSON ichida)."""
    rid = None
    try:
        try:
            body = await request.json()
            rid = body.get("id")
        except Exception:
            raise PaymeError(-32700, "Parse error")
        _authorize(request)
        handler = HANDLERS.get(body.get("method"))
        if not handler:
            raise PaymeError(-32601, "Method not found")
        return {"result": await handler(db, body.get("params") or {}), "id": rid}
    except PaymeError as e:
        await db.rollback()
        err = {"code": e.code, "message": e.message}
        if e.data:
            err["data"] = e.data
        return {"error": err, "id": rid}
