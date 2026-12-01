"""Maqsad tanaga xos professional dasturlar: har kun — murabbiy tuzgan aniq mashqlar ro'yxati (tartib, set × takror, dam).
Matnlar o'zbekcha kalit: frontend t() bilan tarjima qiladi.

Har bir slot bir nechta nomzod mashqqa ega: foydalanuvchining jihozi/jarohatiga to'g'ri kelgan birinchisi olinadi
(masalan, uyda shug'ullansa shtanga o'rniga gantel varianti)."""
from dataclasses import dataclass
from typing import Callable, Iterable, List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class Slot:
    ids: Tuple[str, ...]  # afzallik tartibida nomzodlar
    sets: int
    reps: str
    rest: int


@dataclass(frozen=True)
class Day:
    name: str
    slots: Tuple[Slot, ...]


@dataclass(frozen=True)
class Program:
    style: str
    days: Tuple[Day, ...]
    all_superset: bool = False
    rest_seconds: Optional[int] = None
    finisher: Optional[str] = None
    daily_steps: Optional[int] = None


ALL_MUSCLES = ("chest", "upper_chest", "lats", "traps", "lower_back", "front_delts", "side_delts", "rear_delts",
               "biceps", "triceps", "forearms", "quads", "hamstrings", "calves", "abs")


def S(ids: str, sets: int, reps: str, rest: int) -> Slot:
    return Slot(tuple(ids.split()), sets, reps, rest)


# Takrorlanadigan nomzod guruhlari
SQUAT = "barbell_squat hack_squat_machine leg_press_45 goblet_squat bulgarian_split_squat bodyweight_squat"
BENCH = "flat_barbell_bench flat_db_press machine_chest_press weighted_push_up"
INCLINE = "incline_db_press incline_machine_press incline_barbell_bench weighted_push_up"
VPULL = "weighted_pull_up pull_up_bodyweight lat_pulldown_wide"
PULLDOWN = "lat_pulldown_wide close_grip_pulldown pull_up_bodyweight single_arm_db_row inverted_row"
ROW = "barbell_row chest_supported_row t_bar_row seated_cable_row single_arm_db_row inverted_row"
HINGE = "romanian_deadlift romanian_deadlift_db hip_thrust single_leg_rdl_bw glute_ham_raise lying_leg_curl"
OHP = "overhead_press_barbell seated_db_shoulder_press machine_shoulder_press arnold_press pike_push_up"
LATERAL = "db_lateral_raise cable_lateral_raise lean_away_lateral"
REAR = "reverse_pec_deck rear_delt_fly_db face_pull_cable band_pull_apart"
LEG_CURL = "lying_leg_curl seated_leg_curl glute_ham_raise romanian_deadlift_db"
CALF = "standing_calf_raise seated_calf_raise single_leg_calf_raise"
ABS = "cable_crunch hanging_leg_raise captain_chair_leg_raise ab_wheel_rollout"

# Haftalik to'lqinli periodizatsiya (DUP): kuch → gipertrofiya → og'ir + hajm
STRENGTH = Day("Kuch kuni", (
    S(SQUAT, 4, "4-6", 180),
    S(BENCH, 4, "4-6", 180),
    S(VPULL, 4, "5-8", 150),
    S(HINGE, 3, "6-8", 150),
    S(OHP, 3, "5-8", 120),
    S(LATERAL, 3, "12-20", 60),
    S("ez_bar_curl barbell_bicep_curl incline_db_curl hammer_curl", 3, "8-12", 75),
    S("overhead_tricep_extension skull_crusher tricep_rope_pushdown triceps_dips", 3, "8-12", 75),
    S(CALF, 3, "10-15", 60),
))
HYPERTROPHY = Day("Gipertrofiya kuni", (
    S("leg_press_45 hack_squat_machine goblet_squat bulgarian_split_squat", 4, "8-12", 120),
    S(INCLINE, 4, "8-12", 90),
    S(ROW, 4, "6-10", 120),
    S(PULLDOWN, 3, "8-12", 90),
    S(LEG_CURL, 3, "10-15", 75),
    S("cable_chest_fly pec_deck_fly cable_crossover_low flat_db_press", 3, "12-15", 60),
    S(LATERAL, 4, "12-20", 60),
    S(REAR, 3, "12-20", 60),
    S("preacher_curl incline_db_curl barbell_bicep_curl", 3, "10-15", 60),
    S("tricep_rope_pushdown overhead_tricep_extension triceps_dips", 3, "10-15", 60),
    S(ABS, 3, "12-20", 60),
))
HEAVY_VOLUME = Day("Og'ir + hajm kuni", (
    S("barbell_deadlift trap_bar_deadlift romanian_deadlift_db hip_thrust back_extension", 3, "3-5", 180),
    S("incline_barbell_bench incline_machine_press incline_db_press weighted_push_up", 4, "6-10", 120),
    S("hack_squat_machine leg_press_45 front_squat bulgarian_split_squat goblet_squat", 3, "8-12", 120),
    S("chest_supported_row seated_cable_row single_arm_db_row barbell_row", 4, "8-12", 90),
    S("pull_up_bodyweight lat_pulldown_wide close_grip_pulldown", 3, "8-12", 90),
    S("flat_db_press machine_chest_press weighted_push_up", 3, "8-12", 90),
    S(LATERAL, 4, "15-20", 45),
    S("face_pull_cable reverse_pec_deck rear_delt_fly_db band_pull_apart", 3, "15-20", 60),
    S("hammer_curl cable_rope_hammer", 3, "8-12", 60),
    S("chest_dips triceps_dips close_grip_bench", 3, "8-12", 90),
    S("seated_calf_raise standing_calf_raise", 4, "12-20", 45),
    S("hanging_leg_raise captain_chair_leg_raise cable_crunch", 3, "10-15", 60),
))
DUP = (STRENGTH, HYPERTROPHY, HEAVY_VOLUME)

PROGRAMS = {
    "toji_fushiguro": Program(
        style="Atletik V-shakl: kuch, gipertrofiya va og'ir hajm haftasi",
        days=DUP,
        finisher="Portlovchi plyometrika: 3 × 5 sakrash (box jump)",
    ),
    "guts_berserk": Program(
        style="Pauerbilding: og'ir baza (skvat, jim, stanoviya) + hajm",
        days=DUP,
        finisher="Bilak kuchi: 3 × fermer yurishi (40 m)",
    ),
    "cbum_classic": Program(
        style="Klassik estetika: kuch bazasi + yuqori hajm va proporsiya",
        days=DUP,
        finisher="Vakuum: 4 × 20 s qorin vakuumi",
    ),
    "baki_hanma": Program(
        style="Funksional jangchi: og'irlikli kalistenika + HIIT",
        days=(
            Day("Yuqori tana (kalistenika)", (
                S(VPULL, 4, "5-8", 150),
                S("chest_dips triceps_dips weighted_push_up", 4, "6-10", 120),
                S("weighted_push_up flat_db_press", 3, "8-12", 90),
                S("single_arm_db_row chest_supported_row seated_cable_row pull_up_bodyweight", 3, "8-12", 90),
                S("arnold_press seated_db_shoulder_press overhead_press_barbell", 3, "8-10", 90),
                S("hanging_leg_raise captain_chair_leg_raise", 4, "10-15", 60),
                S("ab_wheel_rollout cable_crunch", 3, "8-12", 60),
            )),
            Day("Pastki tana + core", (
                S("bulgarian_split_squat goblet_squat barbell_squat", 4, "8-10", 120),
                S("walking_lunge goblet_squat reverse_lunge_bw", 3, "12", 90),
                S("glute_ham_raise romanian_deadlift_db romanian_deadlift", 3, "8-12", 90),
                S("sissy_squat leg_extension", 3, "12-15", 60),
                S(CALF, 4, "15-20", 45),
                S("back_extension hip_thrust", 3, "12-15", 60),
                S("captain_chair_leg_raise hanging_leg_raise cable_crunch", 3, "12-15", 60),
            )),
        ),
        finisher="HIIT: 8 × (30 s maksimal / 30 s dam)",
    ),
    "fight_club": Program(
        style="Quruq relyef: aylanma yuqori intensiv mashqlar + 12 000 qadam",
        days=(
            Day("Butun tana A (aylanma)", (
                S("goblet_squat leg_press_45 barbell_squat bodyweight_squat", 3, "12-15", 45),
                S("flat_db_press machine_chest_press weighted_push_up", 3, "10-12", 45),
                S("single_arm_db_row seated_cable_row chest_supported_row inverted_row", 3, "10-12", 45),
                S("walking_lunge bulgarian_split_squat reverse_lunge_bw", 3, "12", 45),
                S("seated_db_shoulder_press arnold_press machine_shoulder_press pike_push_up", 3, "10-12", 45),
                S(PULLDOWN, 3, "10-12", 45),
                S("cable_crunch hanging_leg_raise ab_wheel_rollout", 3, "15", 45),
                S("farmer_walk", 3, "40 m", 45),
            )),
            Day("Butun tana B (aylanma)", (
                S("romanian_deadlift_db hip_thrust romanian_deadlift glute_bridge", 3, "10-12", 45),
                S(INCLINE, 3, "10-12", 45),
                S("lat_pulldown_wide pull_up_bodyweight close_grip_pulldown", 3, "10-12", 45),
                S("hack_squat_machine goblet_squat leg_press_45", 3, "12-15", 45),
                S(LATERAL, 3, "15-20", 45),
                S("face_pull_cable band_pull_apart rear_delt_fly_db", 3, "15-20", 45),
                S("hanging_leg_raise captain_chair_leg_raise", 3, "12-15", 45),
                S(CALF, 3, "15-20", 45),
            )),
        ),
        all_superset=True,
        rest_seconds=45,
        finisher="Kunlik 12 000 qadam maqsadi",
        daily_steps=12000,
    ),
    "athletic_hourglass": Program(
        style="Atletik qum soati: dumba/oyoq urg'usi + yelka va bel",
        days=(
            Day("Oyoq + dumba kuni", (
                S("hip_thrust romanian_deadlift_db glute_ham_raise glute_bridge", 4, "8-12", 120),
                S("bulgarian_split_squat walking_lunge goblet_squat reverse_lunge_bw", 3, "10-12", 90),
                S("romanian_deadlift romanian_deadlift_db single_leg_rdl_bw", 3, "10-12", 90),
                S("leg_press_45 hack_squat_machine goblet_squat bodyweight_squat", 3, "12-15", 90),
                S(LEG_CURL, 3, "12-15", 60),
                S(CALF, 3, "15-20", 45),
                S("cable_crunch hanging_leg_raise", 3, "15", 45),
            )),
            Day("Yelka + orqa kuni", (
                S(PULLDOWN, 4, "10-12", 90),
                S("seated_db_shoulder_press machine_shoulder_press arnold_press pike_push_up", 3, "10-12", 90),
                S("seated_cable_row chest_supported_row single_arm_db_row inverted_row", 3, "10-12", 90),
                S(LATERAL, 4, "12-20", 45),
                S(INCLINE, 3, "10-12", 75),
                S(REAR, 3, "15-20", 45),
                S("tricep_rope_pushdown overhead_tricep_extension", 3, "12-15", 45),
                S("hammer_curl incline_db_curl", 3, "12-15", 45),
            )),
            Day("Dumba + butun tana", (
                S("goblet_squat hack_squat_machine barbell_squat bodyweight_squat", 4, "10-12", 90),
                S("hip_thrust glute_ham_raise glute_bridge", 3, "12-15", 90),
                S("walking_lunge bulgarian_split_squat reverse_lunge_bw", 3, "12", 75),
                S("glute_ham_raise lying_leg_curl seated_leg_curl", 3, "10-12", 60),
                S("leg_extension sissy_squat", 3, "15", 45),
                S(LATERAL, 3, "15-20", 45),
                S("hanging_leg_raise captain_chair_leg_raise cable_crunch", 3, "12-15", 45),
            )),
        ),
        finisher="Kardio: 20 daqiqa qiya yurish",
    ),
    "toned_lean": Program(
        style="Tonusli va ozg'in: butun tana A/B, ko'p takror",
        days=(
            Day("Butun tana A", (
                S("goblet_squat leg_press_45 hack_squat_machine bodyweight_squat", 3, "12-15", 75),
                S("flat_db_press machine_chest_press weighted_push_up", 3, "12-15", 60),
                S(PULLDOWN, 3, "12-15", 60),
                S("hip_thrust romanian_deadlift_db glute_bridge", 3, "12-15", 60),
                S(LATERAL, 3, "15-20", 45),
                S("hammer_curl incline_db_curl", 2, "12-15", 45),
                S("cable_crunch hanging_leg_raise", 3, "15", 45),
            )),
            Day("Butun tana B", (
                S("romanian_deadlift_db romanian_deadlift glute_ham_raise single_leg_rdl_bw", 3, "12-15", 75),
                S("seated_db_shoulder_press arnold_press machine_shoulder_press pike_push_up", 3, "12-15", 60),
                S("seated_cable_row single_arm_db_row chest_supported_row inverted_row", 3, "12-15", 60),
                S("walking_lunge bulgarian_split_squat reverse_lunge_bw", 3, "12", 60),
                S(REAR, 3, "15-20", 45),
                S("tricep_rope_pushdown overhead_tricep_extension", 2, "12-15", 45),
                S(CALF, 3, "15-20", 45),
                S("ab_wheel_rollout captain_chair_leg_raise", 3, "10-12", 45),
            )),
        ),
        finisher="Kardio: 15 daqiqa intervalli yurish yoki yugurish",
    ),
}
DEFAULT_PROGRAM = Program(style="Professional haftalik dastur: kuch, gipertrofiya, og'ir + hajm", days=DUP)


# Bo'lingan (split) dasturlar: har kuni 2–3 mushak guruhi — zalda ko'pchilik shunday shug'ullanadi va "hamma joyga har kuni" charchatadi
SPLITS = {
    "upper_lower": ("Yuqori / pastki tana", (
        Day("Yuqori tana A", (
            S(BENCH, 4, "5-8", 150), S(ROW, 4, "6-10", 120), S(OHP, 3, "6-10", 120), S(PULLDOWN, 3, "8-12", 90),
            S(LATERAL, 3, "12-20", 60), S("ez_bar_curl barbell_bicep_curl hammer_curl", 3, "8-12", 60),
            S("tricep_rope_pushdown overhead_tricep_extension skull_crusher", 3, "8-12", 60),
        )),
        Day("Pastki tana A", (
            S(SQUAT, 4, "5-8", 180), S(HINGE, 3, "6-10", 150), S("leg_press_45 bulgarian_split_squat walking_lunge reverse_lunge_bw", 3, "10-12", 90),
            S(LEG_CURL, 3, "10-15", 75), S(CALF, 4, "10-15", 60), S(ABS, 3, "12-15", 60),
        )),
        Day("Yuqori tana B", (
            S(INCLINE, 4, "8-12", 120), S(VPULL, 4, "6-10", 120), S("chest_supported_row seated_cable_row single_arm_db_row inverted_row", 3, "8-12", 90),
            S("cable_chest_fly pec_deck_fly flat_db_press", 3, "12-15", 60), S(REAR, 3, "15-20", 60),
            S("incline_db_curl preacher_curl hammer_curl", 3, "10-15", 60), S("triceps_dips overhead_tricep_extension tricep_rope_pushdown", 3, "10-15", 60),
        )),
        Day("Pastki tana B", (
            S("hip_thrust romanian_deadlift_db glute_bridge", 4, "8-12", 120), S("hack_squat_machine leg_press_45 goblet_squat bodyweight_squat", 4, "8-12", 120),
            S("walking_lunge bulgarian_split_squat reverse_lunge_bw", 3, "12", 90), S("leg_extension sissy_squat goblet_squat", 3, "12-15", 60),
            S("seated_leg_curl lying_leg_curl single_leg_rdl_bw", 3, "12-15", 60), S(CALF, 3, "15-20", 45), S(ABS, 3, "12-15", 60),
        )),
    )),
    "ppl": ("Push / Pull / Legs", (
        Day("Push: ko'krak, yelka, triceps", (
            S(BENCH, 4, "5-8", 150), S(INCLINE, 3, "8-12", 120), S(OHP, 3, "8-10", 120), S(LATERAL, 4, "12-20", 60),
            S("cable_chest_fly pec_deck_fly cable_crossover_low", 3, "12-15", 60),
            S("tricep_rope_pushdown overhead_tricep_extension skull_crusher triceps_dips", 3, "10-12", 60),
        )),
        Day("Pull: orqa, biceps", (
            S(VPULL, 4, "6-10", 120), S(ROW, 4, "6-10", 120), S("close_grip_pulldown lat_pulldown_wide single_arm_db_row inverted_row", 3, "10-12", 90),
            S(REAR, 3, "15-20", 60), S("barbell_bicep_curl ez_bar_curl incline_db_curl", 3, "8-12", 60), S("hammer_curl cable_rope_hammer", 3, "10-12", 60),
        )),
        Day("Legs: oyoq, dumba, qorin", (
            S(SQUAT, 4, "5-8", 180), S(HINGE, 3, "8-10", 150), S("leg_press_45 hack_squat_machine bulgarian_split_squat reverse_lunge_bw", 3, "10-12", 90),
            S(LEG_CURL, 3, "10-15", 75), S(CALF, 4, "12-15", 60), S(ABS, 3, "12-15", 60),
        )),
    )),
    "bro": ("Bo'lim bo'yicha (har kuni 1–2 mushak)", (
        Day("Ko'krak + triceps", (
            S(BENCH, 4, "6-10", 150), S(INCLINE, 4, "8-12", 120), S("cable_chest_fly pec_deck_fly cable_crossover_low flat_db_press", 3, "12-15", 60),
            S("chest_dips weighted_push_up machine_chest_press", 3, "8-12", 90),
            S("tricep_rope_pushdown skull_crusher close_grip_bench", 3, "10-12", 60), S("overhead_tricep_extension triceps_dips", 3, "10-12", 60),
        )),
        Day("Orqa + biceps", (
            S(VPULL, 4, "6-10", 120), S(ROW, 4, "8-10", 120), S("seated_cable_row single_arm_db_row chest_supported_row inverted_row", 3, "10-12", 90),
            S("close_grip_pulldown lat_pulldown_wide", 3, "10-12", 90), S(REAR, 3, "15-20", 45), S("barbell_bicep_curl ez_bar_curl preacher_curl", 3, "8-12", 60),
            S("hammer_curl incline_db_curl cable_rope_hammer", 3, "10-12", 60),
        )),
        Day("Oyoq", (
            S(SQUAT, 4, "6-10", 180), S("leg_press_45 hack_squat_machine goblet_squat", 4, "10-12", 120), S(HINGE, 3, "8-12", 120),
            S("walking_lunge bulgarian_split_squat reverse_lunge_bw", 3, "12", 90), S(LEG_CURL, 3, "12-15", 60), S(CALF, 4, "12-20", 45),
        )),
        Day("Yelka + qorin", (
            S(OHP, 4, "6-10", 120), S("arnold_press seated_db_shoulder_press machine_shoulder_press", 3, "10-12", 90), S(LATERAL, 4, "12-20", 45),
            S(REAR, 3, "15-20", 45), S("hanging_leg_raise captain_chair_leg_raise", 3, "12-15", 60), S("cable_crunch ab_wheel_rollout plank", 3, "12-15", 60),
        )),
    )),
}


def program_for(archetype_id: Optional[str], profile: Optional[dict] = None) -> Program:
    """Tanlangan split bo'lsa — shu; bo'lmasa haftada 4+ kun mashq qiladiganga avtomatik split (har kuni butun tana emas)."""
    base = PROGRAMS.get(archetype_id or "", DEFAULT_PROGRAM)
    profile = profile or {}
    ai = profile.get("ai_program")
    if ai and ai.get("days"):  # AI tuzgan shaxsiy dastur — eng ustun
        days = tuple(Day(d["name"], tuple(Slot((s["id"],), s["sets"], s["reps"], s["rest"]) for s in d["slots"])) for d in ai["days"])
        return Program(style=ai.get("title") or base.style, days=days, finisher=ai.get("finisher") or base.finisher, daily_steps=base.daily_steps)
    split = profile.get("split")
    if split not in SPLITS and split != "full_body" and base.days is DUP:
        n = len(profile.get("schedule") or [])
        split = "ppl" if n >= 5 else "upper_lower" if n == 4 else None
    if split not in SPLITS:
        return base
    style, days = SPLITS[split]
    return Program(style=style, days=days, finisher=base.finisher, daily_steps=base.daily_steps)


def todays_day(program: Program, completed_sessions: int, next_day: Optional[str] = None, pick: Optional[int] = None) -> Day:
    """Navbatdagi kun: foydalanuvchi tanlagani (pick) > oxirgi bajarilganidan keyingisi (next_day) > seanslar soni bo'yicha aylanish."""
    if pick is not None and 0 <= pick < len(program.days):
        return program.days[pick]
    named = next((d for d in program.days if d.name == next_day), None)
    return named or program.days[completed_sessions % len(program.days)]


def day_after(program: Program, done_day: Optional[str]) -> Optional[str]:
    """Bajarilgan kundan keyingi kun nomi (split bo'yicha); kun bu dasturda bo'lmasa None."""
    names = [d.name for d in program.days]
    return names[(names.index(done_day) + 1) % len(names)] if done_day in names else None


def slot_count(n_slots: int, tier: str, mode: str) -> int:
    """Rejim va daraja bo'yicha mashqlar soni: muhim mashqlar ro'yxat boshida, shuning uchun qisqartirish oxiridan."""
    frac = {"easy": 0.6, "middle": 0.8, "hard": 1.0, "survival": 1.0}.get(mode, 0.8)
    cap = {"rookie": 5, "warrior": 10, "titan": 12}.get(tier, 10)  # yangi boshlovchi: 5 ta — 7 tasi qo'rqitib, tashlab ketishga olib kelardi
    return max(4, min(n_slots, cap, round(n_slots * frac + 0.01)))


def resolve_slots(
    slots: Sequence[Slot], by_id: dict, allowed: Callable[[object], bool], exclude: Iterable[str] = (), rotate: int = 0
) -> List[Tuple[object, Slot]]:
    """Har slot uchun foydalanuvchiga mos nomzod; hech biri to'g'ri kelmasa — shu mushak uchun ruxsat etilgan boshqa mashq.
    rotate: asosiy (1-) mashq doim bir xil (progressiya kuzatiladi), qolganlari har blokda mos nomzodlar orasida almashadi."""
    banned, used, out = set(exclude), set(), []

    def ok(e) -> bool:
        return e is not None and e.id not in used and e.id not in banned and allowed(e)

    for n, slot in enumerate(slots):
        fits = [by_id[i] for i in slot.ids if ok(by_id.get(i))]
        ex = fits[(rotate % len(fits)) if n and fits else 0] if fits else None
        if ex is None:
            first = next((by_id[i] for i in slot.ids if i in by_id), None)
            if first is not None:
                same = sorted((e for e in by_id.values() if e.primary_muscle == first.primary_muscle and ok(e)),
                              key=lambda e: (e.is_compound != first.is_compound, e.id))
                ex = same[0] if same else None
        if ex is not None:
            used.add(ex.id)
            out.append((ex, slot))
    return out
