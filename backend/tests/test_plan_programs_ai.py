"""Professional dastur shablonlari, reja o'zgartirish, skan foizi, ovqat yig'indisi va yorliq o'qish — AI'siz sof mantiq."""
from types import SimpleNamespace as N

import pytest

from app.db.models import AthleteTier
from app.db.seed_data import INITIAL_EXERCISES
from app.db.seed_exercises_extra import EXTRA_EXERCISES
from app.services.ai_vision import BodyScanResult, FoodItem, FoodNutritionResult, _sanitize_scan, _sum_items, hero_match
from app.services.barcode import LabelRead, _per100, _variants, label_to_per100
from app.services.plan import PlanChange, apply_plan_change
from app.services.programs import DEFAULT_PROGRAM, PROGRAMS, SPLITS, Program, program_for, resolve_slots, slot_count

ALL = [*PROGRAMS.values(), DEFAULT_PROGRAM, *(Program(style=st, days=d) for st, d in SPLITS.values())]

BY_ID = {}
for e in INITIAL_EXERCISES + EXTRA_EXERCISES:
    BY_ID.setdefault(e["id"], N(**{k: e[k] for k in ("id", "primary_muscle", "equipment", "is_compound", "spinal_load")}))


def test_every_template_id_exists_in_library():
    for p in ALL:
        for d in p.days:
            for s in d.slots:
                assert all(i in BY_ID for i in s.ids), (d.name, s.ids)


def test_strength_day_is_the_professional_order():
    names = [e.id for e, _ in resolve_slots(DEFAULT_PROGRAM.days[0].slots, BY_ID, lambda e: True)]
    assert names[:5] == ["barbell_squat", "flat_barbell_bench", "weighted_pull_up", "romanian_deadlift", "overhead_press_barbell"]


@pytest.mark.parametrize("allowed", [
    lambda e: e.equipment in {"dumbbell", "bodyweight"},
    lambda e: e.equipment == "bodyweight",
    lambda e: e.spinal_load != "high",
])
def test_filters_substitute_without_duplicates_or_forbidden(allowed):
    for p in ALL:
        for d in p.days:
            chosen = resolve_slots(d.slots, BY_ID, allowed)
            ids = [e.id for e, _ in chosen]
            assert len(ids) == len(set(ids))
            assert all(allowed(e) for e, _ in chosen)
            assert len(chosen) >= 4


def test_excluded_exercise_is_replaced_for_same_muscle():
    chosen = resolve_slots(DEFAULT_PROGRAM.days[1].slots, BY_ID, lambda e: True, exclude=["barbell_row"])
    ids = [e.id for e, _ in chosen]
    assert "barbell_row" not in ids and "chest_supported_row" in ids


def test_slot_count_by_mode_and_tier():
    assert slot_count(12, "titan", "hard") == 12
    assert slot_count(12, "rookie", "hard") == 5
    assert slot_count(9, "warrior", "easy") == 5
    assert slot_count(5, "titan", "easy") == 4  # kamida 4 ta


def _user(**kw):
    return N(ai_profile=kw.pop("profile", {}), athlete_tier=AthleteTier.ROOKIE, weight_kg=80.0, height_cm=180.0, age=25,
             archetype_id=None, target_kcal=0, target_protein_g=0, target_carbs_g=0, target_fats_g=0, **kw)


def test_plan_change_validates_and_recomputes_targets():
    u = _user(profile={"goal": "recomp"})
    changed = apply_plan_change(u, PlanChange(goal="fat_loss", tier="titan", equipment="spaceship", schedule_days=[4, 0, 9],
                                              avoid_exercise_ids=["barbell_row", "made_up"]), BY_ID)
    assert set(changed) == {"goal", "tier", "schedule", "exercises"}
    assert u.ai_profile["schedule"] == [0, 4] and u.ai_profile["avoid_exercises"] == ["barbell_row"]
    assert "equipment" not in u.ai_profile and u.athlete_tier == AthleteTier.TITAN and u.target_kcal > 0
    assert apply_plan_change(u, PlanChange(restore_exercise_ids=["barbell_row"]), BY_ID) == ["exercises"]
    assert u.ai_profile["avoid_exercises"] == []
    assert apply_plan_change(u, PlanChange(), BY_ID) == []


def _scan(lo, hi, muscularity=5):
    return BodyScanResult(body_visible=True, visual_evidence="x", muscularity=muscularity, estimated_bf_min=lo, estimated_bf_max=hi,
                          somatotype="Athletic Base", strong_muscles=["chest", "wings"], lagging_muscles=["lats", "chest"], posture_issues=[],
                          hero_match_score=50, gap_analysis="", coach_diagnosis_message="", first_coach_question="")


def test_hero_match_depends_on_the_photo_not_a_constant():
    lean = _sanitize_scan(_scan(10, 12, 7), target_bf=11, need=7)
    soft = _sanitize_scan(_scan(26, 30, 3), target_bf=11, need=7)
    assert lean.hero_match_score > 90 and soft.hero_match_score < 30
    assert hero_match(15, 5, 11, 9) != hero_match(20, 5, 11, 9)


def test_scan_sanitizer_orders_widens_and_filters():
    s = _sanitize_scan(_scan(18, 17.8), target_bf=None, need=7)
    assert s.estimated_bf_min < s.estimated_bf_max and s.estimated_bf_max - s.estimated_bf_min >= 1.5
    assert s.strong_muscles == ["chest"] and s.lagging_muscles == ["lats"]


def test_food_totals_are_the_sum_of_items_and_match_macros():
    r = FoodNutritionResult(items=[FoodItem(name="rice", grams=200, kcal=260, protein_g=5, carbs_g=57, fats_g=0.6),
                                   FoodItem(name="chicken", grams=150, kcal=248, protein_g=46, carbs_g=0, fats_g=5.4)],
                            dish_name="x", estimated_weight_g=1, calories=9999, protein_g=0, carbs_g=0, fats_g=0, coach_nutrition_tip="")
    r = _sum_items(r)
    assert (r.estimated_weight_g, r.calories, r.protein_g) == (350, 508, 51)
    bad = _sum_items(FoodNutritionResult(dish_name="x", estimated_weight_g=100, calories=2000, protein_g=10, carbs_g=10, fats_g=10, coach_nutrition_tip=""))
    assert bad.calories == 170  # makrolarga mos kelmagan jami tuzatiladi


def test_label_per_serving_scaled_to_100g_and_impossible_rejected():
    per = label_to_per100(LabelRead(is_label=True, name="bar", basis_grams=40, kcal=180, protein_g=8, carbs_g=20, fats_g=7))
    assert per == {"kcal": 450, "protein_g": 20.0, "carbs_g": 50.0, "fats_g": 17.5}
    with pytest.raises(ValueError):
        label_to_per100(LabelRead(is_label=True, name="x", basis_grams=10, kcal=180, protein_g=8, carbs_g=20, fats_g=7))
    with pytest.raises(ValueError):
        label_to_per100(LabelRead(is_label=False, name="x", basis_grams=100, kcal=1, protein_g=0, carbs_g=0, fats_g=0))


def test_barcode_variants_and_kj_energy():
    assert _variants("012345678905") == ["012345678905", "0012345678905"]
    assert _variants("0012345678905") == ["0012345678905", "012345678905"]
    assert _per100({"energy-kj_100g": 418.4, "proteins_100g": 3})["kcal"] == 100
    assert _per100({}) is None


@pytest.mark.parametrize("text,expected", [
    ("🟢 Пополнение\n➕ 69 037.00 UZS\n💳 HUMOCARD *1234\n🕓 10.11.26 14:02", [69037]),
    ("Popolnenie: 69037,00 UZS karta ****1234 balans 1 250 000,00 UZS", [69037, 1250000]),
    ("Kartangizga 69 037 so'm tushdi", [69037]),
    ("Списание 69 037.00 UZS, покупка в магазине", []),  # chiqim — hisoblanmaydi
    ("Kod: 123456", []),  # valyuta yo'q — summa emas
])
def test_card_notification_parser(text, expected):
    from app.services.card_pay import parse_credit_amounts

    assert parse_credit_amounts(text) == expected


def test_split_choice_and_auto_split_by_training_days():
    assert [d.name for d in program_for("toji_fushiguro", {"split": "bro"}).days][:2] == ["Ko'krak + triceps", "Orqa + biceps"]
    assert len(program_for("toji_fushiguro", {"schedule": [0, 1, 3, 4]}).days) == 4  # 4 kun -> yuqori/pastki
    assert len(program_for(None, {"schedule": [0, 1, 2, 3, 4]}).days) == 3 and "Push" in program_for(None, {"schedule": [0, 1, 2, 3, 4]}).days[0].name
    assert program_for("toji_fushiguro", {"schedule": [0, 2, 4]}) is PROGRAMS["toji_fushiguro"]  # 3 kun — butun tana
    assert program_for("toji_fushiguro", {"split": "full_body", "schedule": [0, 1, 2, 3, 4]}) is PROGRAMS["toji_fushiguro"]
    assert program_for("fight_club", {"schedule": [0, 1, 2, 3]}) is PROGRAMS["fight_club"]  # o'z dasturi bor maqsad tegilmaydi
    assert program_for("fight_club", {"split": "ppl"}).finisher == PROGRAMS["fight_club"].finisher


def test_rotation_keeps_main_lift_and_changes_accessories():
    day = SPLITS["ppl"][1][0].slots
    a = [e.id for e, _ in resolve_slots(day, BY_ID, lambda e: True, rotate=0)]
    b = [e.id for e, _ in resolve_slots(day, BY_ID, lambda e: True, rotate=1)]
    assert a[0] == b[0] and a[1:] != b[1:] and len(set(b)) == len(b)


def test_coach_can_set_split():
    user = N(ai_profile={}, athlete_tier=AthleteTier.WARRIOR, weight_kg=80)
    assert apply_plan_change(user, PlanChange(split="bro"), []) == ["split"]
    assert user.ai_profile["split"] == "bro"
    assert apply_plan_change(user, PlanChange(split="nonsense"), []) == []
