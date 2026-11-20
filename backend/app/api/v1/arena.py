from typing import Literal

from aiogram.types import BufferedInputFile
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.bot_instance import bot
from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, lock_user
from app.core.ratelimit import rate_limit
from app.core.redis import get_redis
from app.db.models import User
from app.services import cards, referral, social
from app.services.progress import BOSS_XP, best_pr, boss_done_this_month, boss_target, rank_info
from app.services.retention_engine import streak_state

router = APIRouter()
QUEUE, QUEUED = "battle:queue", "battle:queued"  # random raqib navbati (Redis ro'yxat + takrorlanmaslik uchun set)


@router.get("/status")
async def get_arena_status(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """RPG daraja, faol battle, oylik Boss Fight va eng yaxshi PR."""
    waiting = bool(await get_redis().sismember(QUEUED, user.id))
    return {
        "status": "success",
        "rank": rank_info(user.xp_points),
        "current_streak": streak_state(user)["days"],
        "battle": await social.battle_view(db, user),
        "battle_waiting": waiting,
        "invites": await social.pending_view(db, user),
        "battle_id": user.id,
        "invite_link": f"https://t.me/{settings.BOT_USERNAME}?start=duel_{user.tg_id}",
        "boss_fight": {"title": "Oylik Boss Fight", "target": boss_target(user), "reward_xp": BOSS_XP, "done": await boss_done_this_month(db, user)},
        "best_pr": await best_pr(db, user),
    }


@router.get("/leaderboard")
async def get_leaderboard(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await social.leaderboard(db, user)


@router.post("/battle/random", dependencies=[Depends(rate_limit("battle_random", 10))])
async def random_battle(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Navbatda kutayotgan odam bo'lsa — unga taklif ketadi (u qabul qilsa boshlanadi); bo'lmasa navbatga qo'yadi."""
    user = await lock_user(db, user)
    if await social.active_battle(db, user):
        raise HTTPException(status_code=409, detail="Sizda faol battle bor")
    r = get_redis()
    while (cand := await r.lpop(QUEUE)) is not None:  # LPOP atomik — bitta raqibni ikki kishi ololmaydi
        await r.srem(QUEUED, cand)
        if int(cand) == user.id:
            continue
        other = await db.get(User, int(cand))
        if not other:
            continue
        d, err = await social.invite(db, user, other)
        if not d:
            continue
        await r.srem(QUEUED, user.id)
        await r.lrem(QUEUE, 0, user.id)
        await db.commit()
        await social.send_invite(bot, d, user, other, random=True)
        return {"status": "invited", "name": social.display_name(other)}
    if await r.sadd(QUEUED, user.id):
        await r.rpush(QUEUE, user.id)
    return {"status": "waiting"}


@router.post("/battle/invite", dependencies=[Depends(rate_limit("battle_invite", 10))])
async def invite_by_code(code: str = Query(..., min_length=1, max_length=64), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Do'stni battle ID (raqam) yoki @username orqali chaqirish — u botda «Qabul qilaman» bosganda boshlanadi."""
    clean = code.strip().lstrip("@")
    q = select(User).where(User.id == int(clean)) if clean.isdigit() else select(User).where(func.lower(User.username) == clean.lower())
    other = (await db.execute(q)).scalar_one_or_none()
    if not other or not other.is_onboarded:
        raise HTTPException(status_code=404, detail="Bunday foydalanuvchi topilmadi. ID yoki @username'ni tekshiring.")
    d, err = await social.invite(db, user, other)
    if not d:
        detail = {"self": "O'zingizni chaqirib bo'lmaydi", "you_busy": "Sizda faol battle bor", "they_busy": "Do'stingizda hozir faol battle bor"}[err]
        raise HTTPException(status_code=409, detail=detail)
    await db.commit()
    await social.send_invite(bot, d, user, other)
    return {"status": "invited", "name": social.display_name(other)}


@router.post("/battle/{duel_id}/respond")
async def respond_invite(duel_id: int, accept: bool = Query(...), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    d, result = await social.respond(db, duel_id, user, accept)
    if result in ("gone", "busy"):
        raise HTTPException(status_code=409, detail=social.text("battle_" + result, user.lang))
    await db.commit()
    challenger = await db.get(User, d.challenger_id)
    if result == "accepted":
        await social.notify_start(bot, challenger, user)
    else:
        try:
            await bot.send_message(challenger.tg_id, social.text("battle_declined", challenger.lang, name=social.display_name(user)))
        except Exception:
            pass
    return {"status": result}


@router.post("/battle/cancel")
async def cancel_wait(user: User = Depends(get_current_user)):
    r = get_redis()
    await r.srem(QUEUED, user.id)
    await r.lrem(QUEUE, 0, user.id)
    return {"status": "cancelled"}


@router.post("/share", dependencies=[Depends(rate_limit("share_card", 5))])
async def share(kind: Literal["week", "scan"] = Query("week"), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Natija kartasini bot foydalanuvchiga rasm qilib yuboradi (ostida do'st havolasi) — u yerdan storis/do'stlarga ulashadi."""
    try:
        jpeg = await (cards.week_card if kind == "week" else cards.scan_card)(db, user)
    except LookupError:
        raise HTTPException(status_code=404, detail="Avval tana skanini qiling")
    try:
        await bot.send_photo(user.tg_id, BufferedInputFile(jpeg, filename="iron-form.jpg"),
                             caption=social.text("share_caption", user.lang, link=referral.link_for(user)) + "\n\n" + social.text("share_hint", user.lang),
                             reply_markup=referral.share_keyboard(user))
    except Exception:
        raise HTTPException(status_code=503, detail="Telegram'ga yuborib bo'lmadi. Botni bloklamaganingizni tekshiring.")
    return {"status": "sent"}
