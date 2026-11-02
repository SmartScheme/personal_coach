from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Dict, Any

from app.core.database import get_db
from app.db.models import User, Archetype, BodyScan, UnitSystem

router = APIRouter()

@router.get("/profile")
async def get_user_profile(
    tg_id: int = Query(...),
    db: AsyncSession = Depends(get_db)
):
    """Foydalanuvchi profili, tanlangan qahramoni va oxirgi Body Scan diagnostikasi"""
    stmt = select(User).where(User.tg_id == tg_id)
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Qahramon ma'lumotlari
    arch_stmt = select(Archetype).where(Archetype.id == user.archetype_id)
    arch_res = await db.execute(arch_stmt)
    arch = arch_res.scalar_one_or_none()

    # Oxirgi Body Scan
    scan_stmt = select(BodyScan).where(BodyScan.user_id == user.id).order_by(BodyScan.created_at.desc())
    scan_res = await db.execute(scan_stmt)
    last_scan = scan_res.scalar_one_or_none()

    return {
        "status": "success",
        "user": {
            "tg_id": user.tg_id,
            "full_name": user.full_name,
            "username": user.username,
            "lang": user.lang,
            "region": user.region.value,
            "unit_system": user.unit_system.value,
            "athlete_tier": user.athlete_tier.value,
            "preferred_mode": user.preferred_mode.value,
            "is_pro": user.is_pro,
            "streak_days": user.current_streak_days,
            "xp_points": user.xp_points,
            "rpg_rank": user.rpg_rank,
            "targets": {
                "kcal": user.target_kcal,
                "protein_g": user.target_protein_g,
                "carbs_g": user.target_carbs_g,
                "fats_g": user.target_fats_g
            }
        },
        "archetype": {
            "id": arch.id if arch else "toji_fushiguro",
            "name": getattr(arch, f"name_{user.lang}", arch.name_uz) if arch else "Toji Fushiguro",
            "match_pct": user.hero_match_pct,
            "target_bf_pct": arch.target_body_fat_pct if arch else 10.5,
            "focus_muscles": arch.focus_muscles if arch else ["lats", "upper_chest", "abs"]
        },
        "last_scan": {
            "estimated_bf_min": last_scan.estimated_bf_min if last_scan else 17.0,
            "estimated_bf_max": last_scan.estimated_bf_max if last_scan else 19.0,
            "lagging_muscles": last_scan.lagging_muscles if last_scan else ["upper_chest", "rear_delts"],
            "posture_issues": last_scan.posture_issues if last_scan else ["rounded_shoulders"]
        } if last_scan else None
    }


@router.post("/update-settings")
async def update_settings(
    tg_id: int = Query(...),
    unit_system: str = Query(None), # metric / imperial
    lang: str = Query(None),
    archetype_id: str = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """Profil sozlamalarini (til, kg/lbs, tanlangan qahramon) yangilash"""
    stmt = select(User).where(User.tg_id == tg_id)
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if unit_system:
        user.unit_system = UnitSystem.IMPERIAL if unit_system == "imperial" else UnitSystem.METRIC
    if lang in ["uz", "ru", "en"]:
        user.lang = lang
    if archetype_id:
        user.archetype_id = archetype_id

    await db.commit()
    return {"status": "success", "message": "Settings updated"}
