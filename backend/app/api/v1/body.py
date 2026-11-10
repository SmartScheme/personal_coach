"""Tana ma'lumotlari, profil rasmi va oldin/keyin progress rasmlari (faqat foydalanuvchi roziligi bilan saqlanadi)."""
from datetime import datetime, timedelta, timezone
from io import BytesIO
from typing import Literal, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from aiogram.types import BufferedInputFile

from app.api.v1.nutrition import read_image_upload
from app.bot.bot_instance import bot
from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, lock_user
from app.core.ratelimit import rate_limit
from app.core.redis import get_redis
from app.db.models import Archetype, BodyScan, GymDuel, PaymentOrder, ProgressPhoto, User
from app.services.ai_vision import analyze_physique_ram_only, compare_progress_ai
from app.services.limits import consume_free, limit_text, refund_free
from app.services.nutrition_targets import apply_targets
from app.services.photos import AVATAR_PX, PROGRESS_PX, normalize_jpeg
from app.services.programs import ALL_MUSCLES

router = APIRouter()
CHECKIN_DAYS = 28  # har 4 haftada yangi progress rasm


def _targets(user: User) -> dict:
    return {"kcal": user.target_kcal, "protein_g": user.target_protein_g, "carbs_g": user.target_carbs_g, "fats_g": user.target_fats_g}


class BodyIn(BaseModel):
    height_cm: float = Field(ge=120, le=230)
    weight_kg: float = Field(ge=30, le=250)
    age: int = Field(ge=12, le=80)
    sex: Optional[Literal["male", "female"]] = None


@router.post("/body")
async def update_body(body: BodyIn, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Bo'y, vazn, yosh (va jins) — kunlik kaloriya va oqsil me'yori darhol qayta hisoblanadi."""
    user = await lock_user(db, user)
    user.height_cm, user.weight_kg, user.age = body.height_cm, body.weight_kg, body.age
    if body.sex:
        user.ai_profile = {**(user.ai_profile or {}), "sex": body.sex}
    apply_targets(user)
    await db.commit()
    return {"status": "success", "targets": _targets(user)}


async def _normalized(file: UploadFile, max_px: int) -> bytes:
    raw = await read_image_upload(file)
    try:
        return normalize_jpeg(raw.getvalue(), max_px)
    except Exception:
        raise HTTPException(status_code=415, detail="Rasmni o'qib bo'lmadi")
    finally:
        raw.close()


# --- Profil rasmi ---
@router.post("/avatar", dependencies=[Depends(rate_limit("avatar", 6))])
async def upload_avatar(file: UploadFile = File(...), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    jpeg = await _normalized(file, AVATAR_PX)
    await db.execute(delete(ProgressPhoto).where(ProgressPhoto.user_id == user.id, ProgressPhoto.kind == "avatar"))
    db.add(ProgressPhoto(user_id=user.id, kind="avatar", image=jpeg))
    await db.commit()
    return {"status": "success"}


@router.get("/avatar")
async def get_avatar(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    img = (await db.execute(select(ProgressPhoto.image).where(ProgressPhoto.user_id == user.id, ProgressPhoto.kind == "avatar"))).scalar_one_or_none()
    if img is None:
        raise HTTPException(status_code=404, detail="No avatar")
    return Response(content=img, media_type="image/jpeg", headers={"Cache-Control": "private, no-store"})


@router.delete("/avatar")
async def delete_avatar(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(delete(ProgressPhoto).where(ProgressPhoto.user_id == user.id, ProgressPhoto.kind == "avatar"))
    await db.commit()
    return {"status": "success"}


# --- Oldin / keyin ---
def checkin_state(dates: list) -> dict:
    """Birinchi rasm — "oldin". Oxirgisidan CHECKIN_DAYS o'tsa — yangi rasm vaqti."""
    if not dates:
        return {"has_baseline": False, "due": True, "next_date": None, "days_left": 0}
    nxt = max(dates) + timedelta(days=CHECKIN_DAYS)
    left = (nxt - datetime.now(timezone.utc)).days
    return {"has_baseline": True, "due": left <= 0, "next_date": nxt.date().isoformat(), "days_left": max(0, left)}


async def _progress_rows(db: AsyncSession, user: User):
    return (
        await db.execute(
            select(ProgressPhoto.id, ProgressPhoto.created_at, ProgressPhoto.weight_kg, ProgressPhoto.comparison, ProgressPhoto.scan_id)
            .where(ProgressPhoto.user_id == user.id, ProgressPhoto.kind == "progress")
            .order_by(ProgressPhoto.created_at)
        )
    ).all()


@router.get("/progress")
async def progress(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = await _progress_rows(db, user)
    scans = {s.id: s for s in (await db.execute(select(BodyScan).where(BodyScan.id.in_([r.scan_id for r in rows if r.scan_id])))).scalars()}
    return {
        "status": "success",
        "checkin_days": CHECKIN_DAYS,
        **checkin_state([r.created_at for r in rows]),
        "photos": [
            {
                "id": r.id,
                "date": r.created_at.date().isoformat(),
                "weight_kg": r.weight_kg,
                "bf": round((scans[r.scan_id].estimated_bf_min + scans[r.scan_id].estimated_bf_max) / 2, 1) if r.scan_id in scans else None,
                "match_pct": scans[r.scan_id].hero_match_pct if r.scan_id in scans else None,
                "comparison": r.comparison,
            }
            for r in rows
        ],
        "focus": (user.ai_profile or {}).get("progress_focus", []),
    }


@router.post("/progress-photo", dependencies=[Depends(rate_limit("progress_photo", 4))])
async def upload_progress_photo(
    file: UploadFile = File(...),
    consent: bool = Form(...),
    weight_kg: Optional[float] = Form(None, ge=30, le=250),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Progress rasm: skan + (oldingisi bo'lsa) taqqoslash; natijaga ko'ra reja kuchaytiriladi."""
    if not consent:
        raise HTTPException(status_code=422, detail="Rasmni saqlash uchun rozilik kerak")
    jpeg = await _normalized(file, PROGRESS_PX)
    user = await lock_user(db, user)
    if not await consume_free(user, "scan"):
        raise HTTPException(status_code=402, detail=limit_text("scan", user.lang))
    if weight_kg:
        user.weight_kg = weight_kg
    arch = (await db.execute(select(Archetype).where(Archetype.id == user.archetype_id))).scalar_one_or_none() if user.archetype_id else None
    goal_name = getattr(arch, f"name_{user.lang}", None) or user.archetype_id or "athletic"

    scan_row, scan = None, None
    try:
        scan = await analyze_physique_ram_only(
            image_bytes=BytesIO(jpeg), archetype_id=goal_name, archetype_focus_muscles=arch.focus_muscles if arch else ["lats", "upper_chest", "abs"],
            lang=user.lang, height_cm=user.height_cm, weight_kg=user.weight_kg,
            archetype_key=user.archetype_id, target_bf_pct=arch.target_body_fat_pct if arch else None, sex=(user.ai_profile or {}).get("sex", "male"),
        )
        scan_row = BodyScan(
            user_id=user.id, estimated_bf_min=scan.estimated_bf_min, estimated_bf_max=scan.estimated_bf_max, somatotype=scan.somatotype,
            strong_muscles=scan.strong_muscles, lagging_muscles=scan.lagging_muscles, posture_issues=scan.posture_issues,
            hero_match_pct=scan.hero_match_score, ai_feedback_uz=scan.coach_diagnosis_message,
        )
        db.add(scan_row)
        user.hero_match_pct = scan.hero_match_score
        await db.flush()
    except Exception:
        scan = None  # AI band bo'lsa ham rasm saqlanadi — taqqoslash keyingi safar ishlaydi
        await refund_free(user, "scan")

    prev = (
        await db.execute(
            select(ProgressPhoto).where(ProgressPhoto.user_id == user.id, ProgressPhoto.kind == "progress").order_by(ProgressPhoto.created_at.desc()).limit(1)
        )
    ).scalar_one_or_none()
    comparison = None
    if prev:
        days = max(1, (datetime.now(timezone.utc) - prev.created_at).days)
        try:
            comparison = (
                await compare_progress_ai(BytesIO(prev.image), BytesIO(jpeg), days, prev.weight_kg, user.weight_kg, goal_name, list(ALL_MUSCLES), user.lang)
            ).model_dump() | {"days": days}
        except Exception:
            comparison = None

    # Rejani kuchaytirish: hali orqada qolgan mushaklar keyingi mashg'ulotlarda birinchi tanlanadi
    lagging = (comparison or {}).get("still_lagging") or [m for m in (scan.lagging_muscles if scan else []) if m in ALL_MUSCLES]
    if lagging:
        user.ai_profile = {**(user.ai_profile or {}), "progress_focus": lagging[:4]}
    targets_changed = apply_targets(user) if weight_kg else False

    db.add(ProgressPhoto(user_id=user.id, kind="progress", image=jpeg, weight_kg=user.weight_kg, scan_id=scan_row.id if scan_row else None, comparison=comparison))
    await db.commit()
    rows = await _progress_rows(db, user)
    return {
        "status": "success",
        "is_baseline": prev is None,
        "scan": {"bf_min": scan.estimated_bf_min, "bf_max": scan.estimated_bf_max, "match_pct": scan.hero_match_score, "lagging": scan.lagging_muscles, "message": scan.coach_diagnosis_message} if scan else None,
        "comparison": comparison,
        "focus": lagging[:4],
        "targets": _targets(user) if targets_changed else None,
        **checkin_state([r.created_at for r in rows]),
    }


@router.get("/progress-photo/{photo_id}")
async def progress_photo(photo_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    img = (
        await db.execute(select(ProgressPhoto.image).where(ProgressPhoto.id == photo_id, ProgressPhoto.user_id == user.id, ProgressPhoto.kind == "progress"))
    ).scalar_one_or_none()
    if img is None:
        raise HTTPException(status_code=404, detail="Not found")
    return Response(content=img, media_type="image/jpeg", headers={"Cache-Control": "private, no-store"})


@router.delete("/progress-photo/{photo_id}")
async def delete_progress_photo(photo_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    res = await db.execute(delete(ProgressPhoto).where(ProgressPhoto.id == photo_id, ProgressPhoto.user_id == user.id, ProgressPhoto.kind == "progress"))
    if not res.rowcount:
        raise HTTPException(status_code=404, detail="Not found")
    await db.commit()
    return {"status": "success"}


# --- Hisobni butunlay o'chirish (maxfiylik siyosati: foydalanuvchi huquqi) ---
@router.delete("/me")
async def delete_account(confirm: str = Query(..., max_length=20), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Barcha shaxsiy ma'lumotlar o'chiriladi: profil, mashqlar, ovqatlar, skanlar, rasmlar, suhbat tarixi.
    To'lov yozuvlari qonun va to'lov tizimi talabi bilan anonim (egasiz) holda qoladi."""
    if confirm != "DELETE":
        raise HTTPException(status_code=422, detail="confirm=DELETE kerak")
    user = await lock_user(db, user)
    await db.execute(delete(GymDuel).where(or_(GymDuel.challenger_id == user.id, GymDuel.opponent_id == user.id)))
    await db.execute(update(User).where(User.coach_id == user.tg_id).values(coach_id=None))  # coach_id = trenerning tg_id si
    await db.execute(update(PaymentOrder).where(PaymentOrder.user_id == user.id, PaymentOrder.state == "pending").values(state="cancelled"))
    await db.execute(update(PaymentOrder).where(PaymentOrder.user_id == user.id).values(user_id=None))
    tg_id, uid = user.tg_id, user.id
    # ORM o'chirishi bolalarni NULL qilishga urinadi — bazaning o'zi CASCADE bilan o'chiradi (rasmlar, skanlar, mashqlar, ovqatlar)
    await db.execute(delete(User).where(User.id == uid))
    await db.commit()
    try:
        await get_redis().delete(f"coach:{tg_id}")
    except Exception:
        pass
    return {"status": "deleted"}



SHARE_CAPTION = {
    "uz": "💪 Mening natijam! Sen ham boshlab ko'r: https://t.me/{bot}",
    "ru": "💪 Мой результат! Попробуй и ты: https://t.me/{bot}",
    "en": "💪 My progress! Start yours: https://t.me/{bot}",
}


@router.post("/share-card", dependencies=[Depends(rate_limit("share_card", 5))])
async def share_card(file: UploadFile = File(...), user: User = Depends(get_current_user)):
    """Oldin/keyin kartasini bot foydalanuvchining o'ziga rasm qilib yuboradi — u yerdan istalgan joyga ulashadi. Serverda saqlanmaydi."""
    jpeg = await _normalized(file, 1350)
    try:
        await bot.send_photo(
            user.tg_id,
            BufferedInputFile(jpeg, filename="peak-progress.jpg"),
            caption=SHARE_CAPTION.get(user.lang, SHARE_CAPTION["uz"]).format(bot=settings.BOT_USERNAME),
        )
    except Exception:
        raise HTTPException(status_code=503, detail="Telegram'ga yuborib bo'lmadi. Botni bloklamaganingizni tekshiring.")
    return {"status": "sent"}
