from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user, lock_user, pro_active
from app.core.ratelimit import rate_limit
from app.db.models import DifficultyMode, Exercise, User, WorkoutSession
from app.services.heatmap import get_current_recovery_heatmap, log_workout_impact_to_heatmap
from app.services.programs import program_for, todays_day
from app.services.progress import BOSS_XP, add_duel_point, boss_done_this_month, boss_target, rank_info
from app.services.retention_engine import update_daily_streak
from app.services.workout_engine import (
    TIER_DIFFICULTY_MATRIX,
    calculate_swap_exercise_weight,
    generate_warmup_sets,
    scale_exercise,
)
from app.services.loads import working_weight
from app.services.ai_vision import form_check_ai
from app.api.v1.nutrition import read_image_upload

router = APIRouter()

XP_PER_WORKOUT = 50
# Onboarding "equipment" javobi => ruxsat etilgan uskunalar (None = hammasi)
EQUIPMENT_ALLOWED = {
    "full_gym": None,
    "dumbbells_only": {"dumbbell", "bodyweight"},
    "home_calisthenics": {"bodyweight"},
}


async def _completed_count(db: AsyncSession, user: User) -> int:
    stmt = select(func.count()).select_from(WorkoutSession).where(
        WorkoutSession.user_id == user.id, WorkoutSession.is_completed.is_(True)
    )
    return (await db.execute(stmt)).scalar_one()


async def _last_weights(db: AsyncSession, user: User) -> dict:
    """Har bir mashqning eng oxirgi bajarilishi: ishchi vazn va hamma setlar bajarilganmi (progressiv yuklama uchun)."""
    stmt = (
        select(WorkoutSession.exercises_log)
        .where(WorkoutSession.user_id == user.id, WorkoutSession.is_completed.is_(True))
        .order_by(WorkoutSession.created_at.desc())
        .limit(10)
    )
    last: dict = {}
    for (log,) in (await db.execute(stmt)).all():
        for item in log or []:
            sets = item.get("working_sets", [])
            done = [s["weight"] for s in sets if s.get("done")]
            if done and item["exercise_id"] not in last:
                last[item["exercise_id"]] = {"weight": max(done), "all_done": len(done) == len(sets)}
    return last


@router.get("/modes")
async def get_modes(user: User = Depends(get_current_user)):
    """Foydalanuvchi darajasi (Rookie/Warrior/Titan) uchun 4 rejimning haqiqiy mashq/set soni."""
    matrix = TIER_DIFFICULTY_MATRIX[user.athlete_tier]
    return {
        "tier": user.athlete_tier.value,
        "modes": {
            mode.value: {"total": v["total"], "sets": v["total"] * v["working_sets"], "reps": v["reps"], "rest": v["rest"], "rpe": v["rpe"]}
            for mode, v in matrix.items()
        },
    }


@router.get("/today")
async def get_today_workout(
    mode: DifficultyMode = Query(DifficultyMode.MIDDLE, description="Bugungi tanlangan rejim"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Bugungi mashg'ulot (Titan standarti): Easy 6 / Middle 7 / Hard 8 / Survival 10 ta mashq.
    Eng yaxshi tiklangan mushaklar tanlanadi. FREE foydalanuvchiga faqat 1-kun ochiq.
    """
    completed = await _completed_count(db, user)
    if not pro_active(user) and completed >= 1:
        raise HTTPException(status_code=402, detail="paywall: PRO required")

    tier, lang = user.athlete_tier, user.lang
    program = program_for(user.archetype_id)
    day = todays_day(program, completed) if program else None
    matrix = TIER_DIFFICULTY_MATRIX[tier][mode]
    recovery = get_current_recovery_heatmap(user.muscle_fatigue_state or {})

    exercises = list((await db.execute(select(Exercise))).scalars().all())
    by_id = {e.id: e for e in exercises}
    profile = user.ai_profile or {}
    allowed_eq = EQUIPMENT_ALLOWED.get(profile.get("equipment", "full_gym"))
    safe_spine = profile.get("injury") == "spine"
    focus = set((profile.get("inspiration") or {}).get("focus_muscles") or []) | set(profile.get("progress_focus") or [])
    exercises = [
        e for e in exercises
        if (allowed_eq is None or e.equipment in allowed_eq) and not (safe_spine and e.spinal_load == "high")
    ]
    def sort_key(e: Exercise):
        return (
            0 if day and e.primary_muscle in day.muscles else 1,  # qahramon dasturining bugungi kuni mushaklari birinchi
            0 if e.primary_muscle in focus else 1,  # ilhom maqsadidan olingan urg'u mushaklari
            0 if program and e.id in program.boost_ids else 1,
            0 if program and e.equipment in program.prefer_equipment else 1,
            -recovery.get(e.primary_muscle, {"recovery_pct": 100})["recovery_pct"],
        )

    exercises.sort(key=sort_key)

    def pick(is_compound: bool, n: int) -> List[Exercise]:
        chosen, seen = [], set()
        pool = [e for e in exercises if day and e.primary_muscle in day.muscles]
        if sum(1 for e in pool if e.is_compound == is_compound) < n:
            pool = exercises  # kun mushaklari yetmasa (jihoz/jarohat filtri) umumiy ro'yxat
        for ex in pool:
            if ex.is_compound == is_compound and ex.primary_muscle not in seen:
                chosen.append(ex)
                seen.add(ex.primary_muscle)
            if len(chosen) == n:
                break
        # Yetarli turli mushak bo'lmasa (filtr/jihoz), qolganlarni shu turdagi boshqa mashqlar bilan to'ldiramiz
        for ex in pool:
            if len(chosen) >= n:
                break
            if ex.is_compound == is_compound and ex not in chosen:
                chosen.append(ex)
        return chosen

    selected = pick(True, matrix["compounds"]) + pick(False, matrix["isolations"])
    last_weights = await _last_weights(db, user)

    scaled_list = []
    for ex in selected:
        scaled = scale_exercise(
            exercise_dict={"id": ex.id, f"name_{lang}": getattr(ex, f"name_{lang}", ex.name_uz), "is_compound": ex.is_compound},
            tier=tier,
            mode=mode,
            working_weight=0,
            lang=lang,
        )
        item = scaled.model_dump()
        if program:  # qahramon dasturining set/rep/dam qoidalari
            if (ex.is_compound and program.compound_sets) or program.force_reps or (ex.is_compound and program.compound_reps):
                sets = program.compound_sets if (ex.is_compound and program.compound_sets) else item["working_sets_count"]
                reps = program.force_reps or (program.compound_reps if ex.is_compound and program.compound_reps else item["reps_range"])
                item["working_sets_count"], item["reps_range"] = sets, reps
            if program.rest_seconds:
                item["rest_seconds"] = program.rest_seconds
            item["short_badge"] = f"{item['working_sets_count']} x {item['reps_range']} | RPE {item['target_rpe']} | ⏱ {item['rest_seconds']}s"
        weight, note_key, note_val = working_weight(
            ex.id, ex.equipment, ex.is_compound, item["reps_range"], user.weight_kg, profile.get("strength"), last_weights.get(ex.id)
        )
        item["working_weight"] = weight
        item["warmup_sets"] = generate_warmup_sets(ex.is_compound, weight)
        item["load_note"] = {"key": note_key, "value": note_val}
        item["primary_muscle"] = ex.primary_muscle
        item["name_en"] = ex.name_en  # YouTube'da texnika videosini qidirish uchun
        item["video_webm_url"] = ex.video_webm_url
        item["cues"] = getattr(ex, f"cues_{lang}", ex.cues_uz)
        item["equipment"] = ex.equipment
        item["swap_options"] = [  # 1-Tap almashtirish: nom, uskuna, mushak va ko'rsatmalar bilan
            {
                "primary_muscle": by_id[opt["id"]].primary_muscle,
                "cues": getattr(by_id[opt["id"]], f"cues_{lang}", by_id[opt["id"]].cues_uz),
                "id": opt["id"],
                "name": getattr(by_id[opt["id"]], f"name_{lang}"),
                "equipment": by_id[opt["id"]].equipment,
                "weight_ratio": opt["weight_ratio"],
            }
            for opt in ex.swap_options
            if opt["id"] in by_id
        ]
        scaled_list.append(item)

    if matrix["superset"] or (program and program.all_superset):  # Survival / aylanma: ketma-ket juftliklar superset
        for i in range(0, len(scaled_list) - 1, 2):
            scaled_list[i]["superset_partner_id"] = scaled_list[i + 1]["exercise_id"]
            scaled_list[i + 1]["superset_partner_id"] = scaled_list[i]["exercise_id"]

    return {
        "status": "success",
        "athlete_tier": tier.value,
        "mode_used": mode.value,
        "total_exercises": len(scaled_list),
        "target_rpe": matrix["rpe"],
        "rest_seconds": (program.rest_seconds if program and program.rest_seconds else matrix["rest"]),
        "program": {
            "archetype": user.archetype_id,
            "style": program.style,
            "day": day.name,
            "finisher": program.finisher,
            "daily_steps": program.daily_steps,
        }
        if program
        else None,
        "strength_set": bool(profile.get("strength")),
        "exercises": scaled_list,
    }


class SetLog(BaseModel):
    weight: float = Field(ge=0, le=1000)
    reps: int = Field(ge=0, le=200)
    rpe: float = Field(8.0, ge=1, le=10)
    is_dropset: bool = False
    done: bool = True


class WarmupLog(BaseModel):
    weight: float = Field(ge=0, le=1000)
    reps: int = Field(ge=0, le=200)


class ExerciseLog(BaseModel):
    exercise_id: str = Field(max_length=64)
    warmup_sets: List[WarmupLog] = Field(default_factory=list, max_length=10)
    working_sets: List[SetLog] = Field(max_length=15)


class CompleteWorkout(BaseModel):
    mode: DifficultyMode
    duration_minutes: Optional[int] = Field(None, ge=1, le=600)
    exercises: List[ExerciseLog] = Field(min_length=1, max_length=15)


@router.post("/complete", dependencies=[Depends(rate_limit("complete", 30))])
async def complete_workout(
    body: CompleteWorkout,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mashg'ulotni saqlaydi: kundalik, heatmap charchog'i, streak va XP yangilanadi."""
    user = await lock_user(db, user)
    if not pro_active(user) and await _completed_count(db, user) >= 1:
        raise HTTPException(status_code=402, detail="paywall: PRO required")

    ids = {e.exercise_id for e in body.exercises}
    muscles = dict((await db.execute(select(Exercise.id, Exercise.primary_muscle).where(Exercise.id.in_(ids)))).all())
    if len(muscles) != len(ids):
        raise HTTPException(status_code=422, detail="Unknown exercise_id")

    state = dict(user.muscle_fatigue_state or {})
    last_dates = dict(user.last_muscle_train_dates or {})
    now_iso = datetime.now(timezone.utc).isoformat()
    for e in body.exercises:
        done = [s for s in e.working_sets if s.done]
        if not done:
            continue
        muscle = muscles[e.exercise_id]
        state = log_workout_impact_to_heatmap(state, muscle, sum(s.rpe for s in done) / len(done), len(done))
        last_dates[muscle] = now_iso

    user.muscle_fatigue_state = state  # JSONB: yangi dict biriktiriladi, aks holda o'zgarish saqlanmaydi
    user.last_muscle_train_dates = last_dates
    done_exercises = len({e.exercise_id for e in body.exercises if any(s.done for s in e.working_sets)})
    if done_exercises == 0:
        raise HTTPException(status_code=422, detail="Mark at least one set as done")
    boss_cleared = (
        body.mode == DifficultyMode.SURVIVAL
        and done_exercises >= boss_target(user)
        and not await boss_done_this_month(db, user)
    )
    xp_gained = XP_PER_WORKOUT + (BOSS_XP if boss_cleared else 0)
    user.xp_points += xp_gained
    user.rpg_rank = rank_info(user.xp_points)["rank"]
    streak = update_daily_streak(user)
    if streak["status"] != "already_active":  # duelda kuniga 1 ball
        await add_duel_point(db, user)

    db.add(
        WorkoutSession(
            user_id=user.id,
            mode_used=body.mode,
            total_exercises=done_exercises,
            is_completed=True,
            duration_minutes=body.duration_minutes,
            exercises_log=[e.model_dump() for e in body.exercises],
        )
    )
    return {"status": "success", "xp_gained": xp_gained, "boss_cleared": boss_cleared, "streak_info": streak}


@router.get("/heatmap")
async def get_user_heatmap(user: User = Depends(get_current_user)):
    """Mushaklar tiklanish holati (0-100% Yashil/Sariq/Qizil)"""
    return {
        "status": "success",
        "streak_days": user.current_streak_days,
        "heatmap": get_current_recovery_heatmap(user.muscle_fatigue_state or {}),
    }


@router.post("/swap")
async def swap_exercise(
    current_weight: float = Query(..., gt=0, le=1000),
    current_eq: str = Query(...),
    target_eq: str = Query(...),
    ratio: float = Query(1.0, gt=0, le=5),
    user: User = Depends(get_current_user),
):
    """1-Tap Trenajor almashtirgich (Crowd Swap vazn konvertori)"""
    return {
        "status": "success",
        "recommended_weight_kg": calculate_swap_exercise_weight(
            current_weight=current_weight,
            current_equipment=current_eq,
            target_equipment=target_eq,
            weight_ratio=ratio,
        ),
    }


@router.post("/form-check", dependencies=[Depends(rate_limit("form_check", 6))])
async def form_check(
    exercise_id: str = Form(..., max_length=64),
    frames: List[UploadFile] = File(..., description="1 set videosidan 3-8 ta kadr (vaqt tartibida)"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Texnika tekshiruvi: kadrlar faqat RAM'da tahlil qilinadi va darhol o'chiriladi."""
    if not 1 <= len(frames) <= 8:
        raise HTTPException(status_code=422, detail="Send 1-8 frames")
    ex = await db.get(Exercise, exercise_id)
    if not ex:
        raise HTTPException(status_code=404, detail="Unknown exercise")
    images = [await read_image_upload(f) for f in frames]
    try:
        result = await form_check_ai(getattr(ex, f"name_{user.lang}", ex.name_uz), getattr(ex, f"cues_{user.lang}", ex.cues_uz), images, user.lang)
    except Exception:
        raise HTTPException(status_code=503, detail="AI vaqtincha ishlamayapti. Birozdan keyin qayta urinib ko'ring.")
    finally:
        for im in images:
            im.close()
    return {"status": "success", "result": result.model_dump()}


@router.get("/history")
async def strength_history(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Kuch o'sishi: har bir mashq bo'yicha mashg'ulotdagi eng og'ir bajarilgan set (vaqt bo'yicha)."""
    rows = (
        await db.execute(
            select(WorkoutSession.created_at, WorkoutSession.exercises_log)
            .where(WorkoutSession.user_id == user.id, WorkoutSession.is_completed.is_(True))
            .order_by(WorkoutSession.created_at)
            .limit(200)
        )
    ).all()
    series: dict = {}
    for created, log in rows:
        for item in log or []:
            done = [s for s in item.get("working_sets", []) if s.get("done") and s.get("weight", 0) > 0]
            if not done:
                continue
            top = max(done, key=lambda s: (s["weight"], s.get("reps", 0)))
            series.setdefault(item["exercise_id"], []).append(
                {"date": created.date().isoformat(), "weight": top["weight"], "reps": top.get("reps", 0), "e1rm": round(top["weight"] * (1 + top.get("reps", 0) / 30), 1)}
            )
    names = {e.id: getattr(e, f"name_{user.lang}", e.name_uz) for e in (await db.execute(select(Exercise).where(Exercise.id.in_(list(series))))).scalars()} if series else {}
    out = [
        {"exercise_id": k, "name": names.get(k, k), "points": v[-30:], "change": round(v[-1]["weight"] - v[0]["weight"], 1)}
        for k, v in series.items()
    ]
    out.sort(key=lambda x: (-len(x["points"]), -x["change"]))  # eng ko'p bajarilganlar birinchi
    return {"status": "success", "exercises": out}
