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
from app.services.messages import msg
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
        "invite_link": f"https://t.me/{settings.BOT_USERNAME}?start=duel_{user.tg_id}",
        "boss_fight": {"title": "Oylik Boss Fight", "target": boss_target(user), "reward_xp": BOSS_XP, "done": await boss_done_this_month(db, user)},
        "best_pr": await best_pr(db, user),
    }


@router.get("/leaderboard")
async def get_leaderboard(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await social.leaderboard(db, user)


@router.post("/battle/random", dependencies=[Depends(rate_limit("battle_random", 10))])
async def random_battle(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Navbatda kutayotgan boshqa odam bo'lsa — darhol battle; bo'lmasa navbatga qo'yadi (raqib kelganda bot xabar beradi)."""
    user = await lock_user(db, user)
    if await social.active_battle(db, user):
        raise HTTPException(status_code=409, detail="Sizda faol battle bor")
    r = get_redis()
    while (cand := await r.lpop(QUEUE)) is not None:  # LPOP atomik — bitta raqibni ikki kishi ololmaydi
        await r.srem(QUEUED, cand)
        if int(cand) == user.id:
            continue
        other = await db.get(User, int(cand))
        if not other or await social.active_battle(db, other):
            continue
        await social.start_battle(db, other, user)
        await r.srem(QUEUED, user.id)
        await r.lrem(QUEUE, 0, user.id)
        await db.commit()
        for me, opp in ((other, user), (user, other)):
            try:
                await bot.send_message(me.tg_id, social.text("battle_found", me.lang, name=social.display_name(opp)))
            except Exception:  # botni bloklagan bo'lsa ham battle boshlanadi
                pass
        return {"status": "active"}
    if await r.sadd(QUEUED, user.id):
        await r.rpush(QUEUE, user.id)
    return {"status": "waiting"}


@router.post("/battle/cancel")
async def cancel_wait(user: User = Depends(get_current_user)):
    r = get_redis()
    await r.srem(QUEUED, user.id)
    await r.lrem(QUEUE, 0, user.id)
    return {"status": "cancelled"}


@router.post("/duel/create")
async def create_gym_duel(
    opponent_username: str = Query(..., min_length=3, max_length=64),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Do'stni @username bilan chaqirish: battle u havolani bosganda boshlanadi (rozilik bilan)."""
    if await social.active_battle(db, user):
        raise HTTPException(status_code=409, detail="Sizda faol battle bor")
    clean = opponent_username.replace("@", "").strip()
    opponent = (await db.execute(select(User).where(func.lower(User.username) == clean.lower()))).scalar_one_or_none()
    link = f"https://t.me/{settings.BOT_USERNAME}?start=duel_{user.tg_id}"
    if opponent and opponent.id == user.id:
        raise HTTPException(status_code=422, detail="O'zingiz bilan battle qilib bo'lmaydi")
    if opponent:
        try:
            await bot.send_message(opponent.tg_id, msg("duel_invite", opponent.lang, name=user.full_name or user.username or "—", link=link))
        except Exception:
            pass
    return {"status": "pending_invite", "invite_link": link}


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
