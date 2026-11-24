from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.config import settings
from app.core.deps import get_current_user, lock_user, pro_active
from app.core.ratelimit import rate_limit
from app.api.v1.nutrition import read_image_upload
from app.services.ai_goal import apply_goal, infer_goal
from app.services.retention_engine import streak_state
from app.services import referral
from app.services.billing import start_trial
from app.services.loads import RECORD_LIFTS
from app.services.nutrition_targets import apply_targets
from datetime import datetime, timezone

from sqlalchemy import func

from app.db.models import AthleteTier, User, Archetype, BodyScan, Exercise, MealLog, ProgressPhoto, SubscriptionTier, UnitSystem, WorkoutSession
from app.services.plan import EQUIPMENT, GOALS, INJURIES, TIERS, PlanChange, apply_plan_change
from app.services.programs import program_for
from app.services.progress import avatar_for, transformation

router = APIRouter()

# Maqsad tana tavsiflari (uz, ru, en) — bazadagi title_uz o'rniga tilga mos
ARCHETYPE_TITLES = {
 "toji_fushiguro": ("Keng yelka, ingichka bel, quruq kuch (10-12% yog')", "Широкие плечи, узкая талия, сухая сила (10–12% жира)", "Broad shoulders, narrow waist, lean strength (10–12% fat)"),
 "guts_berserk": ("Og'ir bazaviy mashqlar, qalin orqa va kuchli oyoqlar", "Тяжёлая база, мощная спина и сильные ноги", "Heavy compounds, a thick back and strong legs"),
 "baki_hanma": ("Funksional kuch, chidamlilik va kesilgan press", "Функциональная сила, выносливость и рельефный пресс", "Functional strength, endurance and a cut core"),
 "cbum_classic": ("Klassik proporsiya: keng yelka, ko'krak, yuqori hajm", "Классические пропорции: плечи, грудь, большой объём", "Classic proportions: wide shoulders, chest, high volume"),
 "fight_club": ("Yog'ni kamaytirish, kesilgan relyef va 12 000 qadam", "Снижение жира, рельеф и 12 000 шагов", "Fat loss, sharp definition and 12,000 steps"),
 "athletic_hourglass": ("Yelka–bel–son nisbati: kuchli oyoqlar va dumba, tor bel", "Баланс плеч, талии и бёдер: сильные ноги и ягодицы", "Shoulder–waist–hip balance: strong legs & glutes, defined waist"),
 "toned_lean": ("Yengil relyef, kuchli core, energiya va chidamlilik", "Лёгкий рельеф, сильный кор, энергия и выносливость", "Light definition, strong core, energy and endurance")
}


@router.get("/profile")
async def get_user_profile(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Foydalanuvchi profili, tanlangan qahramoni va oxirgi Body Scan diagnostikasi"""
    arch = None
    if user.archetype_id:
        arch = (await db.execute(select(Archetype).where(Archetype.id == user.archetype_id))).scalar_one_or_none()

    last_scan = (
        await db.execute(
            select(BodyScan).where(BodyScan.user_id == user.id).order_by(BodyScan.created_at.desc()).limit(1)
        )
    ).scalar_one_or_none()

    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    protein = (
        await db.execute(select(func.coalesce(func.sum(MealLog.protein_g), 0.0)).where(MealLog.user_id == user.id, MealLog.logged_at >= today))
    ).scalar_one()
    trained = [datetime.fromisoformat(v) for v in (user.last_muscle_train_dates or {}).values()]
    days_since = (datetime.now(timezone.utc) - max(trained)).days if trained else None
    avatar = avatar_for(user.current_streak_days, protein / user.target_protein_g * 100 if user.target_protein_g else 0, days_since)

    return {
        "status": "success",
        "avatar": avatar,
        "transformation": await transformation(db, user),
        "inspiration": (user.ai_profile or {}).get("inspiration"),
        "strength": (user.ai_profile or {}).get("strength"),
        "schedule": (user.ai_profile or {}).get("schedule"),
        "train_time": (user.ai_profile or {}).get("train_time"),
        "plan": await _plan_view(db, user),
        "body": {"height_cm": user.height_cm, "weight_kg": user.weight_kg, "age": user.age, "sex": (user.ai_profile or {}).get("sex", "male")},
        "has_avatar": (
            await db.execute(select(func.count()).select_from(ProgressPhoto).where(ProgressPhoto.user_id == user.id, ProgressPhoto.kind == "avatar"))
        ).scalar_one() > 0,
        "user": {
            "tg_id": user.tg_id,
            "is_onboarded": user.is_onboarded,
            "full_name": user.full_name,
            "username": user.username,
            "lang": user.lang,
            "region": user.region.value,
            "unit_system": user.unit_system.value,
            "athlete_tier": user.athlete_tier.value,
            "preferred_mode": user.preferred_mode.value,
            "is_pro": pro_active(user),  # muddati o'tgan obuna PRO ko'rinmasin
            "is_coach": user.is_coach,
            "streak_days": (streak := streak_state(user))["days"],
            "streak_today": streak["today"],  # bosh sahifada "olovni saqla" tugmalari shunga qarab
            "streak_best": user.longest_streak_days,
            "streak_freezes": user.streak_freezes_left,
            "xp_points": user.xp_points,
            "workouts_done": (
                await db.execute(select(func.count()).select_from(WorkoutSession).where(WorkoutSession.user_id == user.id, WorkoutSession.is_completed.is_(True)))
            ).scalar_one(),
            "rpg_rank": user.rpg_rank,
            "targets": {
                "kcal": user.target_kcal,
                "protein_g": user.target_protein_g,
                "carbs_g": user.target_carbs_g,
                "fats_g": user.target_fats_g,
            },
        },
        "archetype": {
            "id": arch.id if arch else None,
            "name": getattr(arch, f"name_{user.lang}", arch.name_uz) if arch else None,
            "match_pct": user.hero_match_pct,
            "target_bf_pct": arch.target_body_fat_pct if arch else None,
            "focus_muscles": arch.focus_muscles if arch else [],
        },
        "last_scan": {
            "estimated_bf_min": last_scan.estimated_bf_min,
            "estimated_bf_max": last_scan.estimated_bf_max,
            "somatotype": last_scan.somatotype,
            "created_at": last_scan.created_at.isoformat(),
            "hero_match_pct": last_scan.hero_match_pct,
            "feedback": last_scan.ai_feedback_uz,
            "lagging_muscles": last_scan.lagging_muscles,
            "posture_issues": last_scan.posture_issues,
        }
        if last_scan
        else None,
    }


@router.get("/archetypes")
async def list_archetypes(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Profil sahifasidagi qahramonlar ro'yxati (bazadan)"""
    rows = (await db.execute(select(Archetype))).scalars().all()
    return {
        "archetypes": [
            {
                "id": a.id,
                "name": getattr(a, f"name_{user.lang}", a.name_uz),
                "title": ARCHETYPE_TITLES.get(a.id, (a.title_uz,) * 3)[{"uz": 0, "ru": 1, "en": 2}.get(user.lang, 0)],
                "target_bf_pct": a.target_body_fat_pct,
                "focus_muscles": a.focus_muscles,
            }
            for a in rows
        ]
    }


async def _plan_view(db: AsyncSession, user: User) -> dict:
    p = user.ai_profile or {}
    program = program_for(user.archetype_id, p)
    avoid = p.get("avoid_exercises") or []
    names = dict((await db.execute(select(Exercise.id, getattr(Exercise, f"name_{user.lang}", Exercise.name_uz)).where(Exercise.id.in_(avoid)))).all()) if avoid else {}
    return {
        "goal": p.get("goal"), "tier": user.athlete_tier.value, "equipment": p.get("equipment", "full_gym"), "injury": p.get("injury", "none"), "split": p.get("split", "auto"),
        "style": program.style, "days": [d.name for d in program.days],
        "ai": bool(p.get("ai_program")), "why": (p.get("ai_program") or {}).get("why"),
        "avoid": [{"id": i, "name": names.get(i, i)} for i in avoid],
    }


class PlanIn(PlanChange):
    pass


@router.patch("/plan")
async def update_plan(body: PlanIn, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Profildagi "Tahrirlash": maqsad, daraja, jihoz, jarohat, kunlar, olib tashlangan mashqlar (faqat yuborilganlari o'zgaradi)."""
    for field, allowed in (("goal", GOALS), ("tier", TIERS), ("equipment", EQUIPMENT), ("injury", INJURIES)):
        val = getattr(body, field)
        if val is not None and val not in allowed:
            raise HTTPException(status_code=422, detail=f"{field} must be one of {', '.join(allowed)}")
    if body.schedule_days is not None and (not body.schedule_days or any(not 0 <= d <= 6 for d in body.schedule_days)):
        raise HTTPException(status_code=422, detail="schedule_days must be 0..6")
    if body.weight_kg is not None and not 30 <= body.weight_kg <= 250:
        raise HTTPException(status_code=422, detail="weight_kg must be 30..250")
    user = await lock_user(db, user)
    ids = (await db.execute(select(Exercise.id))).scalars().all()
    changed = apply_plan_change(user, body, ids)
    await db.commit()
    return {"status": "success", "changed": changed, "plan": await _plan_view(db, user),
            "targets": {"kcal": user.target_kcal, "protein_g": user.target_protein_g, "carbs_g": user.target_carbs_g, "fats_g": user.target_fats_g}}


@router.post("/update-settings")
async def update_settings(
    unit_system: Optional[str] = None,  # metric / imperial
    lang: Optional[str] = None,
    archetype_id: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Profil sozlamalarini (til, kg/lbs, tanlangan qahramon) yangilash"""
    if unit_system:
        user.unit_system = UnitSystem.IMPERIAL if unit_system == "imperial" else UnitSystem.METRIC
    if lang in ("uz", "ru", "en"):
        user.lang = lang
    if archetype_id:
        if not (await db.execute(select(Archetype.id).where(Archetype.id == archetype_id))).scalar_one_or_none():
            raise HTTPException(status_code=422, detail="Unknown archetype_id")
        if archetype_id != user.archetype_id:
            user.ai_profile = {k: v for k, v in (user.ai_profile or {}).items() if k != "inspiration"}
        user.archetype_id = archetype_id
        apply_targets(user)  # maqsad o'zgarsa ovqat me'yori ham o'zgaradi

    return {"status": "success", "message": "Settings updated"}


@router.post("/inspiration", dependencies=[Depends(rate_limit("inspiration", 6))])
async def set_inspiration(
    text: Optional[str] = Form(None, max_length=500),
    file: Optional[UploadFile] = File(None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Maqsadni ilhomdan aniqlash: personaj/sportchi nomi yoki namuna rasm -> eng yaqin tana turi + urg'u mushaklari."""
    user = await lock_user(db, user)
    text = (text or "").strip()
    if not text and not file:
        raise HTTPException(status_code=422, detail="Write who you want to look like or upload a reference photo")
    image_io = await read_image_upload(file) if file else None
    try:
        goal = await infer_goal(text, image_io, user.lang)
    except Exception:
        raise HTTPException(status_code=503, detail="AI vaqtincha ishlamayapti. Tayyor tana turlaridan birini tanlang.")
    finally:
        if image_io:
            image_io.close()
    if not (await db.execute(select(Archetype.id).where(Archetype.id == goal.archetype_id))).scalar_one_or_none():
        raise HTTPException(status_code=503, detail="Goal could not be matched")
    apply_goal(user, goal, text, bool(file))
    apply_targets(user)
    await db.commit()
    return {"archetype_id": goal.archetype_id, "focus_muscles": goal.focus_muscles, "summary": goal.summary}


class StrengthIn(BaseModel):
    experience: Literal["new", "some", "experienced"]
    records: Dict[str, float] = Field(default_factory=dict)  # mashq id -> 8 marta ko'tara oladigan vazn (kg)


@router.post("/strength")
async def set_strength(body: StrengthIn, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Kuch profili: tajriba va asosiy mashqlardagi rekordlar — boshlang'ich ishchi vaznlar shundan hisoblanadi."""
    bad = [k for k, v in body.records.items() if k not in RECORD_LIFTS or not (0 < v <= 400)]
    if bad:
        raise HTTPException(status_code=422, detail=f"Invalid records: {', '.join(bad)}")
    user = await lock_user(db, user)
    user.ai_profile = {**(user.ai_profile or {}), "strength": {"experience": body.experience, "records": {k: round(v, 1) for k, v in body.records.items()}}}
    await db.commit()
    return {"status": "success", "strength": user.ai_profile["strength"]}



class ScheduleIn(BaseModel):
    days: List[int] = Field(min_length=1, max_length=7)  # 0 = dushanba ... 6 = yakshanba
    time: Optional[str] = Field(None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")  # odatiy mashq vaqti, mahalliy (HH:MM)


@router.post("/schedule")
async def set_schedule(body: ScheduleIn, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Haftalik mashq jadvali: qolgan kunlar dam (tiklanish) kunlari."""
    days = sorted(set(body.days))
    if any(d < 0 or d > 6 for d in days):
        raise HTTPException(status_code=422, detail="days must be 0..6")
    user = await lock_user(db, user)
    extra = {"train_time": body.time} if body.time else {}
    user.ai_profile = {**(user.ai_profile or {}), "schedule": days, **extra}
    await db.commit()
    return {"status": "success", "schedule": days, "train_time": user.ai_profile.get("train_time")}



class OnboardingIn(BaseModel):
    goal: Literal["fat_loss", "recomp", "muscle_gain", "strength"]
    tier: Literal["rookie", "warrior", "titan"]
    equipment: Literal["full_gym", "dumbbells_only", "home_calisthenics"]
    injury: Literal["none", "spine"]
    sex: Literal["male", "female"]
    height_cm: float = Field(ge=120, le=230)
    weight_kg: float = Field(ge=30, le=250)
    age: int = Field(ge=12, le=80)


@router.get("/trial-status")
async def trial_status(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Bepul PRO hisoblagichi: necha kun qoldi va shu davrdagi shaxsiy natijalar ("nimani yo'qotasan")."""
    from app.services.billing import offer_until, price_uzs

    now = datetime.now(timezone.utc)
    on_trial = user.subscription_tier == SubscriptionTier.TRIAL and pro_active(user)
    offer = offer_until(user)
    if not on_trial and not offer:
        return {"active": False}
    workouts = (await db.execute(select(func.count()).select_from(WorkoutSession).where(
        WorkoutSession.user_id == user.id, WorkoutSession.is_completed.is_(True)))).scalar_one()
    meals = (await db.execute(select(func.count()).select_from(MealLog).where(MealLog.user_id == user.id))).scalar_one()
    scan = (await db.execute(select(BodyScan).where(BodyScan.user_id == user.id).order_by(BodyScan.created_at.desc()).limit(1))).scalar_one_or_none()
    left = (user.pro_expires_at - now) if on_trial else (offer - now)
    return {
        "active": True,
        "kind": "trial" if on_trial else "offer",
        "days_left": max(0, left.days),
        "hours_left": max(0, int(left.total_seconds() // 3600)),
        "workouts": workouts,
        "meals": meals,
        "bf": [scan.estimated_bf_min, scan.estimated_bf_max] if scan else None,
        "price_uzs": price_uzs(user),
        "regular_price_uzs": settings.PRO_PRICE_UZS,
    }


@router.get("/referral")
async def get_referral(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Do'st taklifi: shaxsiy havola, yuborish havolasi va "1 do'st = 3 kun PRO" bo'yicha holat."""
    return await referral.status(db, user)


@router.post("/onboarding")
async def onboarding(body: OnboardingIn, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Botdagi savolnoma bilan bir xil sozlash — to'liq Mini App ichida."""
    user = await lock_user(db, user)
    user.ai_profile = {
        **{k: v for k, v in (user.ai_profile or {}).items() if k != "step"},
        "goal": body.goal, "equipment": body.equipment, "injury": body.injury, "sex": body.sex,
    }
    user.athlete_tier = AthleteTier(body.tier)
    user.height_cm, user.weight_kg, user.age = body.height_cm, body.weight_kg, body.age
    apply_targets(user)
    first_time, user.is_onboarded = not user.is_onboarded, True
    trial = start_trial(user)  # birinchi sozlashda 1 hafta bepul PRO; qayta sozlashda trial_used sabab yoqilmaydi
    credit = await referral.credit_referrer(db, user) if first_time else None
    await db.commit()
    await referral.notify(credit)
    return {"status": "success", "trial_started": trial, "targets": {"kcal": user.target_kcal, "protein_g": user.target_protein_g, "carbs_g": user.target_carbs_g, "fats_g": user.target_fats_g}}
