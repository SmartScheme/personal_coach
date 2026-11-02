from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.db.models import AthleteTier, DifficultyMode

# 1. Scaled Exercise DTO
class ScaledExercise(BaseModel):
    exercise_id: str
    exercise_name: str
    is_compound: bool
    warmup_sets: List[Dict[str, Any]]
    working_sets_count: int
    reps_range: str
    target_rpe: float
    rest_seconds: int
    is_dropset_enabled: bool
    superset_partner_id: Optional[str] = None
    short_badge: str
    detailed_guide: str

# 2. Mashqlar soni va arxitektura matritsasi
TIER_DIFFICULTY_MATRIX = {
    AthleteTier.ROOKIE: {
        DifficultyMode.EASY:     {"total": 4, "compounds": 1, "isolations": 3, "working_sets": 3, "reps": "12-15", "rpe": 6.5, "rest": 90, "dropset": False, "superset": False},
        DifficultyMode.MIDDLE:   {"total": 5, "compounds": 2, "isolations": 3, "working_sets": 3, "reps": "10-12", "rpe": 8.0, "rest": 90, "dropset": False, "superset": False},
        DifficultyMode.HARD:     {"total": 6, "compounds": 2, "isolations": 4, "working_sets": 4, "reps": "6-8",   "rpe": 9.0, "rest": 120, "dropset": True, "superset": False},
        DifficultyMode.SURVIVAL: {"total": 7, "compounds": 3, "isolations": 4, "working_sets": 4, "reps": "8-10",  "rpe": 10.0, "rest": 60, "dropset": True, "superset": True},
    },
    AthleteTier.WARRIOR: {
        DifficultyMode.EASY:     {"total": 5, "compounds": 2, "isolations": 3, "working_sets": 3, "reps": "12-15", "rpe": 7.0, "rest": 75, "dropset": False, "superset": False},
        DifficultyMode.MIDDLE:   {"total": 6, "compounds": 2, "isolations": 4, "working_sets": 4, "reps": "8-12",  "rpe": 8.5, "rest": 90, "dropset": False, "superset": False},
        DifficultyMode.HARD:     {"total": 7, "compounds": 3, "isolations": 4, "working_sets": 4, "reps": "5-8",   "rpe": 9.5, "rest": 120, "dropset": True, "superset": False},
        DifficultyMode.SURVIVAL: {"total": 8, "compounds": 3, "isolations": 5, "working_sets": 4, "reps": "8-10",  "rpe": 10.0, "rest": 60, "dropset": True, "superset": True},
    },
    # Sening haqiqiy zaldagi "Titan" me'yoring:
    AthleteTier.TITAN: {
        DifficultyMode.EASY:     {"total": 6, "compounds": 2, "isolations": 4, "working_sets": 3, "reps": "12-15", "rpe": 7.5, "rest": 75, "dropset": False, "superset": False},
        DifficultyMode.MIDDLE:   {"total": 7, "compounds": 3, "isolations": 4, "working_sets": 4, "reps": "8-12",  "rpe": 8.5, "rest": 90, "dropset": False, "superset": False},
        DifficultyMode.HARD:     {"total": 8, "compounds": 3, "isolations": 5, "working_sets": 4, "reps": "5-8",   "rpe": 9.5, "rest": 150, "dropset": True, "superset": False},
        DifficultyMode.SURVIVAL: {"total": 10, "compounds": 4, "isolations": 6, "working_sets": 5, "reps": "8-10 + Drop", "rpe": 10.0, "rest": 45, "dropset": True, "superset": True},
    }
}

# 3. Razminka hisoblagich (Warm-up Sets Engine)
def generate_warmup_sets(is_compound: bool, working_weight: float) -> List[Dict[str, Any]]:
    """
    Og'ir baza mashqlar (Compound) uchun jarohatni oldini olish maqsadida
    asab tizimini uyg'otuvchi razminka setlarini tayyorlaydi.
    """
    if not is_compound or working_weight < 30.0:
        return []
    
    return [
        {
            "set_type": "warmup",
            "set_num": "W1",
            "weight": 20.0,
            "reps": 15,
            "note_uz": "Bo'sh grif — bo'g'imlarni moylash va qon haydash",
            "note_ru": "Пустой гриф — разогрев суставов",
            "note_en": "Empty bar — joint warm-up"
        },
        {
            "set_type": "warmup",
            "set_num": "W2",
            "weight": round((working_weight * 0.55) / 2.5) * 2.5,
            "reps": 8,
            "note_uz": "55% ishchi vazn — harakat trayektoriyasini tekshirish",
            "note_ru": "55% веса — контроль амплитуды",
            "note_en": "55% weight — groove technique"
        },
        {
            "set_type": "warmup",
            "set_num": "W3",
            "weight": round((working_weight * 0.80) / 2.5) * 2.5,
            "reps": 3,
            "note_uz": "80% ishchi vazn — markaziy asab tizimini og'ir toshga tayyorlash (charchamasdan)",
            "note_ru": "80% веса — активация ЦНС без закисления",
            "note_en": "80% weight — CNS potentiation"
        }
    ]

# 4. Mashqni rejimga qarab masshtablash
def scale_exercise(
    exercise_dict: Dict[str, Any],
    tier: AthleteTier,
    mode: DifficultyMode,
    working_weight: float,
    lang: str = "uz"
) -> ScaledExercise:
    matrix = TIER_DIFFICULTY_MATRIX[tier][mode]
    is_compound = exercise_dict.get("is_compound", True)
    warmups = generate_warmup_sets(is_compound, working_weight)
    
    tech_labels = {
        DifficultyMode.EASY: {
            "uz": "Faol Pamp va Tiklanish",
            "ru": "Активный памп и восстановление",
            "en": "Active Pump & Recovery"
        },
        DifficultyMode.MIDDLE: {
            "uz": "Klassik Gipertrofiya",
            "ru": "Классическая гипертрофия",
            "en": "Classic Hypertrophy"
        },
        DifficultyMode.HARD: {
            "uz": "Og'ir Yuklama + Sekin Negativ",
            "ru": "Тяжелая база + Медленный негатив",
            "en": "Heavy Overload + Slow Eccentric"
        },
        DifficultyMode.SURVIVAL: {
            "uz": "💀 Berserk: Drop-set + Rest-Pause",
            "ru": "💀 Режим Выживания: Дроп-сет",
            "en": "💀 Berserk: Drop-set + Rest-Pause"
        }
    }
    
    guides = {
        DifficultyMode.EASY: {
            "uz": f"Qon aylantirish rejimi. Zapasda 2-3 rep qolsin. 3-4 set x {matrix['reps']} povtor.",
            "ru": f"Работа на памп. Оставляй 2-3 повторения в запасе. 3-4 подхода x {matrix['reps']}.",
            "en": f"Blood flow mode. Keep 2-3 reps in reserve. 3-4 sets x {matrix['reps']}."
        },
        DifficultyMode.MIDDLE: {
            "uz": f"Asosiy mushak massasi o'stirish. 4 set x {matrix['reps']} povtor. Tushirishda 2 soniya nazorat.",
            "ru": f"Базовый рост мышц. 4 подхода x {matrix['reps']}. Негативная фаза 2 секунды.",
            "en": f"Core hypertrophy. 4 sets x {matrix['reps']}. Controlled 2s eccentric."
        },
        DifficultyMode.HARD: {
            "uz": f"Maksimal kuch va zichlik! Oxirgi setda to'liq otkazgacha bor. Shtangani sekin (3 soniya) tushir.",
            "ru": f"Максимальная сила! Последний сет до отказа. Опускай снаряд 3 секунды под контролем.",
            "en": f"Heavy density & strength! Final set to failure. Strict 3s eccentric lowering."
        },
        DifficultyMode.SURVIVAL: {
            "uz": f"💀 SURVIVAL: Oxirgi set otkazga borgach, to'xtamay toshni 30% ga yengillatib, qo'l qaltiraguncha drop-set qil!",
            "ru": f"💀 SURVIVAL: В последнем сете после отказа сразу сбрось вес на 30% и добей мышцы до жжения!",
            "en": f"💀 SURVIVAL: After hitting failure on final set, instantly drop weight 30% and push past limits!"
        }
    }

    tech_title = tech_labels[mode].get(lang, tech_labels[mode]["uz"])
    guide_text = guides[mode].get(lang, guides[mode]["uz"])
    
    name = exercise_dict.get(f"name_{lang}", exercise_dict.get("name_uz", "Mashq"))
    short_badge = f"{matrix['working_sets']} x {matrix['reps']} | RPE {matrix['rpe']} | ⏱ {matrix['rest']}s | {tech_title}"

    return ScaledExercise(
        exercise_id=exercise_dict["id"],
        exercise_name=name,
        is_compound=is_compound,
        warmup_sets=warmups,
        working_sets_count=matrix["working_sets"],
        reps_range=matrix["reps"],
        target_rpe=matrix["rpe"],
        rest_seconds=matrix["rest"],
        is_dropset_enabled=matrix["dropset"],
        superset_partner_id=None,
        short_badge=short_badge,
        detailed_guide=guide_text
    )

# 5. 1-Tap Equipment Swap vazn hisoblagichi
def calculate_swap_exercise_weight(
    current_weight: float,
    current_equipment: str,
    target_equipment: str,
    weight_ratio: float = 1.0
) -> float:
    """
    Shtanga band bo'lganda gantel yoki trenajorga o'tganda yangi vaznni hisoblab beradi.
    Masalan: 100 kg shtanga jim -> har bir qo'lga 37.5 kg gantel (0.375 ratio).
    """
    if current_equipment == "barbell" and target_equipment == "dumbbell":
        # Masalan 100 kg barbell ~ 35-37.5 kg per dumbbell
        return round((current_weight * 0.375) / 2.5) * 2.5
    elif current_equipment == "dumbbell" and target_equipment == "barbell":
        return round((current_weight * 2.3) / 2.5) * 2.5
    
    return round((current_weight * weight_ratio) / 2.5) * 2.5
