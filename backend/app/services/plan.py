"""Foydalanuvchi rejasini o'zgartirish — profil "Tahrirlash" formasi ham, murabbiy chati ham shu yagona joydan foydalanadi.
Qiymatlar shu yerda tekshiriladi (AI noto'g'ri qiymat qaytarsa ham bazaga tushmaydi)."""
from typing import Dict, Iterable, List, Optional

from pydantic import BaseModel, Field

from app.db.models import AthleteTier
from app.services.nutrition_targets import apply_targets

GOALS = ("fat_loss", "recomp", "muscle_gain", "strength")
TIERS = ("rookie", "warrior", "titan")
EQUIPMENT = ("full_gym", "dumbbells_only", "home_calisthenics")
INJURIES = ("none", "spine")
SPLITS = ("auto", "full_body", "upper_lower", "ppl", "bro")


class PlanChange(BaseModel):
    goal: Optional[str] = Field(None, description="fat_loss | recomp | muscle_gain | strength")
    tier: Optional[str] = Field(None, description="rookie | warrior | titan (training experience)")
    equipment: Optional[str] = Field(None, description="full_gym | dumbbells_only | home_calisthenics")
    injury: Optional[str] = Field(None, description="none | spine (back problems)")
    split: Optional[str] = Field(None, description="Training split: full_body | upper_lower | ppl (push/pull/legs) | bro (one body part per day: chest+triceps, back+biceps, legs, shoulders+abs) | auto")
    schedule_days: Optional[List[int]] = Field(None, description="Training weekdays, 0=Monday ... 6=Sunday")
    avoid_exercise_ids: Optional[List[str]] = Field(None, description="Exercise ids the user wants removed from the plan")
    restore_exercise_ids: Optional[List[str]] = Field(None, description="Previously removed exercise ids to bring back")
    weight_kg: Optional[float] = Field(None, description="New body weight in kg")


def apply_plan_change(user, change: PlanChange, known_exercise_ids: Iterable[str]) -> List[str]:
    """O'zgargan maydonlar ro'yxatini qaytaradi. Noto'g'ri qiymatlar e'tiborsiz qoldiriladi (chatda xato chiqmasin)."""
    profile: Dict = dict(user.ai_profile or {})
    known = set(known_exercise_ids)
    changed: List[str] = []

    for field, allowed in (("goal", GOALS), ("equipment", EQUIPMENT), ("injury", INJURIES), ("split", SPLITS)):
        val = getattr(change, field)
        if val in allowed and profile.get(field) != val:
            profile[field] = val
            changed.append(field)
    if change.tier in TIERS and user.athlete_tier.value != change.tier:
        user.athlete_tier = AthleteTier(change.tier)
        changed.append("tier")
    if change.schedule_days is not None:
        days = sorted({d for d in change.schedule_days if isinstance(d, int) and 0 <= d <= 6})
        if days and days != profile.get("schedule"):
            profile["schedule"] = days
            changed.append("schedule")
    avoid = list(profile.get("avoid_exercises") or [])
    add = [i for i in dict.fromkeys(change.avoid_exercise_ids or []) if i in known and i not in avoid]
    remove = set(change.restore_exercise_ids or []) & set(avoid)
    if add or remove:
        profile["avoid_exercises"] = [i for i in avoid if i not in remove] + add
        changed.append("exercises")
    if change.weight_kg is not None and 30 <= change.weight_kg <= 250 and change.weight_kg != user.weight_kg:
        user.weight_kg = round(float(change.weight_kg), 1)
        changed.append("weight_kg")

    if changed:
        if {"goal", "tier", "equipment", "injury", "split", "schedule"} & set(changed):
            profile.pop("ai_program", None)  # eski AI dastur yangi sozlamaga mos emas — shablon ishlaydi, foydalanuvchi qayta tuzdiradi
        user.ai_profile = profile
        if {"goal", "weight_kg"} & set(changed):
            apply_targets(user)  # maqsad yoki vazn o'zgarsa kaloriya/oqsil qayta hisoblanadi
    return changed
