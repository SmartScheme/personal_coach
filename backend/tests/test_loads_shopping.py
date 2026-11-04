from app.services.loads import working_weight
from app.services.shopping import FOODS, weekly_plan


def test_new_lifter_gets_light_bar_and_bodyweight_moves():
    w, key, _ = working_weight("flat_barbell_bench", "barbell", True, "8-12", 70, {"experience": "new"}, None)
    assert 20 <= w <= 35 and key == "estimated"
    assert working_weight("weighted_pull_up", "bodyweight", True, "8-12", 70, None, None)[:2] == (0.0, "bodyweight")


def test_record_drives_weight_and_rep_range():
    heavy = working_weight("flat_barbell_bench", "barbell", True, "5", 80, {"records": {"flat_barbell_bench": 80}}, None)[0]
    light = working_weight("flat_barbell_bench", "barbell", True, "12-15", 80, {"records": {"flat_barbell_bench": 80}}, None)[0]
    assert heavy > 80 > light


def test_progressive_overload_only_when_all_sets_done():
    up = working_weight("x", "barbell", True, "8", 80, None, {"weight": 60, "all_done": True})
    keep = working_weight("x", "barbell", True, "8", 80, None, {"weight": 60, "all_done": False})
    assert up[0] == 62.5 and up[1] == "overload_up"
    assert keep[0] == 60 and keep[1] == "overload_keep"
    assert working_weight("x", "dumbbell", True, "8", 80, None, {"weight": 20, "all_done": True})[0] == 22


def test_weekly_plan_covers_protein_without_big_overbuy():
    for targets, region in [
        ({"kcal": 3250, "protein_g": 209, "carbs_g": 401, "fats_g": 90}, "GLOBAL"),
        ({"kcal": 2168, "protein_g": 170, "carbs_g": 172, "fats_g": 70}, "UZ"),
    ]:
        plan = weekly_plan(targets, region)
        ratio = plan["covered"]["protein_g"] / plan["week_targets"]["protein_g"]
        kcal_ratio = plan["covered"]["kcal"] / plan["week_targets"]["kcal"]
        assert 0.95 <= ratio <= 1.25 and 0.9 <= kcal_ratio <= 1.25
        assert all(i["id"] in FOODS and i["qty"] > 0 for i in plan["items"])
    assert any(i["id"] == "tvorog" for i in weekly_plan({"kcal": 2000, "protein_g": 150, "carbs_g": 200, "fats_g": 60}, "UZ")["items"])
