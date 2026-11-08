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
from app.db.models import GymDuel, MealLog, PaymentOrder, ProgressPhoto, User
from app.main import app

DB_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not DB_URL, reason="TEST_DATABASE_URL berilmagan")
BASE_TG = 7_100_000


def run(test):
    """Har test o'z event-loop'ida: asyncpg ulanishlari loop'ga bog'liq."""

    async def wrapper():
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
        u = User(tg_id=tg, full_name="T", lang="uz", is_onboarded=kw.pop("is_onboarded", True), **kw)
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
        teen = (await c.post("/users/onboarding", json={**body, "age": 16})).json()["targets"]["kcal"]
        adult = (await c.post("/users/onboarding", json={**body, "age": 25})).json()["targets"]["kcal"]
        assert teen > adult  # o'smirga keskin defitsit berilmaydi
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
