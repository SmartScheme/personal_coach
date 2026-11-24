import logging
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
from app.services.programs import Slot, day_after, program_for, resolve_slots, slot_count, todays_day
from app.services.progress import BOSS_XP, add_duel_point, boss_done_this_month, boss_target, rank_info
from app.services.retention_engine import notify_gift, update_daily_streak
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
log = logging.getLogger(__name__)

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
async def get_modes(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Har rejimda bugungi rejaning haqiqiy mashq va set soni (ModeSelector tavsifi rejaga mos bo'lsin)."""
    completed = await _completed_count(db, user)
    matrix = TIER_DIFFICULTY_MATRIX[user.athlete_tier]
    modes = {}
    for mode, v in matrix.items():
        plan = await _build_plan(db, user, mode, completed)
        modes[mode.value] = {"total": plan["total_exercises"], "sets": sum(e["working_sets_count"] for e in plan["exercises"]),
                             "reps": v["reps"], "rest": plan["rest_seconds"], "rpe": v["rpe"]}
    return {"tier": user.athlete_tier.value, "modes": modes}


@router.get("/today")
async def get_today_workout(
    mode: DifficultyMode = Query(DifficultyMode.MIDDLE, description="Bugungi tanlangan rejim"),
    day: Optional[int] = Query(None, ge=0, le=6, description="Split kunini o'zi tanlasa (indeks)"),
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
    return await _build_plan(db, user, mode, completed, pick=day)


# 10 daqiqalik uy mashqi: jihozsiz, rasmli mashqlar; zal kuni bo'lmasa ham har kuni qilsa bo'ladigan odat
QUICK_POOL = ["bodyweight_squat", "push_up", "glute_bridge", "plank", "reverse_lunge_bw", "single_leg_rdl_bw", "single_leg_calf_raise"]
QUICK_SIZE = 4


@router.get("/quick")
async def quick_workout(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Tez uy mashqi (hamma uchun ochiq, PRO shart emas): 4 mashq × 3 aylana, 30 s dam. Skanda orqada qolgan mushaklar birinchi."""
    lang = user.lang
    by_id = {e.id: e for e in (await db.execute(select(Exercise).where(Exercise.id.in_(QUICK_POOL)))).scalars().all()}
    profile = user.ai_profile or {}
    focus = list(profile.get("progress_focus") or [])
    safe_spine = profile.get("injury") == "spine"
    pool = [i for i in QUICK_POOL if i in by_id and not (safe_spine and by_id[i].spinal_load == "high")]
    picks = [i for i in pool if by_id[i].primary_muscle in focus][:2]
    picks += [i for i in pool if i not in picks][: QUICK_SIZE - len(picks)]
    items = []
    for ex_id in picks:
        ex = by_id[ex_id]
        item = scale_exercise(
            exercise_dict={"id": ex.id, f"name_{lang}": getattr(ex, f"name_{lang}", ex.name_uz), "is_compound": ex.is_compound},
            tier=user.athlete_tier, mode=DifficultyMode.EASY, working_weight=0, lang=lang,
        ).model_dump()
        reps = "30-40" if ex.id == "plank" else "12-15"  # planka — soniyada
        item.update({
            "working_sets_count": 3, "reps_range": reps, "rest_seconds": 30, "is_dropset_enabled": False,
            "short_badge": f"3 x {reps} | ⏱ 30s", "working_weight": 0, "warmup_sets": [],
            "load_note": {"key": "bodyweight", "value": None}, "primary_muscle": ex.primary_muscle, "name_en": ex.name_en,
            "video_webm_url": ex.video_webm_url, "cues": getattr(ex, f"cues_{lang}", ex.cues_uz), "equipment": ex.equipment,
            "swap_options": [],
        })
        items.append(item)
    names = {"uz": "10 daqiqalik uy mashqi", "ru": "Домашняя тренировка 10 минут", "en": "10-minute home workout"}
    return {
        "status": "success", "quick": True, "athlete_tier": user.athlete_tier.value, "mode_used": DifficultyMode.EASY.value,
        "total_exercises": len(items), "target_rpe": 7, "rest_seconds": 30,
        "program": {"archetype": user.archetype_id, "style": names.get(lang, names["uz"]), "day": names.get(lang, names["uz"]), "finisher": None, "daily_steps": None},
        "strength_set": True, "exercises": items,
    }


@router.get("/preview")
async def preview_next_workout(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Yopiq reja oldida ko'rsatiladigan haqiqiy keyingi mashq (nomlar, set × takror). Ishchi vaznlar faqat PRO'da."""
    plan = await _build_plan(db, user, DifficultyMode.MIDDLE, await _completed_count(db, user))
    return {
        "style": plan["program"]["style"], "day": plan["program"]["day"], "total": plan["total_exercises"],
        "exercises": [{"name": e["exercise_name"], "sets": e["working_sets_count"], "reps": e["reps_range"]} for e in plan["exercises"][:4]],
    }


def _allowed_fn(profile: dict):
    allowed_eq = EQUIPMENT_ALLOWED.get(profile.get("equipment", "full_gym"))
    safe_spine = profile.get("injury") == "spine"
    return lambda e: (allowed_eq is None or e.equipment in allowed_eq) and not (safe_spine and e.spinal_load == "high")


@router.post("/ai-program", dependencies=[Depends(rate_limit("ai_program", 3, 3600))])
async def build_ai_program(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """AI shaxsiy haftalik dastur tuzadi va saqlaydi (PRO). Soatiga 3 marta — AI xarajati cheklangan."""
    from app.db.models import BodyScan
    from app.services import ai_program

    if not pro_active(user):
        raise HTTPException(status_code=402, detail="paywall: PRO required")
    user = await lock_user(db, user)
    profile = dict(user.ai_profile or {})
    allowed, avoid = _allowed_fn(profile), set(profile.get("avoid_exercises") or [])
    pool = [e for e in (await db.execute(select(Exercise))).scalars().all() if allowed(e) and e.id not in avoid]
    scan = (await db.execute(select(BodyScan.lagging_muscles).where(BodyScan.user_id == user.id).order_by(BodyScan.id.desc()).limit(1))).scalar_one_or_none()
    lagging = list(dict.fromkeys(list(scan or []) + list(profile.get("progress_focus") or [])))
    from app.db.models import Archetype

    arch = await db.get(Archetype, user.archetype_id) if user.archetype_id else None
    target = (getattr(arch, "name_en", None) or "athletic") if arch else "athletic"  # anime/ID emas — "Athletic V-taper" kabi nom
    try:
        program = await ai_program.generate(user, pool, lagging, target)
    except Exception:
        log.exception("ai program failed for %s", user.id)
        program = None
    if not program:
        raise HTTPException(status_code=502, detail="AI hozir dastur tuza olmadi. Birozdan keyin qayta urinib ko'ring.")
    profile["ai_program"] = program
    profile.pop("next_day", None)  # yangi dastur birinchi kunidan boshlanadi
    user.ai_profile = profile
    await db.commit()
    return {"status": "ok", "title": program["title"], "why": program["why"], "days": [d["name"] for d in program["days"]]}


async def _build_plan(db: AsyncSession, user: User, mode: DifficultyMode, completed: int, pick: Optional[int] = None) -> dict:
    tier, lang = user.athlete_tier, user.lang
    profile = user.ai_profile or {}
    program = program_for(user.archetype_id, profile)
    day = todays_day(program, completed, profile.get("next_day"), pick)
    matrix = TIER_DIFFICULTY_MATRIX[tier][mode]

    exercises = list((await db.execute(select(Exercise))).scalars().all())
    by_id = {e.id: e for e in exercises}
    allowed = _allowed_fn(profile)

    # Murabbiy shabloni: kun mashqlari belgilangan tartibda; rejim/daraja faqat sonini va setlarni o'zgartiradi
    # Yordamchi mashqlar har 2 to'liq aylanishda almashadi — "doim bir xil" bo'lmasin, asosiy mashq esa progressiya uchun qoladi
    chosen = resolve_slots(day.slots, by_id, allowed, exclude=profile.get("avoid_exercises") or [], rotate=completed // (2 * len(program.days)))
    chosen = chosen[: slot_count(len(chosen), tier.value, mode.value)]
    focus = list(dict.fromkeys(list(profile.get("progress_focus") or []) + list((profile.get("inspiration") or {}).get("focus_muscles") or [])))
    covered = {e.primary_muscle for e, _ in chosen}
    lagging = next((m for m in focus if m not in covered), None)
    if lagging and mode != DifficultyMode.EASY:  # skan/ilhomdan kelgan orqada qolgan mushak uchun qo'shimcha mashq
        extra = sorted((e for e in by_id.values() if e.primary_muscle == lagging and allowed(e) and e.id not in {c.id for c, _ in chosen}),
                       key=lambda e: (e.is_compound, e.id))
        if extra:
            chosen.append((extra[0], Slot((extra[0].id,), 3, "10-15", 60)))
    last_weights = await _last_weights(db, user)

    scaled_list = []
    for ex, slot in chosen:
        scaled = scale_exercise(
            exercise_dict={"id": ex.id, f"name_{lang}": getattr(ex, f"name_{lang}", ex.name_uz), "is_compound": ex.is_compound},
            tier=tier,
            mode=mode,
            working_weight=0,
            lang=lang,
        )
        item = scaled.model_dump()
        sets = max(2, slot.sets - 1) if mode == DifficultyMode.EASY else slot.sets + (1 if mode == DifficultyMode.SURVIVAL and not ex.is_compound else 0)
        rest = program.rest_seconds or slot.rest
        item["working_sets_count"], item["reps_range"], item["rest_seconds"] = sets, slot.reps, rest
        item["is_dropset_enabled"] = matrix["dropset"] and not ex.is_compound  # drop-set faqat izolyatsiyada xavfsiz
        item["short_badge"] = f"{sets} x {slot.reps} | RPE {item['target_rpe']} | ⏱ {rest}s"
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
            "note": next((d.get("note") for d in (profile.get("ai_program") or {}).get("days", []) if d["name"] == day.name), None),
            "ai": bool(profile.get("ai_program")),
            "days": [d.name for d in program.days],
            "day_index": program.days.index(day),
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
    day: Optional[str] = Field(None, max_length=80)  # bajarilgan split kuni — keyingisi shundan hisoblanadi


@router.post("/complete", dependencies=[Depends(rate_limit("complete", 30))])
async def complete_workout(
    body: CompleteWorkout,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mashg'ulotni saqlaydi: kundalik, heatmap charchog'i, streak va XP yangilanadi."""
    user = await lock_user(db, user)
    ids = {e.exercise_id for e in body.exercises}
    quick = ids <= set(QUICK_POOL)  # 10 daqiqalik uy mashqi hamma uchun ochiq — har kunlik odat (qaytib kelish) uchun
    if not quick and not pro_active(user) and await _completed_count(db, user) >= 1:
        raise HTTPException(status_code=402, detail="paywall: PRO required")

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
    nxt = None if quick else day_after(program_for(user.archetype_id, user.ai_profile), body.day)
    if nxt:
        user.ai_profile = {**(user.ai_profile or {}), "next_day": nxt}
    streak = update_daily_streak(user)
    if streak["status"] != "already_active":  # duelda kuniga 1 ball
        await add_duel_point(db, user)

    records = await _new_records(db, user, body)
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
    await notify_gift(user, streak)
    return {"status": "success", "xp_gained": xp_gained, "boss_cleared": boss_cleared, "streak_info": streak, "records": records}


async def _new_records(db: AsyncSession, user: User, body: "CompleteWorkout") -> List[dict]:
    """Shu mashg'ulotda oldingi eng og'ir vazndan oshgan mashqlar (birinchi marta qilingani rekord hisoblanmaydi)."""
    now_max = {}
    for e in body.exercises:
        ws = [st.weight for st in e.working_sets if st.done and st.weight > 0]
        if ws:
            now_max[e.exercise_id] = max(ws)
    if not now_max:
        return []
    # shortcut: barcha o'tgan seanslar o'qiladi — yuzlab seansli foydalanuvchilar ko'paysa, PR'ni alohida ustunda saqlash kerak
    logs = (await db.execute(select(WorkoutSession.exercises_log).where(WorkoutSession.user_id == user.id, WorkoutSession.is_completed.is_(True)))).scalars().all()
    best: dict = {}
    for log in logs:
        for item in log or []:
            if item.get("exercise_id") in now_max:
                for st in item.get("working_sets", []):
                    if st.get("done") and st.get("weight", 0) > best.get(item["exercise_id"], 0):
                        best[item["exercise_id"]] = st["weight"]
    beaten = {k: v for k, v in now_max.items() if best.get(k, 0) > 0 and v > best[k]}
    if not beaten:
        return []
    names = dict((await db.execute(select(Exercise.id, getattr(Exercise, f"name_{user.lang}", Exercise.name_uz)).where(Exercise.id.in_(beaten)))).all())
    return [{"exercise": names.get(k, k), "weight": v, "old": best[k]} for k, v in beaten.items()]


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
