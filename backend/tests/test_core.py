import hashlib
import hmac
import json
import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from urllib.parse import urlencode

import pytest

from app.core.deps import pro_active
from app.core.security import validate_telegram_init_data
from app.db.models import AthleteTier, DifficultyMode
from app.db.seed_data import INITIAL_ARCHETYPES, INITIAL_EXERCISES
from app.db.seed_exercises_extra import EXTRA_ARCHETYPES, EXTRA_EXERCISES
from app.services.heatmap import get_current_recovery_heatmap, log_workout_impact_to_heatmap
from app.services.retention_engine import detect_muscle_decay_alerts, update_daily_streak
from app.services.workout_engine import (
    TIER_DIFFICULTY_MATRIX,
    calculate_swap_exercise_weight,
    generate_warmup_sets,
)

BOT_TOKEN = "123:TEST"


def sign_init_data(fields: dict, token: str = BOT_TOKEN) -> str:
    check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    return urlencode({**fields, "hash": hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()})


# --- Auth (initData HMAC) ---
def test_valid_init_data_is_accepted():
    raw = sign_init_data({"auth_date": str(int(time.time())), "user": json.dumps({"id": 42})})
    assert json.loads(validate_telegram_init_data(raw, BOT_TOKEN)["user"])["id"] == 42


def test_tampered_or_wrong_token_init_data_is_rejected():
    raw = sign_init_data({"auth_date": "1", "user": json.dumps({"id": 42})})
    assert validate_telegram_init_data(raw.replace("42", "43"), BOT_TOKEN) is None
    assert validate_telegram_init_data(raw, "999:OTHER") is None
    assert validate_telegram_init_data("garbage", BOT_TOKEN) is None


def test_pro_expiry():
    now = datetime.now(timezone.utc)
    assert pro_active(SimpleNamespace(is_pro=True, pro_expires_at=now + timedelta(days=1)))
    assert not pro_active(SimpleNamespace(is_pro=True, pro_expires_at=now - timedelta(seconds=1)))
    assert not pro_active(SimpleNamespace(is_pro=False, pro_expires_at=None))


# --- Seed (spetsifikatsiya: 80 mashq, 5 qahramon, swap'lar bazada) ---
def test_seed_has_80_unique_exercises_and_5_heroes():
    ids = [e["id"] for e in INITIAL_EXERCISES + EXTRA_EXERCISES]
    assert len(ids) == len(set(ids)) >= 80
    assert {a["id"] for a in INITIAL_ARCHETYPES + EXTRA_ARCHETYPES} >= {
        "toji_fushiguro", "guts_berserk", "baki_hanma", "cbum_classic", "fight_club",
    }


def test_every_swap_target_exists():
    all_ex = INITIAL_EXERCISES + EXTRA_EXERCISES
    ids = {e["id"] for e in all_ex}
    assert {s["id"] for e in all_ex for s in e["swap_options"]} <= ids


def test_titan_survival_can_be_filled_with_distinct_muscles():
    """workout/today har bir mashqni alohida mushakdan tanlaydi: 4 baza + 6 izolyatsiya yetarlimi."""
    all_ex = INITIAL_EXERCISES + EXTRA_EXERCISES
    m = TIER_DIFFICULTY_MATRIX[AthleteTier.TITAN][DifficultyMode.SURVIVAL]
    assert len({e["primary_muscle"] for e in all_ex if e["is_compound"]}) >= m["compounds"]
    assert len({e["primary_muscle"] for e in all_ex if not e["is_compound"]}) >= m["isolations"]


# --- Titan matritsasi ---
@pytest.mark.parametrize("mode,total", [("easy", 6), ("middle", 7), ("hard", 8), ("survival", 10)])
def test_titan_exercise_counts(mode, total):
    m = TIER_DIFFICULTY_MATRIX[AthleteTier.TITAN][DifficultyMode(mode)]
    assert m["total"] == total == m["compounds"] + m["isolations"]


# --- Razminka va almashtirish ---
def test_warmup_formula():
    w = generate_warmup_sets(True, 100.0)
    assert [(s["weight"], s["reps"]) for s in w] == [(20.0, 15), (55.0, 8), (80.0, 3)]
    assert generate_warmup_sets(False, 100.0) == []


def test_barbell_to_dumbbell_swap():
    assert calculate_swap_exercise_weight(100, "barbell", "dumbbell") == 37.5


# --- Heatmap (0-40 qizil, 41-80 sariq, 81-100 yashil) ---
def _state(fatigue: float, hours_ago: float = 0.0) -> dict:
    ts = (datetime.now(timezone.utc) - timedelta(hours=hours_ago)).isoformat()
    return {"chest": {"fatigue": fatigue, "updated_at": ts}}


@pytest.mark.parametrize(
    "fatigue,color",
    [(100, "red"), (60, "red"), (59, "yellow"), (20, "yellow"), (19, "green")],  # tiklanish 0, 40, 41, 80, 81
)
def test_heatmap_thresholds(fatigue, color):
    # recovery_pct = 100 - fatigue
    assert get_current_recovery_heatmap(_state(fatigue))["chest"]["status_color"] == color


def test_heatmap_recovers_over_time_and_untrained_is_green():
    assert get_current_recovery_heatmap(_state(100, hours_ago=72))["chest"]["recovery_pct"] == 100
    assert get_current_recovery_heatmap({})["quads"]["status_color"] == "green"


def test_workout_impact_accumulates_and_caps():
    state = log_workout_impact_to_heatmap({}, "chest", 10, 4)
    state = log_workout_impact_to_heatmap(state, "chest", 10, 4)
    assert state["chest"]["fatigue"] == 100.0


# --- Retention ---
def _user(**kw):
    base = dict(current_streak_days=0, longest_streak_days=0, streak_last_date=None,
                streak_freezes_left=2, last_muscle_train_dates={}, ai_profile={}, pro_expires_at=None, timezone=None)
    return SimpleNamespace(**{**base, **kw})


def test_streak_start_continue_freeze_reset():
    u = _user()
    assert update_daily_streak(u)["status"] == "started"
    assert update_daily_streak(u)["status"] == "already_active"

    now = datetime.now(timezone.utc)
    u.streak_last_date = now - timedelta(days=1)
    assert update_daily_streak(u)["status"] == "incremented"

    u.streak_last_date = now - timedelta(days=2)
    assert update_daily_streak(u)["status"] == "freeze_saved" and u.streak_freezes_left == 1

    u.streak_last_date, u.streak_freezes_left = now - timedelta(days=5), 0
    assert update_daily_streak(u)["status"] == "reset" and u.current_streak_days == 1


def test_muscle_decay_alert_after_5_days():
    old = (datetime.now(timezone.utc) - timedelta(days=6)).isoformat()
    fresh = datetime.now(timezone.utc).isoformat()
    alerts = detect_muscle_decay_alerts(_user(last_muscle_train_dates={"chest": old, "lats": fresh}))
    assert len(alerts) == 1 and "6 kun" in alerts[0]


# --- RPG daraja ---
def test_rank_thresholds():
    from app.services.progress import rank_info

    assert rank_info(0)["rank"] == "Novice" and rank_info(0)["next_rank_xp"] == 100
    assert rank_info(100)["rank"] == "Warrior"
    assert rank_info(1500)["rank"] == "Titan"
    assert rank_info(99999) == {"rank": "Legend", "xp": 99999, "next_rank": None, "next_rank_xp": None}


# --- Onboarding ---
def test_targets_math():
    from app.services.nutrition_targets import compute_targets

    t = compute_targets("male", 180, 85, 25, "recomp")
    # BMR 1855 -> TDEE 2875 * 0.95 = 2731 -> 2730 kkal; oqsil 2.0 g/kg
    assert t["target_kcal"] == 2730 and t["target_protein_g"] == 170
    assert abs(t["target_protein_g"] * 4 + t["target_carbs_g"] * 4 + t["target_fats_g"] * 9 - t["target_kcal"]) < 25
    cut = compute_targets("female", 165, 70, 30, "fat_loss")
    assert cut["target_kcal"] < compute_targets("female", 165, 70, 30, "muscle_gain")["target_kcal"]


def test_parse_stats():
    from app.bot.handlers.onboarding import parse_stats

    assert parse_stats("180 85 25") == (180.0, 85.0, 25)
    assert parse_stats("bo'y 181,5 vazn 82.5 yosh 30") == (181.5, 82.5, 30)
    assert parse_stats("180 85") is None
    assert parse_stats("80 85 25") is None  # bo'y juda kichik
    assert parse_stats("180 5 25") is None  # vazn juda kichik


# --- Avatar ---
def test_avatar_levels():
    from app.services.progress import avatar_for

    assert avatar_for(0, 0, None)["level"] == 1
    assert avatar_for(14, 100, 0)["level"] == 5
    mid = avatar_for(7, 50, 2)
    assert 2 <= mid["level"] <= 4
    assert avatar_for(14, 100, 10)["level"] < avatar_for(14, 100, 0)["level"]  # mashqni qoldirsa so'liydi


# --- Mahalliy KBJU (AI'siz) ---
def test_local_food_uzbek_benchmarks():
    from app.services.local_food import local_food_result, parse_meal

    plov = local_food_result("1 osh", "uz")
    assert (plov.calories, plov.protein_g) == (820, 24)
    two = local_food_result("2 ta somsa", "uz")
    assert two.calories == 840 and two.protein_g == 28
    grams = local_food_result("200g tovuq va yasmiq sho'rva", "uz")
    assert grams.protein_g == round(46 * 200 / 150 + 14, 1)
    assert local_food_result("bugun havo yaxshi", "uz") is None
    assert local_food_result("osh 9999 ta", "uz").calories == 820 * 20  # yuqori chegara


def test_local_food_flags_unknown_items():
    from app.services.local_food import local_food_result, parse_meal

    partial = local_food_result("15 dona chuchvara va qatiq", "uz")
    assert partial and "chuchvara" in partial.coach_nutrition_tip
    assert local_food_result("15 dona chuchvara va qatiq", "uz", strict=True) is None  # AI ga o'tadi
    assert local_food_result("2 ta somsa va qatiq", "uz", strict=True) is not None


def test_localized_streak_and_decay():
    from app.services.retention_engine import streak_message

    assert "серия" in streak_message({"status": "started", "streak": 1}, "ru").lower()
    assert "5 days in a row" in streak_message({"status": "incremented", "streak": 5}, "en")
    old = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    alerts = detect_muscle_decay_alerts(_user(last_muscle_train_dates={"chest": old}), "en")
    assert len(alerts) == 1 and "7 days" in alerts[0]


# --- Review tuzatishlari ---
def test_local_food_word_boundaries_and_decimal_comma():
    from app.services.local_food import parse_meal

    assert [n for n in parse_meal("nonushta 2 tuxum")["names"]] == ["Tuxum ×2"]  # 'non' nonushta ichida emas
    m = parse_meal("1,5 ta non")
    assert m["names"] == ["Non ×1.5"]
    assert parse_meal("Toshkent shahri") is None  # 'osh' Toshkent ichida emas


def test_boss_target_per_tier():
    from app.db.models import AthleteTier
    from app.services.progress import boss_target

    for tier, n in ((AthleteTier.ROOKIE, 7), (AthleteTier.WARRIOR, 8), (AthleteTier.TITAN, 10)):
        assert boss_target(SimpleNamespace(athlete_tier=tier)) == n


def test_meal_names_show_grams_and_tip_matches():
    from app.services.local_food import local_food_result, parse_meal

    m = parse_meal("200g tovuq va 150g guruch")
    assert m["names"] == ["Tovuq ko'kragi 200 g", "Guruch (pishgan) 150 g"] and m["all_grams"] is True
    assert "grammlar bo'yicha" in local_food_result("200g tovuq", "uz").coach_nutrition_tip
    assert "gramm yozing" in local_food_result("2 ta tuxum", "uz").coach_nutrition_tip


def test_more_exercises_are_valid_unique_and_have_images():
    from pathlib import Path

    from app.db.seed_exercises_more import MORE_EXERCISES
    from app.services.programs import ALL_MUSCLES

    every = INITIAL_EXERCISES + EXTRA_EXERCISES + MORE_EXERCISES
    ids = [e["id"] for e in every]
    assert len(ids) == len(set(ids)) >= 170
    names = [e["name_en"].lower() for e in every]
    assert len(names) == len(set(names))  # bir mashq ikki xil id bilan kirmasin
    img = Path(__file__).resolve().parents[2] / "webapp" / "public" / "exercises"
    for e in MORE_EXERCISES:
        assert e["primary_muscle"] in ALL_MUSCLES and set(e["secondary_muscles"]) <= set(ALL_MUSCLES), e["id"]
        assert e["equipment"] in {"barbell", "dumbbell", "cable", "machine", "bodyweight"} and e["spinal_load"] in {"low", "medium", "high"}
        assert all(len(e[f"cues_{l}"]) == 3 for l in ("uz", "ru", "en")) and e["name_uz"] and e["name_ru"]
        assert (img / e["id"] / "0.jpg").exists() and (img / e["id"] / "1.jpg").exists(), e["id"]
