"""API + haqiqiy Postgres integratsiya testlari. Ishga tushirish: TEST_DATABASE_URL=postgresql+asyncpg://... pytest
Baza sxemasi `alembic upgrade head` bilan tayyor bo'lishi kerak. URL berilmasa testlar o'tkazib yuboriladi."""
import asyncio
import os

import httpx
import pytest
from fastapi import Depends
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import get_db
from app.core.deps import get_current_user
from app.db.models import GymDuel, MealLog, PaymentOrder, ProgressPhoto, User, WorkoutSession
from app.main import app

DB_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not DB_URL, reason="TEST_DATABASE_URL berilmagan")
BASE_TG = 7_100_000


def run(test):
    """Har test o'z event-loop'ida: asyncpg ulanishlari loop'ga bog'liq."""

    async def wrapper():
        import app.core.redis as rd

        rd.redis_client = None  # Redis klienti ham loop'ga bog'liq: har test o'zinikini oladi
        for k in await rd.get_redis().keys("rl:meal_text:71000*"):  # soatlik limit qayta-qayta ishga tushirishda to'lmasin
            await rd.get_redis().delete(k)
        engine = create_async_engine(DB_URL)
        maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        current: dict = {}

        async def _db():
            async with maker() as s:
                yield s
                await s.commit()

        async def _user(db: AsyncSession = Depends(get_db)):
            return (await db.execute(select(User).where(User.tg_id == current["tg"]))).scalar_one()

        app.dependency_overrides[get_db] = _db
        app.dependency_overrides[get_current_user] = _user
        client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t/api/v1")
        try:
            await test(client, maker, current)
        finally:
            await client.aclose()
            async with maker() as s:  # yaratilgan sinov foydalanuvchilarini tozalaymiz
                ids = select(User.id).where(User.tg_id.between(BASE_TG, BASE_TG + 99))
                await s.execute(delete(GymDuel).where(GymDuel.challenger_id.in_(ids) | GymDuel.opponent_id.in_(ids)))
                await s.execute(delete(PaymentOrder).where(PaymentOrder.amount_tiyin == 7777))
                await s.execute(delete(User).where(User.tg_id.between(BASE_TG, BASE_TG + 99)))
                await s.commit()
            app.dependency_overrides.clear()
            await engine.dispose()

    asyncio.run(wrapper())


async def _mk_user(maker, tg: int, **kw) -> int:
    async with maker() as s:
        u = User(tg_id=tg, full_name=kw.pop("full_name", "T"), lang="uz", is_onboarded=kw.pop("is_onboarded", True), **kw)
        s.add(u)
        await s.commit()
        return u.id


def test_meal_edit_delete_and_ownership():
    async def t(c, maker, cur):
        a = await _mk_user(maker, BASE_TG + 1)
        await _mk_user(maker, BASE_TG + 2)
        async with maker() as s:
            m = MealLog(user_id=a, dish_name="osh", source_type="manual", kcal=800, protein_g=30, carbs_g=90, fats_g=35)
            s.add(m)
            await s.commit()
            mid = m.id
        cur["tg"] = BASE_TG + 2  # boshqa foydalanuvchi o'zgartira olmaydi
        assert (await c.patch(f"/nutrition/meals/{mid}", json={"kcal": 1})).status_code == 404
        assert (await c.delete(f"/nutrition/meals/{mid}")).status_code == 404
        cur["tg"] = BASE_TG + 1
        r = await c.patch(f"/nutrition/meals/{mid}", json={"scale": 0.5})
        assert r.status_code == 200 and r.json()["meal"]["kcal"] == 400
        assert (await c.patch(f"/nutrition/meals/{mid}", json={"kcal": -1})).status_code == 422
        assert (await c.delete(f"/nutrition/meals/{mid}")).status_code == 200
        async with maker() as s:
            assert (await s.get(MealLog, mid)) is None

    run(t)


def test_account_deletion_removes_data_but_keeps_anonymous_payments():
    async def t(c, maker, cur):
        a = await _mk_user(maker, BASE_TG + 10)
        b = await _mk_user(maker, BASE_TG + 11, coach_id=BASE_TG + 10)
        async with maker() as s:
            s.add_all([
                MealLog(user_id=a, dish_name="x", source_type="manual", kcal=1, protein_g=1, carbs_g=1, fats_g=1),
                ProgressPhoto(user_id=a, kind="progress", image=b"x"),
                GymDuel(challenger_id=a, opponent_id=b),
                PaymentOrder(user_id=a, provider="payme", amount_tiyin=7777, state="paid"),
            ])
            await s.commit()
        cur["tg"] = BASE_TG + 10
        assert (await c.delete("/users/me?confirm=no")).status_code == 422
        assert (await c.delete("/users/me?confirm=DELETE")).status_code == 200
        async with maker() as s:
            assert (await s.execute(select(func.count()).select_from(User).where(User.id == a))).scalar_one() == 0
            assert (await s.execute(select(func.count()).select_from(MealLog).where(MealLog.user_id == a))).scalar_one() == 0
            assert (await s.execute(select(func.count()).select_from(ProgressPhoto).where(ProgressPhoto.user_id == a))).scalar_one() == 0
            assert (await s.execute(select(User.coach_id).where(User.id == b))).scalar_one() is None
            assert (await s.execute(select(PaymentOrder.user_id).where(PaymentOrder.amount_tiyin == 7777))).scalar_one() is None

    run(t)


def test_onboarding_schedule_and_teen_safety():
    async def t(c, maker, cur):
        await _mk_user(maker, BASE_TG + 20, is_onboarded=False)
        cur["tg"] = BASE_TG + 20
        body = {"goal": "fat_loss", "tier": "rookie", "equipment": "full_gym", "injury": "none", "sex": "male", "height_cm": 175, "weight_kg": 70}
        first = (await c.post("/users/onboarding", json={**body, "age": 16})).json()
        second = (await c.post("/users/onboarding", json={**body, "age": 25})).json()
        assert first["targets"]["kcal"] > second["targets"]["kcal"]  # o'smirga keskin defitsit berilmaydi
        # birinchi sozlash 1 hafta bepul PRO'ni yoqadi, qayta sozlash ikkinchi marta bermaydi
        assert first["trial_started"] is True and second["trial_started"] is False
        async with maker() as s:
            u = (await s.execute(select(User).where(User.tg_id == BASE_TG + 20))).scalar_one()
            assert u.trial_used and u.subscription_tier.value == "trial" and u.pro_expires_at is not None
        assert (await c.post("/users/onboarding", json={**body, "age": 25, "goal": "nonsense"})).status_code == 422
        assert (await c.post("/users/schedule", json={"days": [7]})).status_code == 422
        assert (await c.post("/users/schedule", json={"days": [4, 0, 0]})).json()["schedule"] == [0, 4]
        prof = (await c.get("/users/profile")).json()
        assert prof["user"]["is_onboarded"] is True and prof["schedule"] == [0, 4]

    run(t)


def test_shopping_list_toggle_persists_and_validates():
    async def t(c, maker, cur):
        await _mk_user(maker, BASE_TG + 30, target_kcal=2400, target_protein_g=160, target_carbs_g=250, target_fats_g=70)
        cur["tg"] = BASE_TG + 30
        items = (await c.get("/nutrition/shopping-list")).json()["items"]
        first = items[0]["id"]
        assert (await c.post(f"/nutrition/shopping-list/toggle?item_id={first}&bought=true")).status_code == 200
        assert (await c.post("/nutrition/shopping-list/toggle?item_id=hack&bought=true")).status_code == 422
        bought = [i["id"] for i in (await c.get("/nutrition/shopping-list")).json()["items"] if i["bought"]]
        assert bought == [first]

    run(t)


def test_plan_edit_and_professional_workout():
    async def t(c, maker, cur):
        await _mk_user(maker, BASE_TG + 40, is_pro=True, height_cm=180, weight_kg=80, age=25, ai_profile={"goal": "recomp"})
        cur["tg"] = BASE_TG + 40
        assert (await c.patch("/users/plan", json={"equipment": "spaceship"})).status_code == 422
        r = (await c.patch("/users/plan", json={"goal": "fat_loss", "avoid_exercise_ids": ["barbell_squat"]})).json()
        assert set(r["changed"]) == {"goal", "exercises"} and r["plan"]["avoid"][0]["id"] == "barbell_squat"
        w = (await c.get("/workouts/today?mode=hard")).json()
        ids = [e["exercise_id"] for e in w["exercises"]]
        assert w["program"]["day"] == "Kuch kuni" and "barbell_squat" not in ids and ids[1] == "flat_barbell_bench"
        assert w["exercises"][0]["reps_range"] == "4-6"
        prof = (await c.get("/users/profile")).json()
        assert prof["plan"]["goal"] == "fat_loss" and prof["plan"]["days"][0] == "Kuch kuni"

    run(t)


def test_trial_is_7_days_once_and_expired_pro_is_not_shown():
    async def t(c, maker, cur):
        from datetime import datetime, timedelta, timezone

        await _mk_user(maker, BASE_TG + 50)
        cur["tg"] = BASE_TG + 50
        assert (await c.get("/payments/config")).json()["trial_available"] is True
        r = await c.post("/payments/trial")
        exp = datetime.fromisoformat(r.json()["pro_expires_at"])
        assert r.status_code == 200 and timedelta(days=6, hours=23) < exp - datetime.now(timezone.utc) <= timedelta(days=7)
        cfg = (await c.get("/payments/config")).json()
        assert cfg["is_pro"] is True and cfg["trial_available"] is False and cfg["subscription_tier"] == "trial"
        assert (await c.post("/payments/trial")).status_code == 409  # faqat bir marta
        async with maker() as s:  # sinov tugadi
            u = (await s.execute(select(User).where(User.tg_id == BASE_TG + 50))).scalar_one()
            u.pro_expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
            await s.commit()
        assert (await c.get("/users/profile")).json()["user"]["is_pro"] is False
        cfg = (await c.get("/payments/config")).json()
        assert cfg["is_pro"] is False and cfg["trial_available"] is False  # tugagandan keyin qayta trial yo'q

    run(t)


def test_payme_full_flow_grants_and_refund_revokes_pro(monkeypatch):
    import base64
    import time

    from app.core.config import settings

    monkeypatch.setattr(settings, "PAYME_MERCHANT_ID", "test-merchant")
    monkeypatch.setattr(settings, "PAYME_SECRET_KEY", "test-key")
    auth = {"Authorization": "Basic " + base64.b64encode(b"Paycom:test-key").decode()}

    async def t(c, maker, cur):
        uid = await _mk_user(maker, BASE_TG + 60)
        cur["tg"] = BASE_TG + 60
        order = (await c.post("/payments/payme/checkout")).json()
        assert order["checkout_url"].startswith("https://checkout")
        async with maker() as s:  # test tozalashi summa bo'yicha topadi
            o = await s.get(PaymentOrder, order["order_id"])
            o.amount_tiyin = 7777
            await s.commit()

        async def rpc(method, params, headers=auth):
            r = await c.post("/payments/payme", json={"id": 1, "method": method, "params": params}, headers=headers)
            assert r.status_code == 200
            return r.json()

        acc = {"order_id": str(order["order_id"])}
        assert (await rpc("CheckPerformTransaction", {"amount": 7777, "account": acc}, {}))["error"]["code"] == -32504  # parolsiz
        assert (await rpc("CheckPerformTransaction", {"amount": 100, "account": acc}))["error"]["code"] == -31001  # summa xato
        assert (await rpc("CheckPerformTransaction", {"amount": 7777, "account": acc}))["result"]["allow"] is True
        now = int(time.time() * 1000)
        assert (await rpc("CreateTransaction", {"id": "tx-test-1", "time": now, "amount": 7777, "account": acc}))["result"]["state"] == 1
        assert (await rpc("CreateTransaction", {"id": "tx-other", "time": now, "amount": 7777, "account": acc}))["error"]["code"] == -31099  # band
        assert (await rpc("PerformTransaction", {"id": "tx-test-1"}))["result"]["state"] == 2
        assert (await rpc("PerformTransaction", {"id": "tx-test-1"}))["result"]["state"] == 2  # takror — PRO ikki marta berilmaydi
        assert (await c.get("/payments/config")).json()["is_pro"] is True
        async with maker() as s:
            exp1 = (await s.get(User, uid)).pro_expires_at
        assert (await rpc("CancelTransaction", {"id": "tx-test-1", "reason": 5}))["result"]["state"] == -2
        assert (await rpc("CheckTransaction", {"id": "tx-test-1"}))["result"]["state"] == -2
        assert (await c.get("/payments/config")).json()["is_pro"] is False  # pul qaytdi => PRO olindi
        async with maker() as s:
            assert (await s.get(User, uid)).pro_expires_at < exp1

    run(t)


def test_pro_expiry_notices_and_downgrade(monkeypatch):
    async def t(c, maker, cur):
        from datetime import datetime, timedelta, timezone

        from app.db.models import SubscriptionTier
        from app.services import scheduler

        now = datetime.now(timezone.utc)
        await _mk_user(maker, BASE_TG + 70, is_pro=True, subscription_tier=SubscriptionTier.TRIAL, pro_expires_at=now + timedelta(hours=10))
        await _mk_user(maker, BASE_TG + 71, is_pro=True, subscription_tier=SubscriptionTier.TRIAL, pro_expires_at=now + timedelta(days=3))
        await _mk_user(maker, BASE_TG + 72, is_pro=True, subscription_tier=SubscriptionTier.PRO, pro_expires_at=now + timedelta(hours=10))
        sent = []

        texts = {}

        async def fake_send(tg_id, text, kb=None):
            sent.append(tg_id)
            texts[tg_id] = text

        monkeypatch.setattr(scheduler, "_send", fake_send)
        monkeypatch.setattr(scheduler, "async_session_maker", maker)
        await _mk_user(maker, BASE_TG + 73, is_pro=True, subscription_tier=SubscriptionTier.PRO, pro_expires_at=now - timedelta(hours=2))
        await scheduler.send_pro_expiry_notices()
        mine = sorted(x for x in sent if BASE_TG <= x < BASE_TG + 100)
        assert "so'm" in texts[BASE_TG + 70] and "{per_day}" not in texts[BASE_TG + 70]  # kunlik narx hisoblangan
        assert mine == [BASE_TG + 70, BASE_TG + 72, BASE_TG + 73]  # 2 ta "ertaga tugaydi" + 1 ta "tugadi"; 3 kun qolgani — yo'q
        # tugash/tugagan xabarlarida bepul yo'l: 3 do'st taklifi va shaxsiy havola
        assert "+3 kun PRO" in texts[BASE_TG + 70] and "?start=ref_" in texts[BASE_TG + 73]
        async with maker() as s:
            u = (await s.execute(select(User).where(User.tg_id == BASE_TG + 73))).scalar_one()
            assert u.is_pro is False and u.subscription_tier == SubscriptionTier.FREE
        sent.clear()
        await scheduler.send_pro_expiry_notices()  # ertasi kuni "tugadi" qayta yuborilmaydi
        assert BASE_TG + 73 not in sent

    run(t)


def test_stars_payment_grants_pro_once_and_checkout_validates(monkeypatch):
    async def t(c, maker, cur):
        from types import SimpleNamespace as NS

        from app.bot.handlers import payments as pb
        from app.core.config import settings

        uid = await _mk_user(maker, BASE_TG + 80)
        monkeypatch.setattr(pb, "async_session_maker", maker)
        answers = []

        async def answer(*a, **k):
            answers.append((a, k))

        q = lambda payload, amount: NS(invoice_payload=payload, total_amount=amount, from_user=NS(id=BASE_TG + 80), answer=answer)  # noqa: E731
        await pb.handle_pre_checkout(q(f"pro:{BASE_TG + 80}", settings.PRO_STARS_PRICE))
        await pb.handle_pre_checkout(q(f"pro:{BASE_TG + 81}", settings.PRO_STARS_PRICE))  # boshqa odamning invoice'i
        await pb.handle_pre_checkout(q(f"pro:{BASE_TG + 80}", 1))  # summa soxta
        assert [k["ok"] for _, k in answers] == [True, False, False]

        pay = NS(successful_payment=NS(telegram_payment_charge_id=f"stars-test-{uid}", total_amount=7777), from_user=NS(id=BASE_TG + 80), answer=answer)
        await pb.handle_successful_payment(pay)
        async with maker() as s:
            exp1 = (await s.get(User, uid)).pro_expires_at
        await pb.handle_successful_payment(pay)  # Telegram update'ni takror yuborsa
        async with maker() as s:
            u = await s.get(User, uid)
            assert u.is_pro and u.pro_expires_at == exp1

    run(t)


def test_humo_card_flow_unique_amounts_auto_match_and_admin(monkeypatch):
    async def t(c, maker, cur):
        from types import SimpleNamespace as NS

        from app.api.v1 import payments as pay_api
        from app.bot.handlers import payments as pb
        from app.core.config import settings

        monkeypatch.setattr(settings, "HUMO_CARD_NUMBER", "9860000000000000")
        monkeypatch.setattr(settings, "ADMIN_TG_IDS", "555")
        monkeypatch.setattr(settings, "CARD_NOTIFY_SECRET", "s3cret")
        sent = []

        async def fake_send_message(chat_id, text, **kw):
            sent.append((chat_id, text))

        monkeypatch.setattr(pay_api.bot, "send_message", fake_send_message)
        a = await _mk_user(maker, BASE_TG + 90)
        await _mk_user(maker, BASE_TG + 91)

        cur["tg"] = BASE_TG + 90
        o1 = (await c.post("/payments/card/order")).json()
        assert (await c.post("/payments/card/order")).json()["order_id"] == o1["order_id"]  # ochiq buyurtma qayta ishlatiladi
        cur["tg"] = BASE_TG + 91
        o2 = (await c.post("/payments/card/order")).json()
        assert o1["amount_uzs"] != o2["amount_uzs"] and settings.PRO_PRICE_UZS < o1["amount_uzs"] < settings.PRO_PRICE_UZS + 1000
        cfg = (await c.get("/payments/config")).json()
        # har qanday regionda faqat to'lab bo'ladigan narx: so'm (karta) va invoice bilan bir xil Stars
        assert cfg["pricing"]["amount_str"] == f"{settings.PRO_PRICE_UZS:,} so'm".replace(",", " ") and cfg["launch_offer"] is True
        assert cfg["pricing"]["stars_price"] == settings.PRO_STARS_PRICE
        assert (await c.get(f"/payments/card/{o1['order_id']}")).status_code == 404  # boshqa odamning buyurtmasi

        # foydalanuvchi "To'ladim" — admin ✅/❌ tugmasi bilan xabar oladi
        assert (await c.post(f"/payments/card/{o2['order_id']}/paid")).json()["state"] == "claimed"
        assert any(chat == 555 and str(o2["amount_uzs"]) in text.replace(" ", "") for chat, text in sent)

        # bank xabari: kalitsiz rad, chiqim xabari hisoblanmaydi, kirim — PRO avtomatik
        assert (await c.post("/payments/card/notify", content="x")).status_code == 403
        r = await c.post("/payments/card/notify?secret=s3cret", content=f"Списание {o1['amount_uzs']} UZS")
        assert r.json()["matched"] == []
        r = await c.post("/payments/card/notify", headers={"X-Notify-Secret": "s3cret"},
                         json={"from": "CardXabar", "text": f"Пополнение ➕ {o1['amount_uzs'] // 1000} {o1['amount_uzs'] % 1000:03d}.00 UZS HUMO *0000"})
        assert r.json()["matched"] == [o1["order_id"]]
        cur["tg"] = BASE_TG + 90
        assert (await c.get("/payments/config")).json()["is_pro"] is True
        r = await c.post("/payments/card/notify?secret=s3cret", content=f"Пополнение {o1['amount_uzs']} UZS")
        assert r.json()["matched"] == []  # takroriy xabar PRO'ni ikki marta bermaydi

        # admin qo'lda: begona odam bosa olmaydi, admin tasdiqlaydi
        monkeypatch.setattr(pb, "async_session_maker", maker)
        answers = []

        async def answer(*x, **k):
            answers.append(x)

        async def noop(*x, **k):
            return None

        cb = lambda uid, data: NS(from_user=NS(id=uid), data=data, answer=answer, bot=NS(send_message=noop),  # noqa: E731
                                  message=NS(photo=None, text="t", caption=None, edit_text=noop, edit_caption=noop))
        await pb.handle_card_decision(cb(BASE_TG + 91, f"card_ok:{o2['order_id']}"))
        cur["tg"] = BASE_TG + 91
        assert (await c.get("/payments/config")).json()["is_pro"] is False
        await pb.handle_card_decision(cb(555, f"card_ok:{o2['order_id']}"))
        assert (await c.get("/payments/config")).json()["is_pro"] is True
        async with maker() as s:
            for oid in (o1["order_id"], o2["order_id"]):
                (await s.get(PaymentOrder, oid)).amount_tiyin = 7777  # test tozalashi uchun
            await s.commit()
        assert a

    run(t)


def test_free_limits_food_chat_scan_and_pro_unlimited():
    async def t(c, maker, cur):
        from datetime import datetime, timedelta, timezone

        from app.core.redis import get_redis
        from app.services.limits import _key, consume_free, refund_free

        free_id = await _mk_user(maker, BASE_TG + 95)
        await _mk_user(maker, BASE_TG + 96, is_pro=True, pro_expires_at=datetime.now(timezone.utc) + timedelta(days=5))
        async with maker() as s:
            free = (await s.execute(select(User).where(User.tg_id == BASE_TG + 95))).scalar_one()
            pro = (await s.execute(select(User).where(User.tg_id == BASE_TG + 96))).scalar_one()
        r = get_redis()
        for kind in ("food_photo", "chat", "scan"):
            await r.delete(_key(kind, free.id)[0], _key(kind, pro.id)[0])
        try:
            assert [await consume_free(free, "food_photo") for _ in range(4)] == [True, True, True, False]
            await refund_free(free, "food_photo")  # AI xato bergan urinish qaytariladi
            assert await consume_free(free, "food_photo") is True and await consume_free(free, "food_photo") is False
            assert all([await consume_free(pro, "food_photo") for _ in range(10)])
            assert await r.get(_key("food_photo", pro.id)[0]) is None  # PRO hisoblanmaydi

            cur["tg"] = BASE_TG + 95  # limit tugagan: API AI'ni chaqirmasdan 402 qaytaradi
            jpeg = b"\xff\xd8\xff\xe0" + b"0" * 100
            r1 = await c.post("/nutrition/analyze-food", files={"file": ("a.jpg", jpeg, "image/jpeg")})
            assert r1.status_code == 402 and "3" in r1.json()["detail"]
            for _ in range(5):
                assert await consume_free(free, "chat")
            assert (await c.post("/chat/send", json={"text": "salom"})).status_code == 402
            assert await consume_free(free, "scan") is True and await consume_free(free, "scan") is False
            cfg = (await c.get("/payments/config")).json()
            assert cfg["free_limits"] == {"food_photo": 3, "chat": 5, "scan": 1}
            assert free_id
        finally:
            for kind in ("food_photo", "chat", "scan"):
                await r.delete(_key(kind, free.id)[0], _key(kind, pro.id)[0])

    run(t)


def test_plan_preview_is_open_for_free_users_without_weights():
    async def t(c, maker, cur):
        await _mk_user(maker, BASE_TG + 97, height_cm=180, weight_kg=80, age=25, ai_profile={"goal": "recomp"})
        cur["tg"] = BASE_TG + 97
        p = (await c.get("/workouts/preview")).json()
        assert p["day"] == "Kuch kuni" and 1 <= len(p["exercises"]) <= 4 and p["total"] >= len(p["exercises"])
        assert set(p["exercises"][0]) == {"name", "sets", "reps"}  # ishchi vaznlar yo'q

    run(t)



def test_modes_match_the_real_plan():
    async def t(c, maker, cur):
        await _mk_user(maker, BASE_TG + 98, height_cm=180, weight_kg=80, age=25, ai_profile={"goal": "recomp"})
        cur["tg"] = BASE_TG + 98
        modes = (await c.get("/workouts/modes")).json()["modes"]
        plan = (await c.get("/workouts/today?mode=middle")).json()
        assert modes["middle"]["total"] == plan["total_exercises"]
        assert modes["middle"]["sets"] == sum(e["working_sets_count"] for e in plan["exercises"])

    run(t)


def test_each_referred_friend_gives_three_days_pro(monkeypatch):
    from app.services import referral

    sent = []

    async def fake_notify(credit):
        if credit:
            sent.append(credit.text)

    monkeypatch.setattr(referral, "notify", fake_notify)

    async def t(c, maker, cur):
        ref = await _mk_user(maker, BASE_TG + 60)
        body = {"goal": "muscle_gain", "tier": "rookie", "equipment": "full_gym", "injury": "none", "sex": "male", "height_cm": 178, "weight_kg": 72, "age": 22}
        for i in range(3):
            await _mk_user(maker, BASE_TG + 61 + i, is_onboarded=False, referred_by=ref)
            cur["tg"] = BASE_TG + 61 + i
            assert (await c.post("/users/onboarding", json=body)).status_code == 200
        cur["tg"] = BASE_TG + 63
        await c.post("/users/onboarding", json=body)  # qayta sozlash: yangi xabar ham, ikkinchi mukofot ham yo'q
        from datetime import datetime, timedelta, timezone

        async with maker() as s:
            friend = (await s.execute(select(User).where(User.tg_id == BASE_TG + 63))).scalar_one()
            left = friend.pro_expires_at - datetime.now(timezone.utc)
            assert timedelta(days=9, hours=23) < left <= timedelta(days=10)  # ikki tomonlama: 7 kun trial + 3 kun do'stdan, bir marta
            assert friend.subscription_tier.name == "TRIAL"
            r = (await s.execute(select(User).where(User.id == ref))).scalar_one()
            assert r.referral_rewards == 3 and r.is_pro and r.pro_expires_at is not None  # 3 do'st × 3 kun
        assert len(sent) == 3 and all("+3 kun PRO" in m for m in sent)  # har bir do'st — darhol mukofot
        cur["tg"] = BASE_TG + 60
        st = (await c.get("/users/referral")).json()
        assert st["friends"] == 3 and st["rewards"] == 3 and st["reward_days"] == 3 and st["link"].endswith(f"ref_{ref}")
        assert "t.me/share/url" in st["share_url"]

    run(t)


def test_timezone_header_is_saved_only_when_valid(monkeypatch):
    from app.core import deps

    monkeypatch.setattr(deps.settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(deps.settings, "DEV_AUTH_BYPASS", True, raising=False)

    async def t(c, maker, cur):
        uid = await _mk_user(maker, BASE_TG + 80)
        async with maker() as s:
            u = await deps.get_current_user(x_telegram_init_data=None, x_timezone="Asia/Kuala_Lumpur", tg_id=BASE_TG + 80, db=s)
            assert u.timezone == "Asia/Kuala_Lumpur"
            await deps.get_current_user(x_telegram_init_data=None, x_timezone="../../etc/passwd", tg_id=BASE_TG + 80, db=s)
        async with maker() as s:
            assert (await s.get(User, uid)).timezone == "Asia/Kuala_Lumpur"  # yaroqsiz qiymat yozilmadi

    run(t)


def test_nudges_go_out_by_each_users_own_timezone(monkeypatch):
    from zoneinfo import ZoneInfo

    from app.services import scheduler

    async def t(c, maker, cur):
        sent = []

        async def fake_send(tg_id, text, kb=None):
            sent.append(tg_id)

        monkeypatch.setattr(scheduler, "_send", fake_send)
        monkeypatch.setattr(scheduler, "async_session_maker", maker)
        await _mk_user(maker, BASE_TG + 85, timezone="Asia/Kuala_Lumpur")
        await _mk_user(maker, BASE_TG + 86)  # zonasi noma'lum -> server zonasi
        assert {"Asia/Kuala_Lumpur", scheduler.settings.TIMEZONE} <= await scheduler._zones()
        await scheduler._run_slot("08:30", ZoneInfo("Asia/Kuala_Lumpur"))
        mine = {x for x in sent if BASE_TG <= x < BASE_TG + 100}
        assert mine == {BASE_TG + 85}  # Malayziyadagi nonushta eslatmasi faqat Malayziya foydalanuvchisiga
        sent.clear()
        await scheduler._run_slot("08:30", ZoneInfo(scheduler.settings.TIMEZONE))
        assert {x for x in sent if BASE_TG <= x < BASE_TG + 100} == {BASE_TG + 86}

    run(t)


def test_trial_ending_gives_24h_offer_and_cheaper_card_order(monkeypatch):
    from datetime import datetime, timedelta, timezone

    from app.db.models import SubscriptionTier
    from app.services import scheduler

    async def t(c, maker, cur):
        texts = {}

        async def fake_send(tg_id, text, kb=None):
            texts[tg_id] = text

        monkeypatch.setattr(scheduler, "_send", fake_send)
        monkeypatch.setattr(scheduler, "async_session_maker", maker)
        now = datetime.now(timezone.utc)
        await _mk_user(maker, BASE_TG + 90, is_pro=True, trial_used=True, subscription_tier=SubscriptionTier.TRIAL, pro_expires_at=now - timedelta(hours=1))
        await scheduler.send_pro_expiry_notices()
        assert "49 000" in texts[BASE_TG + 90] and "24 soat" in texts[BASE_TG + 90]
        cur["tg"] = BASE_TG + 90
        st = (await c.get("/users/trial-status")).json()
        assert st["active"] and st["kind"] == "offer" and st["price_uzs"] == 49000
        cfg = (await c.get("/payments/config")).json()
        assert cfg["price_uzs"] == 49000 and cfg["offer_until"]
        # schedule + zal vaqti saqlanadi, noto'g'ri vaqt rad etiladi
        assert (await c.post("/users/schedule", json={"days": [0, 2, 4], "time": "18:30"})).json()["train_time"] == "18:30"
        assert (await c.post("/users/schedule", json={"days": [0], "time": "25:00"})).status_code == 422
        assert (await c.get("/users/profile")).json()["train_time"] == "18:30"

    run(t)


def test_gym_time_reminder_sends_todays_plan(monkeypatch):
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo

    from app.services import scheduler

    async def t(c, maker, cur):
        texts = {}

        async def fake_send(tg_id, text, kb=None):
            texts[tg_id] = text

        monkeypatch.setattr(scheduler, "_send", fake_send)
        monkeypatch.setattr(scheduler, "async_session_maker", maker)
        tz = "Asia/Kuala_Lumpur"
        local_now = datetime.now(ZoneInfo(tz)).replace(second=0, microsecond=0)
        at = (local_now + timedelta(hours=1)).strftime("%H:%M")
        await _mk_user(maker, BASE_TG + 95, timezone=tz, archetype_id="guts_berserk",
                       ai_profile={"train_time": at, "schedule": [(local_now + timedelta(hours=1)).weekday()]})
        await _mk_user(maker, BASE_TG + 96, timezone=tz, ai_profile={"train_time": "03:00"})  # boshqa vaqt — yuborilmaydi
        r = __import__("app.core.redis", fromlist=["get_redis"]).get_redis()
        await r.delete(f"train:{(await _uid(maker, BASE_TG + 95))}:{(local_now + timedelta(hours=1)).date()}")
        await scheduler.send_train_reminders(tz, local_now)
        mine = {k for k in texts if BASE_TG <= k < BASE_TG + 100}
        assert mine == {BASE_TG + 95}
        assert "zal kuni" in texts[BASE_TG + 95] and "•" in texts[BASE_TG + 95]
        texts.clear()
        await scheduler.send_train_reminders(tz, local_now)  # ikkinchi marta — Redis kaliti: takror yo'q
        assert BASE_TG + 95 not in texts

    run(t)


async def _uid(maker, tg):
    async with maker() as s:
        return (await s.execute(select(User.id).where(User.tg_id == tg))).scalar_one()


def test_feedback_flag_catches_next_plain_message_once():
    from types import SimpleNamespace

    from app.bot.handlers.feedback import awaiting_feedback, mark_waiting

    async def t(c, maker, cur):
        tg = BASE_TG + 97
        msg = lambda text: SimpleNamespace(text=text, reply_to_message=None, from_user=SimpleNamespace(id=tg))
        assert not await awaiting_feedback(msg("salom"))  # belgi yo'q — AI murabbiyga
        await mark_waiting(tg)
        assert not await awaiting_feedback(msg("/start"))  # buyruq fikr emas, belgi saqlanadi
        assert await awaiting_feedback(msg("ilova yaxshi, rahmat"))  # reply bo'lmasa ham fikr
        assert not await awaiting_feedback(msg("bugun nima mashq?"))  # belgi bir martalik

    run(t)


def test_bot_logs_meal_written_as_text():
    from app.bot.handlers.onboarding import meal_from_text

    async def t(c, maker, cur):
        uid = await _mk_user(maker, BASE_TG + 98, target_kcal=2500)
        async with maker() as s:
            u = await s.get(User, uid)
            reply, kb = await meal_from_text(s, u, "Osh yedm")
            assert "kkal" in reply and "Bugun jami" in reply and kb.inline_keyboard[0][0].callback_data.startswith("mealundo:")
            assert await meal_from_text(s, u, "xozir zalga bormoqchiman") is None  # ovqat emas — AI murabbiyga
            assert await meal_from_text(s, u, "osh qanday pishiraman?") is None  # savol — AI murabbiyga
            assert await meal_from_text(s, u, "100g guruchda qancha oqsil bor") is None  # savol, "?" siz ham
            listed, _ = await meal_from_text(s, u, "300ml sut, 2 dona tuxum")  # "yedim" yozilmagan ro'yxat ham yoziladi
            assert "kkal" in listed
            day, kb = await meal_from_text(s, u, "ertalab 2 ta tuxum, tushlikda osh yedim")  # butun kun qayta yozildi
            assert "ikki marta" in day and kb.inline_keyboard[0][0].callback_data.startswith("mealrep:")
        async with maker() as s:
            meals = (await s.execute(select(MealLog).where(MealLog.user_id == uid))).scalars().all()
            assert len(meals) == 3 and all(m.kcal > 0 for m in meals)

    run(t)


def test_quick_home_workout_open_for_free_users():
    async def t(c, maker, cur):
        await _mk_user(maker, BASE_TG + 99, ai_profile={"progress_focus": ["hamstrings"]})
        cur["tg"] = BASE_TG + 99
        plan = (await c.get("/workouts/quick")).json()
        ids = [e["exercise_id"] for e in plan["exercises"]]
        assert plan["quick"] and len(ids) == 4 and all(e["equipment"] == "bodyweight" for e in plan["exercises"])
        assert ids[0] in ("glute_bridge", "single_leg_rdl_bw")  # skandagi orqada qolgan mushak birinchi
        body = {"mode": "easy", "exercises": [{"exercise_id": i, "working_sets": [{"weight": 0, "reps": 12, "done": True}]} for i in ids]}
        for _ in range(2):  # bepul foydalanuvchi: 2-tez mashq ham paywall'siz
            assert (await c.post("/workouts/complete", json=body)).status_code == 200
        full = {"mode": "middle", "exercises": [{"exercise_id": "flat_barbell_bench", "working_sets": [{"weight": 40, "reps": 8, "done": True}]}]}
        assert (await c.post("/workouts/complete", json=full)).status_code == 402  # to'liq reja — PRO

    run(t)


def test_admin_stats_sql_runs():
    from sqlalchemy import text

    from app.bot.handlers.payments import STATS_SQL

    async def t(c, maker, cur):
        async with maker() as s:
            row = (await s.execute(text(STATS_SQL))).one()
            assert len(row) == 14 and row[0] >= row[1] >= 0

    run(t)


def test_one_tap_workout_done_from_bot(monkeypatch):
    from types import SimpleNamespace

    from app.bot.handlers import payments as pay

    async def t(c, maker, cur):
        uid = await _mk_user(maker, BASE_TG + 91, is_pro=True, pro_expires_at=__import__("datetime").datetime(2030, 1, 1, tzinfo=__import__("datetime").timezone.utc))
        monkeypatch.setattr(pay, "async_session_maker", maker)
        said, alerts = [], []

        async def answer(text=None, show_alert=False):
            if text:
                alerts.append(text)

        async def msg_answer(text, **kw):
            said.append(text)

        cb = SimpleNamespace(from_user=SimpleNamespace(id=BASE_TG + 91), answer=answer, message=SimpleNamespace(answer=msg_answer))
        await pay.handle_workout_done(cb)
        assert said and "Mashq yozildi" in said[0]
        await pay.handle_workout_done(cb)  # ikkinchi bosish — takror yozilmaydi
        assert alerts and "allaqachon" in alerts[-1]
        async with maker() as s:
            n = (await s.execute(select(func.count()).select_from(WorkoutSession).where(WorkoutSession.user_id == uid))).scalar_one()
            assert n == 1

    run(t)


def test_streak_risk_warning_and_broken_streak_hidden(monkeypatch):
    from datetime import datetime, timedelta, timezone

    from app.services import scheduler

    async def t(c, maker, cur):
        sent = []

        async def fake_send(tg_id, text, kb=None):
            sent.append(tg_id)

        monkeypatch.setattr(scheduler, "_send", fake_send)
        monkeypatch.setattr(scheduler, "async_session_maker", maker)
        now = datetime.now(timezone.utc)
        tz = "Asia/Kuala_Lumpur"
        await _mk_user(maker, BASE_TG + 93, timezone=tz, current_streak_days=5, streak_last_date=now - timedelta(days=1))  # xavf ostida
        await _mk_user(maker, BASE_TG + 94, timezone=tz, current_streak_days=5, streak_last_date=now)  # bugun yoqilgan
        await _mk_user(maker, BASE_TG + 95, timezone=tz, current_streak_days=9, streak_last_date=now - timedelta(days=4))  # allaqachon uzilgan
        await scheduler.send_streak_risk(tz)
        assert {x for x in sent if BASE_TG <= x < BASE_TG + 100} == {BASE_TG + 93}
        cur["tg"] = BASE_TG + 95
        p = (await c.get("/users/profile")).json()["user"]
        assert p["streak_days"] == 0 and p["streak_today"] is False  # eski uzilgan olov "9" bo'lib aldamasin
        cur["tg"] = BASE_TG + 94
        p = (await c.get("/users/profile")).json()["user"]
        assert p["streak_days"] == 5 and p["streak_today"] is True

    run(t)


def test_activation_reminder_once_and_pings_referrer(monkeypatch):
    from datetime import datetime, timedelta, timezone

    from app.core.redis import get_redis
    from app.services import scheduler

    async def t(c, maker, cur):
        sent = []

        async def fake_send(tg_id, text, kb=None):
            sent.append(tg_id)

        monkeypatch.setattr(scheduler, "_send", fake_send)
        monkeypatch.setattr(scheduler, "async_session_maker", maker)
        now = datetime.now(timezone.utc)
        off = 12 - now.hour  # foydalanuvchi uchun mahalliy vaqt ~12:00 bo'lsin (kunduzgi oyna)
        tz = f"Etc/GMT{'-' if off >= 0 else '+'}{abs(off)}"
        ref = await _mk_user(maker, BASE_TG + 96)
        new = await _mk_user(maker, BASE_TG + 97, is_onboarded=False, timezone=tz, referred_by=ref, created_at=now - timedelta(hours=3))
        old = await _mk_user(maker, BASE_TG + 98, is_onboarded=False, timezone=tz, created_at=now - timedelta(days=3))  # eski — tegilmaydi
        await get_redis().delete(f"activate:{new}", f"activate:{old}")
        await scheduler.send_activation_reminders()
        assert sorted(x for x in sent if BASE_TG <= x < BASE_TG + 100) == [BASE_TG + 96, BASE_TG + 97]
        sent.clear()
        await scheduler.send_activation_reminders()  # bir marta
        assert not [x for x in sent if BASE_TG <= x < BASE_TG + 100]

    run(t)


def test_group_join_gives_five_days_pro_once_and_leaderboard_only_members(monkeypatch):
    from datetime import datetime, timedelta, timezone

    from app.bot.handlers import community
    from app.db.models import User
    from sqlalchemy import select

    async def t(c, maker, cur):
        monkeypatch.setattr(community, "async_session_maker", maker)
        await _mk_user(maker, BASE_TG + 99)
        assert await community.mark_member(BASE_TG + 99, True) == (BASE_TG + 99, "uz")
        async with maker() as s:
            u = (await s.execute(select(User).where(User.tg_id == BASE_TG + 99))).scalar_one()
            first = u.pro_expires_at
        assert first > datetime.now(timezone.utc) + timedelta(days=4)
        await community.mark_member(BASE_TG + 99, False)
        assert await community.mark_member(BASE_TG + 99, True) is None  # chiqib-qayta kirsa yana berilmaydi
        async with maker() as s:
            u = (await s.execute(select(User).where(User.tg_id == BASE_TG + 99))).scalar_one()
            assert u.pro_expires_at == first and u.ai_profile["in_group"] is True
        assert await community.mark_member(BASE_TG + 1999, True) is None  # botda yo'q odam

    run(t)
    txt = community.leaderboard_text([("Ali", 5, True), ("<b>", 2, False), ("Vali", 0, False)])
    assert "🥇 Ali — 🔥 5 kun ✅" in txt and "&lt;b&gt;" in txt and "Vali" not in txt
    assert community.leaderboard_text([]) is None


def test_group_challenge_done_gives_one_day_pro_once_per_day(monkeypatch):
    from datetime import date, datetime, timezone
    from types import SimpleNamespace as NS

    from app.bot.handlers import community
    from app.core.redis import get_redis
    from app.db.models import User
    from sqlalchemy import select

    assert community.is_done_report(NS(text="Bajardim ✅", caption=None))
    assert not community.is_done_report(NS(text="salom", caption=None))

    async def t(c, maker, cur):
        monkeypatch.setattr(community, "async_session_maker", maker)
        await _mk_user(maker, BASE_TG + 91)
        day = date(2030, 1, 1)
        await get_redis().delete(f"chwin:{day}:{BASE_TG + 91}")
        assert await community.reward_challenge(BASE_TG + 91, day) == "won"
        assert await community.reward_challenge(BASE_TG + 91, day) == "again"
        assert await community.reward_challenge(BASE_TG + 1991, day) == "stranger"
        async with maker() as s:
            u = (await s.execute(select(User).where(User.tg_id == BASE_TG + 91))).scalar_one()
            left = (u.pro_expires_at - datetime.now(timezone.utc)).total_seconds() / 3600
        assert 23 < left < 25  # faqat bitta kun
        await get_redis().delete(f"chwin:{day}:{BASE_TG + 91}")

    run(t)



def test_meal_buttons_undo_and_replace_today(monkeypatch):
    from types import SimpleNamespace as NS

    from app.bot.handlers import onboarding

    async def t(c, maker, cur):
        monkeypatch.setattr(onboarding, "async_session_maker", maker)
        uid = await _mk_user(maker, BASE_TG + 92, target_kcal=2500)
        other = await _mk_user(maker, BASE_TG + 89)
        async with maker() as s:
            ids = [(await onboarding.meal_from_text(s, await s.get(User, uid), txt))[1].inline_keyboard[0][0].callback_data.split(":")[1]
                   for txt in ("osh yedim", "2 ta tuxum yedim", "ertalab tuxum, tushlikda osh yedim")]
            s.add(MealLog(user_id=other, dish_name="x", source_type="manual", kcal=100, protein_g=1, carbs_g=1, fats_g=1))
            await s.commit()
        sent = []

        async def noop(*a, **k):
            sent.append(a)

        cb = lambda uid_, data: NS(from_user=NS(id=uid_), data=data, answer=noop, message=NS(edit_reply_markup=noop, answer=noop))  # noqa: E731
        await onboarding.handle_meal_button(cb(BASE_TG + 89, f"mealundo:{ids[0]}"))  # begona — o'chirmaydi
        await onboarding.handle_meal_button(cb(BASE_TG + 92, f"mealrep:{ids[2]}"))  # kunlik ro'yxat qolsin, oldingi 2 tasi o'chsin
        async with maker() as s:
            left = (await s.execute(select(MealLog.id).where(MealLog.user_id == uid))).scalars().all()
            assert left == [int(ids[2])]
            assert (await s.execute(select(MealLog).where(MealLog.user_id == other))).scalar_one()  # boshqa foydalanuvchiniki tegilmadi
        await onboarding.handle_meal_button(cb(BASE_TG + 92, f"mealundo:{ids[2]}"))
        async with maker() as s:
            assert not (await s.execute(select(MealLog.id).where(MealLog.user_id == uid))).scalars().all()

    run(t)


def test_split_day_pick_and_next_day_after_completion(monkeypatch):
    async def t(c, maker, cur):
        from datetime import datetime, timedelta, timezone

        await _mk_user(maker, BASE_TG + 88, is_pro=True, pro_expires_at=datetime.now(timezone.utc) + timedelta(days=5), ai_profile={"split": "bro"})
        cur["tg"] = BASE_TG + 88
        plan = (await c.get("/workouts/today")).json()
        assert plan["program"]["days"][:2] == ["Ko'krak + triceps", "Orqa + biceps"] and plan["program"]["day_index"] == 0
        legs = (await c.get("/workouts/today?day=2")).json()  # o'zi tanladi: oyoq
        assert legs["program"]["day"] == "Oyoq"
        body = {"mode": "middle", "day": "Oyoq", "exercises": [{"exercise_id": legs["exercises"][0]["exercise_id"], "working_sets": [{"weight": 50, "reps": 8, "done": True}]}]}
        assert (await c.post("/workouts/complete", json=body)).status_code == 200
        assert (await c.get("/workouts/today")).json()["program"]["day"] == "Yelka + qorin"  # oyoqdan keyingi kun

    run(t)
