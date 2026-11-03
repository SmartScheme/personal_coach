from datetime import datetime, timezone
from typing import Dict, Any

# Mushak guruhlari ro'yxati
MUSCLE_GROUPS = [
    "chest", "upper_chest", "lats", "traps", "lower_back",
    "front_delts", "side_delts", "rear_delts",
    "biceps", "triceps", "forearms",
    "quads", "hamstrings", "calves", "abs"
]

# Katta va kichik mushaklarning to'liq tiklanish soatlari (Recovery Window)
FULL_RECOVERY_HOURS = {
    "quads": 72, "hamstrings": 72, "lower_back": 72, "lats": 60, "chest": 60, "upper_chest": 48,
    "front_delts": 48, "side_delts": 36, "rear_delts": 36,
    "biceps": 36, "triceps": 36, "forearms": 24, "calves": 36, "abs": 24, "traps": 36
}

def log_workout_impact_to_heatmap(
    current_state: Dict[str, Any],
    muscle: str,
    rpe: float,
    sets: int
) -> Dict[str, Any]:
    """
    Mashg'ulot yakunlanganda mushakning charchoq holatini 100% ga yaqinlashtiradi.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    impact = min(100.0, (sets * 20.0) * (rpe / 10.0))

    existing = current_state.get(muscle, {})
    current_fatigue = existing.get("fatigue", 0.0)

    new_fatigue = min(100.0, current_fatigue + impact)

    current_state[muscle] = {
        "fatigue": round(new_fatigue, 1),
        "updated_at": now_iso
    }
    return current_state


def get_current_recovery_heatmap(user_fatigue_state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Barcha mushaklar uchun real-vaqtdagi tiklanish foizini hisoblaydi.
    Natija: 0-100% (100% = To'liq tiklangan, Yashil).
    """
    now = datetime.now(timezone.utc)
    heatmap_result = {}

    for muscle in MUSCLE_GROUPS:
        data = user_fatigue_state.get(muscle)
        if not data:
            heatmap_result[muscle] = {
                "recovery_pct": 100,
                "status_color": "green",  # green, yellow, red
                "hours_until_fresh": 0
            }
            continue

        fatigue = data.get("fatigue", 0.0)
        updated_at = datetime.fromisoformat(data["updated_at"])
        elapsed_hours = (now - updated_at).total_seconds() / 3600.0

        recovery_rate_per_hour = 100.0 / FULL_RECOVERY_HOURS.get(muscle, 48)
        recovered_points = elapsed_hours * recovery_rate_per_hour

        remaining_fatigue = max(0.0, fatigue - recovered_points)
        recovery_pct = max(0, min(100, int(100.0 - remaining_fatigue)))

        if recovery_pct >= 81:
            status_color = "green"
        elif recovery_pct >= 41:
            status_color = "yellow"
        else:
            status_color = "red"

        hours_left = max(0.0, round(remaining_fatigue / recovery_rate_per_hour, 1))

        heatmap_result[muscle] = {
            "recovery_pct": recovery_pct,
            "status_color": status_color,
            "hours_until_fresh": hours_left
        }

    return heatmap_result
