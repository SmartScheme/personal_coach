"""Qahramonga (archetype) xos mashg'ulot dasturlari — spek 4-bo'lim. Matnlar o'zbekcha kalit: frontend t() bilan tarjima qiladi."""
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class Day:
    name: str
    muscles: Tuple[str, ...]


@dataclass(frozen=True)
class Program:
    style: str
    days: Tuple[Day, ...]
    prefer_equipment: Tuple[str, ...] = ()
    boost_ids: Tuple[str, ...] = ()  # kun mushaklari ichida birinchi tanlanadigan mashqlar
    compound_sets: Optional[int] = None  # baza mashqlar uchun set soni (masalan 5x5)
    compound_reps: Optional[str] = None
    force_reps: Optional[str] = None  # barcha mashqlarga (masalan CBum 8-12)
    all_superset: bool = False
    rest_seconds: Optional[int] = None
    finisher: Optional[str] = None
    daily_steps: Optional[int] = None


ALL_MUSCLES = ("chest", "upper_chest", "lats", "traps", "lower_back", "front_delts", "side_delts", "rear_delts",
               "biceps", "triceps", "forearms", "quads", "hamstrings", "calves", "abs")

PROGRAMS = {
    "toji_fushiguro": Program(
        style="Atletik V-shakl: Push / Pull / Legs + og'ir tortinishlar",
        days=(
            Day("Push kuni", ("chest", "upper_chest", "front_delts", "side_delts", "triceps")),
            Day("Pull kuni", ("lats", "traps", "rear_delts", "biceps", "forearms", "lower_back")),
            Day("Legs kuni", ("quads", "hamstrings", "calves", "abs")),
        ),
        boost_ids=("weighted_pull_up", "pull_up_bodyweight"),
        finisher="Portlovchi plyometrika: 3 × 5 sakrash (box jump)",
    ),
    "guts_berserk": Program(
        style="Kuch va massa: Powerbuilding 5×5 (skvat, jim, stanoviya)",
        days=(
            Day("Oyoq kuni (skvat 5×5)", ("quads", "hamstrings", "calves", "abs")),
            Day("Itarish kuni (jim 5×5)", ("chest", "upper_chest", "front_delts", "triceps")),
            Day("Tortish kuni (stanoviya 5×5)", ("lower_back", "lats", "traps", "rear_delts", "biceps", "forearms")),
        ),
        boost_ids=("barbell_squat", "flat_barbell_bench", "barbell_deadlift", "barbell_row"),
        compound_sets=5,
        compound_reps="5",
        finisher="Bilak kuchi: 3 × fermer yurishi (40 m)",
    ),
    "baki_hanma": Program(
        style="Funksional jangchi: og'irlikli kalistenika + HIIT",
        days=(
            Day("Yuqori tana (o'z vazn)", ("chest", "lats", "triceps", "biceps", "abs", "front_delts")),
            Day("Pastki tana + core", ("quads", "hamstrings", "calves", "abs", "lower_back")),
        ),
        prefer_equipment=("bodyweight",),
        boost_ids=("weighted_pull_up", "chest_dips", "hanging_leg_raise", "pull_up_bodyweight"),
        finisher="HIIT: 8 × (30 s maksimal / 30 s dam)",
    ),
    "cbum_classic": Program(
        style="Klassik estetika: Arnold split (yuqori hajm, nazorat)",
        days=(
            Day("Ko'krak + orqa", ("chest", "upper_chest", "lats", "traps")),
            Day("Yelka + qo'l", ("front_delts", "side_delts", "rear_delts", "biceps", "triceps", "forearms")),
            Day("Oyoq + press", ("quads", "hamstrings", "calves", "abs", "lower_back")),
        ),
        force_reps="8-12",
        finisher="Vakuum: 4 × 20 s qorin vakuumi",
    ),
    "fight_club": Program(
        style="Quruq relyef: aylanma yuqori intensiv mashqlar + 12 000 qadam",
        days=(Day("Butun tana (aylanma)", ALL_MUSCLES),),
        all_superset=True,
        rest_seconds=45,
        finisher="Kunlik 12 000 qadam maqsadi",
        daily_steps=12000,
    ),
    "athletic_hourglass": Program(
        style="Atletik qum soati: oyoq/dumba urg'usi + yelka",
        days=(
            Day("Oyoq + dumba kuni", ("quads", "hamstrings", "calves", "abs")),
            Day("Yelka + orqa kuni", ("side_delts", "rear_delts", "lats", "upper_chest", "biceps", "triceps")),
            Day("Butun tana + core", ("quads", "hamstrings", "lats", "chest", "front_delts", "abs")),
        ),
        force_reps="10-15",
        finisher="Kardio: 20 daqiqa qiya yurish",
    ),
    "toned_lean": Program(
        style="Tonusli va ozg'in: butun tana A/B, ko'p takror",
        days=(
            Day("Butun tana A", ("quads", "chest", "lats", "abs", "biceps", "calves")),
            Day("Butun tana B", ("hamstrings", "front_delts", "rear_delts", "triceps", "lower_back", "abs")),
        ),
        force_reps="12-15",
        finisher="Kardio: 15 daqiqa intervalli yurish yoki yugurish",
    ),
}


def program_for(archetype_id: Optional[str]) -> Optional[Program]:
    return PROGRAMS.get(archetype_id or "")


def todays_day(program: Program, completed_sessions: int) -> Day:
    """Bajarilgan seanslar soniga qarab navbatdagi kun (PPL, Arnold split va h.k. aylanadi)."""
    return program.days[completed_sessions % len(program.days)]
