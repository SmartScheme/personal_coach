"""Reyting, battle, sovg'alar va natija kartalari — haqiqiy Postgres + Redis bilan (test_api_integration harness'i)."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.db.models import GymDuel, MealLog, User, WorkoutSession
from tests.test_api_integration import BASE_TG, _mk_user, pytestmark, run  # noqa: F401  (pytestmark — URL bo'lmasa skip)

T = BASE_TG + 40  # 41..48 shu fayl uchun


async def _meal(maker, uid, at, n=1):
    async with maker() as s:
        for _ in range(n):
            s.add(MealLog(user_id=uid, dish_name="x", source_type="manual", kcal=100, protein_g=1, carbs_g=1, fats_g=1, logged_at=at))
        await s.commit()


async def _workout(maker, uid, at):
    async with maker() as s:
        s.add(WorkoutSession(user_id=uid, mode_used="MIDDLE", total_exercises=3, is_completed=True, exercises_log=[], created_at=at))
        await s.commit()


def test_points_caps_and_leaderboard_with_friends():
    from app.services import social

    async def t(c, maker, cur):
        now = datetime.now(timezone.utc)
        start = social.week_start()
        at = max(start + timedelta(minutes=5), now - timedelta(minutes=1))
        a = await _mk_user(maker, T + 1, full_name="Ali Valiyev")
        b = await _mk_user(maker, T + 2, full_name="Bobur", referred_by=a)
        await _meal(maker, a, at, n=6)  # 6 ta ovqat — faqat 4 tasi ball beradi
        for _ in range(3):  # 3-mashq ball bermaydi
            await _workout(maker, a, at)
        await _meal(maker, b, at)
        async with maker() as s:
            pts = await social.points(s, start, start + timedelta(days=7), [a, b])
        assert pts[a] == social.DAY_POINTS + 4 * social.MEAL_POINTS + 2 * social.WORKOUT_POINTS
        assert pts[b] == social.DAY_POINTS + social.MEAL_POINTS
        cur["tg"] = T + 2
        lb = (await c.get("/arena/leaderboard")).json()
        names = [r["name"] for r in lb["friends"]]
        assert names[0] == "Ali V." and "Bobur" in names  # taklif qilgan do'st ro'yxatda, familiya to'liq ko'rsatilmaydi
        assert lb["me"]["points"] == pts[b] and lb["me"]["rank"] is not None

    run(t)


def test_random_battle_pairs_two_waiting_users_and_finish_gives_prizes(monkeypatch):
    from app.api.v1 import arena
    from app.core.redis import get_redis
    from app.services import social

    async def t(c, maker, cur):
        sent = []

        async def fake_send(chat_id, text, **kw):
            sent.append(chat_id)

        monkeypatch.setattr(arena.bot, "send_message", fake_send)
        r = get_redis()
        await r.delete(arena.QUEUE, arena.QUEUED)
        a = await _mk_user(maker, T + 3, full_name="A")
        b = await _mk_user(maker, T + 4, full_name="B")
        cur["tg"] = T + 3
        assert (await c.post("/arena/battle/random")).json()["status"] == "waiting"
        assert (await c.post("/arena/battle/random")).json()["status"] == "waiting"  # ikki marta bosish navbatni ikkilantirmaydi
        assert await r.llen(arena.QUEUE) == 1
        cur["tg"] = T + 4
        assert (await c.post("/arena/battle/random")).json()["status"] == "invited"  # navbatdagi A ga taklif ketdi
        assert sent == [T + 3]
        cur["tg"] = T + 3
        st = (await c.get("/arena/status")).json()
        assert st["battle"] is None and st["invites"]["incoming"][0]["name"] == "B"  # qabul qilinmaguncha boshlanmaydi
        cur["tg"] = T + 4
        assert (await c.post(f"/arena/battle/{st['invites']['incoming'][0]['id']}/respond?accept=true")).status_code == 409  # faqat taklif qilingan javob beradi
        cur["tg"] = T + 3
        assert (await c.post(f"/arena/battle/{st['invites']['incoming'][0]['id']}/respond?accept=true")).json()["status"] == "accepted"
        assert sorted(sent) == [T + 3, T + 3, T + 4]  # taklif + ikkala tomonga «boshlandi»
        cur["tg"] = T + 4
        assert (await c.post("/arena/battle/random")).status_code == 409  # faol battle bor
        st = (await c.get("/arena/status")).json()
        assert st["battle"]["opponent_name"] == "A" and st["battle"]["hours_left"] >= 167

        # 7 kun o'tdi: B faolroq — yutadi (+3), A ham faol bo'lgan — +1
        async with maker() as s:
            d = (await s.execute(select(GymDuel).where(GymDuel.challenger_id == b))).scalar_one()
            d.started_at = datetime.now(timezone.utc) - timedelta(days=7, hours=1)
            await s.commit()
        when = datetime.now(timezone.utc) - timedelta(days=6)
        await _meal(maker, a, when)
        await _workout(maker, b, when)
        async with maker() as s:
            notes = []
            for duel in await social.due_battles(s):
                if duel.challenger_id == b:
                    notes += await social.finish_battle(s, duel)
            await s.commit()
            ua, ub = await s.get(User, a), await s.get(User, b)
        assert {tg: (kind, days) for tg, _, kind, _, _, _, days in notes} == {T + 3: ("lose", 1), T + 4: ("win", 3)}
        assert (ub.pro_expires_at - datetime.now(timezone.utc)).days >= 2 and ua.pro_expires_at
        async with maker() as s:
            assert all(x.challenger_id != b for x in await social.due_battles(s))  # ikkinchi marta yopilmaydi

    run(t)


def test_friend_battle_link_starts_seven_day_battle(monkeypatch):
    from types import SimpleNamespace as NS

    from app.bot.handlers import start

    async def t(c, maker, cur):
        monkeypatch.setattr(start, "async_session_maker", maker)
        a = await _mk_user(maker, T + 5, full_name="Challenger")
        await _mk_user(maker, T + 6, full_name="Friend")
        out = []

        async def answer(text, **kw):
            out.append(text)

        async def send(chat_id, text, **kw):
            out.append(text)

        kb = []

        async def answer(text, reply_markup=None, **kw):
            out.append(text)
            kb.append(reply_markup)

        m = NS(from_user=NS(id=T + 6, language_code="uz", username="fr", full_name="Friend", first_name="Friend"), answer=answer, bot=NS(send_message=send))
        await start.handle_start(m, NS(args=f"duel_{T + 5}"))
        async with maker() as s:
            d = (await s.execute(select(GymDuel).where(GymDuel.challenger_id == a))).scalar_one()
        assert d.status == "pending" and "chaqiryapti" in out[0]  # havola bosildi — avval qabul qilish so'raladi
        data = kb[0].inline_keyboard[0][0].callback_data
        assert data == f"bt:acc:{d.id}"

        async def cb_answer(*a, **k):
            pass

        async def edit(**k):
            pass

        cb = NS(from_user=NS(id=T + 6), data=data, answer=cb_answer, bot=NS(send_message=send), message=NS(edit_reply_markup=edit, answer=answer))
        await start.handle_battle_answer(cb)
        async with maker() as s:
            d = await s.get(GymDuel, d.id)
        assert d.status == "active" and d.duration_days == 7 and sum("Battle boshlandi" in x for x in out) == 2  # ikkala tomonga

        # ID orqali taklif va rad etish
        c_id = await _mk_user(maker, T + 12, full_name="Third")
        cur["tg"] = T + 12
        assert (await c.post(f"/arena/battle/invite?code={a}")).status_code == 409  # Challenger band (faol battle)
        assert (await c.post("/arena/battle/invite?code=999999999")).status_code == 404
        assert (await c.post(f"/arena/battle/invite?code={c_id}")).status_code == 409  # o'zini

    run(t)


def test_invite_by_id_then_decline(monkeypatch):
    from app.api.v1 import arena

    async def t(c, maker, cur):
        sent = []

        async def fake_send(chat_id, text, **kw):
            sent.append((chat_id, text))

        monkeypatch.setattr(arena.bot, "send_message", fake_send)
        a = await _mk_user(maker, T + 13, full_name="Inviter")
        await _mk_user(maker, T + 14, full_name="Invitee", username="invitee_x")
        cur["tg"] = T + 13
        r = (await c.post("/arena/battle/invite?code=@Invitee_X")).json()
        assert r["status"] == "invited" and sent[0][0] == T + 14
        cur["tg"] = T + 14
        inv = (await c.get("/arena/status")).json()["invites"]["incoming"][0]
        assert (await c.post(f"/arena/battle/{inv['id']}/respond?accept=false")).json()["status"] == "declined"
        assert sent[-1][0] == T + 13 and "rad etdi" in sent[-1][1]
        assert (await c.post(f"/arena/battle/{inv['id']}/respond?accept=true")).status_code == 409  # endi amal qilmaydi
        assert a

    run(t)


def test_streak_gift_once_and_new_record():
    from app.services.retention_engine import streak_message, update_daily_streak

    u = User(tg_id=1, lang="uz", current_streak_days=2, longest_streak_days=2, streak_freezes_left=1, ai_profile={},
             streak_last_date=datetime.now(timezone.utc) - timedelta(days=1), timezone="Asia/Tashkent")
    info = update_daily_streak(u)
    assert info["streak"] == 3 and info["gift"] == 1 and u.pro_expires_at and "+1 kun PRO" in streak_message(info)
    u.current_streak_days, u.streak_last_date = 2, datetime.now(timezone.utc) - timedelta(days=1)
    assert "gift" not in update_daily_streak(u)  # 3 kunlik sovg'a umrida bir marta

    async def t(c, maker, cur):
        await _mk_user(maker, T + 7, is_pro=True, pro_expires_at=datetime.now(timezone.utc) + timedelta(days=5))
        cur["tg"] = T + 7

        def body(w):
            return {"mode": "middle", "exercises": [{"exercise_id": "flat_barbell_bench", "working_sets": [{"weight": w, "reps": 8, "done": True}]}]}

        assert (await c.post("/workouts/complete", json=body(50))).json()["records"] == []  # birinchi marta — rekord emas
        rec = (await c.post("/workouts/complete", json=body(55))).json()["records"]
        assert rec and rec[0]["weight"] == 55 and rec[0]["old"] == 50

    run(t)


def test_share_cards_render_and_send(monkeypatch):
    from app.api.v1 import arena
    from app.db.models import BodyScan

    async def t(c, maker, cur):
        photos = []

        async def fake_photo(chat_id, photo, caption=None, **kw):
            photos.append((chat_id, len(photo.data), caption))

        monkeypatch.setattr(arena.bot, "send_photo", fake_photo)
        uid = await _mk_user(maker, T + 8, full_name="Card")
        cur["tg"] = T + 8
        assert (await c.post("/arena/share?kind=week")).json()["status"] == "sent"
        assert (await c.post("/arena/share?kind=scan")).status_code == 404  # skan yo'q
        async with maker() as s:
            s.add(BodyScan(user_id=uid, estimated_bf_min=15, estimated_bf_max=18, somatotype="meso", hero_match_pct=72, ai_feedback_uz="ok"))
            await s.commit()
        assert (await c.post("/arena/share?kind=scan")).json()["status"] == "sent"
        assert len(photos) == 2 and all(size > 30_000 and f"ref_{uid}" in cap for _, size, cap in photos)  # rasm + do'st havolasi

    run(t)


def test_scheduler_week_prizes_once_and_battle_messages(monkeypatch):
    from app.core.redis import get_redis
    from app.services import scheduler, social

    async def t(c, maker, cur):
        sent = []

        async def fake_send(tg_id, text, kb=None):
            sent.append((tg_id, text))

        monkeypatch.setattr(scheduler, "_send", fake_send)
        monkeypatch.setattr(scheduler, "async_session_maker", maker)
        monkeypatch.setattr(scheduler.settings, "COMMUNITY_CHAT_ID", 0)
        last_week = social.week_start() - timedelta(days=7)
        uid = await _mk_user(maker, T + 9, full_name="Winner")
        await _meal(maker, uid, last_week + timedelta(days=2), n=4)
        await get_redis().delete(f"week_prize:{last_week.date()}")
        await scheduler.give_week_prizes()
        await scheduler.give_week_prizes()  # ikkinchi chaqiruv hech narsa bermaydi
        mine = [x for x in sent if x[0] == T + 9]
        # boshqa test ma'lumotlari bo'lsa ham bizniki faqat bir marta xabar oladi
        assert len(mine) <= 1
        async with maker() as s:
            u = await s.get(User, uid)
        assert (u.pro_expires_at is not None) == bool(mine)

        # battle yakuni: scheduler orqali ikkala tomonga xabar
        a = await _mk_user(maker, T + 10, full_name="P1")
        b = await _mk_user(maker, T + 11, full_name="P2")
        async with maker() as s:
            s.add(GymDuel(challenger_id=a, opponent_id=b, duration_days=7, started_at=datetime.now(timezone.utc) - timedelta(days=8)))
            await s.commit()
        await _meal(maker, a, datetime.now(timezone.utc) - timedelta(days=7, hours=12))
        sent.clear()
        await scheduler.finish_battles()
        texts = dict((tg, txt) for tg, txt in sent if tg in (T + 10, T + 11))
        assert "yutdingiz" in texts[T + 10] and "ball yig'ilmadi" in texts[T + 11]

    run(t)


def test_undo_only_meal_reverts_streak(monkeypatch):
    from types import SimpleNamespace as NS

    from app.bot.handlers import onboarding

    async def t(c, maker, cur):
        monkeypatch.setattr(onboarding, "async_session_maker", maker)
        uid = await _mk_user(maker, T + 15, current_streak_days=4, longest_streak_days=4, ai_profile={"streak_gifts": [3]},
                             streak_last_date=datetime.now(timezone.utc) - timedelta(days=1), timezone="Asia/Tashkent")
        async with maker() as s:
            _, kb = await onboarding.meal_from_text(s, await s.get(User, uid), "osh yedim")
            assert (await s.get(User, uid)).current_streak_days == 5
        data = kb.inline_keyboard[0][0].callback_data

        async def noop(*a, **k):
            pass

        await onboarding.handle_meal_button(NS(from_user=NS(id=T + 15), data=data, answer=noop, message=NS(edit_reply_markup=noop, answer=noop)))
        async with maker() as s:
            u = await s.get(User, uid)
        assert u.current_streak_days == 4 and u.streak_last_date.date() < datetime.now(timezone.utc).date() + timedelta(days=1)

    run(t)


def test_pro_command_offers_card_then_stars(monkeypatch):
    from types import SimpleNamespace as NS

    from app.bot.handlers import payments

    async def t(c, maker, cur):
        monkeypatch.setattr(payments, "async_session_maker", maker)
        monkeypatch.setattr(payments.settings, "HUMO_CARD_NUMBER", "8600000000000000")
        monkeypatch.setattr(payments.settings, "WEBAPP_URL", "https://app.example")
        await _mk_user(maker, T + 16)
        out = []

        async def answer(text, reply_markup=None, **kw):
            out.append(("msg", text, reply_markup))

        async def invoice(**kw):
            out.append(("invoice", kw["title"], None))

        await payments.handle_pro(NS(from_user=NS(id=T + 16), answer=answer, answer_invoice=invoice))
        assert out[0][0] == "msg" and "67 000 so'm" in out[0][1] and "9 900" in out[0][1] and out[0][2].inline_keyboard[0][0].web_app.url.endswith("/profile?pro=1")
        assert out[1] == ("invoice", "Iron Form AI PRO", None)

    run(t)


def test_ai_program_validation_and_flow(monkeypatch):
    from app.services import ai_program
    from app.services.ai_program import AIDay, AIProgram, AISlot

    def slots(*ids):
        return [AISlot(exercise_id=i, sets=9, reps="lots", rest_seconds=5) for i in ids]

    raw = AIProgram(title="Temir V", why="Yelka va orqa orqada", days=[
        AIDay(name="Push", coach_note="Kuch!", slots=slots("flat_barbell_bench", "flat_barbell_bench", "hack", "db_flyes", "cable_crossover", "skull_crusher")),
        AIDay(name="Pull", coach_note="Tortamiz", slots=slots("pull_up_bodyweight", "barbell_row", "db_bicep_curl", "face_pull_cable")),
        AIDay(name="Bad", coach_note="x", slots=slots("nope1", "nope2")),
    ])
    ok_ids = {"flat_barbell_bench", "db_flyes", "cable_crossover", "skull_crusher", "pull_up_bodyweight", "barbell_row", "db_bicep_curl", "face_pull_cable"}
    v = ai_program.validate(raw, ok_ids, 3)
    assert [d["name"] for d in v["days"]] == ["Push", "Pull"]  # yaroqsiz kun tashlandi
    s = v["days"][0]["slots"]
    assert [x["id"] for x in s] == ["flat_barbell_bench", "db_flyes", "cable_crossover", "skull_crusher"]  # dublikat va begona id yo'q
    assert s[0] == {"id": "flat_barbell_bench", "sets": 6, "reps": "8-12", "rest": 30}  # chegaralandi
    assert ai_program.validate(raw, ok_ids, 6) is None  # 6 kun so'ralgan, 2 tasi chiqdi — yaroqsiz

    async def fake_generate(user, pool, lagging, target="athletic"):
        assert pool and all(e.equipment in {"dumbbell", "bodyweight"} for e in pool)  # jihozga mos katalog
        return v

    monkeypatch.setattr(ai_program, "generate", fake_generate)

    async def t(c, maker, cur):
        await _mk_user(maker, T + 17, is_pro=True, pro_expires_at=datetime.now(timezone.utc) + timedelta(days=5),
                       ai_profile={"equipment": "dumbbells_only", "schedule": [0, 2, 4]})
        cur["tg"] = T + 17
        r = (await c.post("/workouts/ai-program")).json()
        assert r["title"] == "Temir V" and r["days"] == ["Push", "Pull"]
        plan = (await c.get("/workouts/today")).json()
        assert plan["program"]["ai"] and plan["program"]["day"] == "Push" and plan["program"]["note"] == "Kuch!"
        assert (await c.patch("/users/plan", json={"split": "ppl"})).json()["plan"]["ai"] is False  # sozlama o'zgardi — AI dastur bekor
        await _mk_user(maker, T + 18)
        cur["tg"] = T + 18
        assert (await c.post("/workouts/ai-program")).status_code == 402  # PRO emas

    run(t)


def test_meal_photo_time_from_gallery_is_kept_within_48h():
    async def t(c, maker, cur):
        uid = await _mk_user(maker, T + 19)
        cur["tg"] = T + 19
        now = datetime.now(timezone.utc)
        ms = lambda d: int(d.timestamp() * 1000)  # noqa: E731
        r = (await c.post(f"/nutrition/analyze-food?notes=osh&eaten_at={ms(now - timedelta(hours=20))}")).json()
        assert abs((datetime.fromisoformat(r["logged_at"]) - (now - timedelta(hours=20))).total_seconds()) < 2
        for bad in (ms(now - timedelta(days=5)), ms(now + timedelta(hours=3)), 99999999999999999):
            r = (await c.post(f"/nutrition/analyze-food?notes=osh&eaten_at={bad}")).json()
            assert abs((datetime.fromisoformat(r["logged_at"]) - now).total_seconds()) < 60  # eski/kelajak/soxta — hozirgi vaqt
        async with maker() as s:
            logs = (await s.execute(select(MealLog.logged_at).where(MealLog.user_id == uid).order_by(MealLog.logged_at))).scalars().all()
        assert len(logs) == 4 and logs[0] < now - timedelta(hours=19)

    run(t)



def test_weekly_card_plan_gives_seven_days(monkeypatch):
    from app.api.v1 import payments
    from app.db.models import PaymentOrder
    from app.services import card_pay

    monkeypatch.setattr(payments, "card_enabled", lambda: True)

    async def t(c, maker, cur):
        uid = await _mk_user(maker, T + 20)
        cur["tg"] = T + 20
        w = (await c.post("/payments/card/order?plan=week")).json()
        assert 9900 < w["amount_uzs"] < 20000 and w["days"] == 7
        assert (await c.post("/payments/card/order?plan=week")).json()["order_id"] == w["order_id"]  # o'sha buyurtma qaytadi
        m = (await c.post("/payments/card/order?plan=month")).json()
        assert m["days"] == 30 and m["amount_uzs"] >= 67000 and m["order_id"] != w["order_id"]
        async with maker() as s:
            assert (await s.get(PaymentOrder, w["order_id"])).state == "cancelled"  # boshqa rejaga o'tdi
            o = await s.get(PaymentOrder, m["order_id"])
            o.state = "claimed"  # "To'ladim" bosildi — endi almashtirilmaydi
            await s.commit()
        assert (await c.post("/payments/card/order?plan=week")).json()["order_id"] == m["order_id"]
        async with maker() as s:  # haftalik buyurtma tasdiqlansa — 7 kun
            wk = PaymentOrder(user_id=uid, provider="card", amount_tiyin=9917 * 100, created_at=datetime.now(timezone.utc))
            s.add(wk)
            await s.flush()
            u = await card_pay.confirm(s, wk)
            left = (u.pro_expires_at - datetime.now(timezone.utc)).total_seconds() / 86400
            await s.execute(__import__("sqlalchemy").delete(PaymentOrder).where(PaymentOrder.user_id == uid))
            await s.commit()
        assert 6.9 < left < 7.1

    run(t)


def test_message_diet_for_idle_users(monkeypatch):
    from zoneinfo import ZoneInfo

    from app.core.redis import get_redis
    from app.services import scheduler

    async def t(c, maker, cur):
        sent = []

        async def fake_send(tg_id, text, kb=None):
            sent.append(tg_id)

        monkeypatch.setattr(scheduler, "_send", fake_send)
        monkeypatch.setattr(scheduler, "async_session_maker", maker)
        now = datetime.now(timezone.utc)
        tz = "Asia/Kuala_Lumpur"
        active = await _mk_user(maker, T + 21, timezone=tz, streak_last_date=now - timedelta(hours=5))
        idle = await _mk_user(maker, T + 22, timezone=tz, created_at=now - timedelta(days=10))
        gone = await _mk_user(maker, T + 23, timezone=tz, created_at=now - timedelta(days=40))
        opened = await _mk_user(maker, T + 24, timezone=tz, created_at=now - timedelta(days=30))
        r = get_redis()
        for uid in (active, idle, gone, opened):
            await r.delete(f"diet:{uid}", f"seen:{uid}")
        await r.set(f"seen:{opened}", str(int(now.timestamp())))  # ilovani bugun ochgan — faol

        def mine():
            return sorted(x for x in sent if T + 21 <= x <= T + 24)

        await scheduler._run_slot("08:30", ZoneInfo(tz))
        assert mine() == [T + 21, T + 24]  # ertalabgisi faqat faollarga
        sent.clear()
        await scheduler._run_slot("20:30", ZoneInfo(tz))
        assert mine() == [T + 21, T + 22, T + 24]  # 10 kun faol emas — dieta bilan bitta; 40 kun — umuman yo'q
        sent.clear()
        await scheduler._run_slot("20:30", ZoneInfo(tz))
        assert mine() == [T + 21, T + 24]  # ertasi kuni faol bo'lmaganga yana yuborilmaydi (3 kunda 1)
        for uid in (active, idle, gone, opened):
            await r.delete(f"diet:{uid}", f"seen:{uid}")

    run(t)


def test_barcode_gtin14_variants_and_label_shared_for_everyone(monkeypatch):
    import json as _json

    from app.core.redis import get_redis
    from app.services import barcode

    assert "4780000123456" in barcode._variants("04780000123456")  # DataMatrix GTIN-14 -> EAN-13

    async def t(c, maker, cur):
        code = "4789999000017"
        r = get_redis()
        await r.delete(f"barcode:{code}", f"barcode:{code}:u1", f"barcode:{code}:u2")
        product = {"code": code, "name": "Qatiq", "brand": "", "serving": "", "per100": {"kcal": 60, "protein_g": 3, "carbs_g": 4, "fats_g": 3}, "source": "label"}
        # read_label natijasini saqlash qismi: biri o'qisa, boshqasi darhol topadi
        await r.set(f"barcode:{code}", _json.dumps(product))

        async def no_off(code_):
            raise AssertionError("bazadan topilgan mahsulot uchun tashqi API chaqirilmasligi kerak")

        monkeypatch.setattr(barcode, "_off", no_off)
        assert (await barcode.lookup(code, user_id=2))["name"] == "Qatiq"
        await r.delete(f"barcode:{code}")

    run(t)


def test_inline_share_card_own_meal_and_local_food(monkeypatch):
    from types import SimpleNamespace

    from app.bot.handlers import share
    from app.core.redis import get_redis
    from app.services import ai_vision

    async def no_ai(**kw):
        raise AssertionError("mahalliy bazada bor taom uchun AI chaqirilmasin")

    monkeypatch.setattr(ai_vision, "analyze_food_dish", no_ai)

    async def t(c, maker, cur):
        monkeypatch.setattr(share, "async_session_maker", maker)
        owner = await _mk_user(maker, BASE_TG + 1)
        other = await _mk_user(maker, BASE_TG + 2)
        async with maker() as s:
            m = MealLog(user_id=owner, dish_name="Osh", source_type="manual", kcal=820, protein_g=25, carbs_g=90, fats_g=38)
            s.add(m)
            await s.commit()
            mid = m.id
        await get_redis().delete(f"mealphoto:{mid}")

        async def ask(tg, query):
            got = {}

            async def answer(results, **kw):
                got["results"], got["kw"] = results, kw

            await share.inline_food(SimpleNamespace(query=query, from_user=SimpleNamespace(id=tg, language_code="uz"), answer=answer))
            return got

        r = await ask(BASE_TG + 1, f"#{mid}")  # o'z yozuvi — aniq raqamlar va taklif havolasi
        art = r["results"][0]
        assert "820 kkal" in art.input_message_content.message_text and art.reply_markup.inline_keyboard[0][0].url.endswith(f"ref_{owner}")
        r = await ask(BASE_TG + 2, f"#{mid}")  # begona yozuv ko'rinmaydi — faqat maslahat
        assert r["results"][0].id == "hint" and "820" not in r["results"][0].input_message_content.message_text
        assert other

        await get_redis().delete(*[k async for k in get_redis().scan_iter("inl:uz:*")] or ["-"])
        r = await ask(BASE_TG + 1, "osh 300g")
        assert r["results"] and "kkal" in r["results"][0].title and r["kw"]["is_personal"]

    run(t)
