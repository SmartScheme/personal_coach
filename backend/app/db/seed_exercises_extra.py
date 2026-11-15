"""
seed_data.py dagi 20 ta mashqni spetsifikatsiyadagi 80 taga to'ldiradi va
mavjud swap_options'lar ko'rsatayotgan mashqlarni (1-Tap almashtirish) bazaga qo'shadi.
Qator: (id, name_uz, name_ru, name_en, primary_muscle, equipment, is_compound)
"""

_ROWS = [
    # --- seed_data.py swap_options nishonlari ---
    ("incline_machine_press", "Qiya trenajorda jim", "Жим в тренажёре на наклонной", "Incline Machine Press", "upper_chest", "machine", True),
    ("flat_db_press", "Gantel bilan gorizontal jim", "Жим гантелей лёжа", "Flat Dumbbell Press", "chest", "dumbbell", True),
    ("pec_deck_fly", "Pek-dek kapalak", "Бабочка (пек-дек)", "Pec Deck Fly", "chest", "machine", False),
    ("decline_db_press", "Teskari qiya gantel jim", "Жим гантелей на наклонной вниз", "Decline Dumbbell Press", "chest", "dumbbell", True),
    ("lat_pulldown_wide", "Keng tutqichli yuqori blok", "Тяга верхнего блока широким хватом", "Wide Lat Pulldown", "lats", "cable", True),
    ("t_bar_row", "T-gril tortish", "Тяга Т-грифа", "T-Bar Row", "lats", "barbell", True),
    ("chest_supported_row", "Ko'krakka tayanib tortish", "Тяга с упором грудью", "Chest-Supported Row", "lats", "machine", True),
    ("single_arm_db_row", "Bir qo'llab gantel tortish", "Тяга гантели одной рукой", "Single-Arm Dumbbell Row", "lats", "dumbbell", True),
    ("db_pullover", "Gantel pulover", "Пуловер с гантелью", "Dumbbell Pullover", "lats", "dumbbell", False),
    ("cable_lateral_raise", "Blokda yon yelka ko'tarish", "Отведение в кроссовере", "Cable Lateral Raise", "side_delts", "cable", False),
    ("seated_db_shoulder_press", "O'tirib gantel yelka jim", "Жим гантелей сидя", "Seated Dumbbell Shoulder Press", "front_delts", "dumbbell", True),
    ("reverse_pec_deck", "Teskari pek-dek", "Обратные разведения в тренажёре", "Reverse Pec Deck", "rear_delts", "machine", False),
    ("hack_squat_machine", "Hak-skvat trenajori", "Гакк-присед", "Hack Squat Machine", "quads", "machine", True),
    ("leg_press_45", "45° oyoq press", "Жим ногами 45°", "45° Leg Press", "quads", "machine", True),
    ("romanian_deadlift_db", "Gantel rumin stanovoy", "Румынская тяга с гантелями", "Dumbbell Romanian Deadlift", "hamstrings", "dumbbell", True),
    ("seated_leg_curl", "O'tirib oyoq bukish", "Сгибание ног сидя", "Seated Leg Curl", "hamstrings", "machine", False),
    ("sissy_squat", "Sissi skvat", "Сисси-присед", "Sissy Squat", "quads", "bodyweight", False),
    ("incline_db_curl", "Qiya skameykada gantel biseps", "Подъём гантелей на наклонной", "Incline Dumbbell Curl", "biceps", "dumbbell", False),
    ("skull_crusher", "Frantsuz jim (skull crusher)", "Французский жим лёжа", "Skull Crusher", "triceps", "barbell", False),
    ("cable_rope_hammer", "Blokda arqon bilan hammer", "Молотки на блоке с канатом", "Cable Rope Hammer Curl", "forearms", "cable", False),
    ("captain_chair_leg_raise", "Kapitan stulida oyoq ko'tarish", "Подъём ног в упоре", "Captain's Chair Leg Raise", "abs", "bodyweight", False),
    ("russian_twist_weighted", "Og'irlik bilan rus burilishi", "Русские скрутки с весом", "Weighted Russian Twist", "abs", "bodyweight", False),
    # --- qo'shimcha mashqlar ---
    ("incline_barbell_bench", "Qiya skameykada shtanga jim", "Жим штанги на наклонной", "Incline Barbell Bench Press", "upper_chest", "barbell", True),
    ("cable_crossover_low", "Pastdan yuqoriga krossover", "Кроссовер снизу вверх", "Low-to-High Cable Crossover", "upper_chest", "cable", False),
    ("machine_chest_press", "Trenajorda ko'krak jim", "Жим от груди в тренажёре", "Machine Chest Press", "chest", "machine", True),
    ("weighted_push_up", "Og'irlikli otjimaniya", "Отжимания с весом", "Weighted Push-Up", "chest", "bodyweight", True),
    ("pull_up_bodyweight", "Turnikda tortilish", "Подтягивания", "Pull-Up", "lats", "bodyweight", True),
    ("close_grip_pulldown", "V-tutqich bilan tortish", "Тяга V-рукояти к груди", "Close-Grip Pulldown", "lats", "cable", True),
    ("pendlay_row", "Pendlay tortish", "Тяга Пендлея", "Pendlay Row", "lats", "barbell", True),
    ("barbell_shrug", "Shtanga bilan shrags", "Шраги со штангой", "Barbell Shrug", "traps", "barbell", False),
    ("rack_pull", "Rek-pull (stanovoyning yuqori qismi)", "Тяга с плинтов", "Rack Pull", "traps", "barbell", True),
    ("arnold_press", "Arnold jim", "Жим Арнольда", "Arnold Press", "front_delts", "dumbbell", True),
    ("machine_shoulder_press", "Trenajorda yelka jim", "Жим плеч в тренажёре", "Machine Shoulder Press", "front_delts", "machine", True),
    ("plate_front_raise", "Disk bilan oldinga ko'tarish", "Подъём блина перед собой", "Plate Front Raise", "front_delts", "dumbbell", False),
    ("upright_row", "Mexanik tortish (upright row)", "Тяга к подбородку", "Upright Row", "side_delts", "barbell", False),
    ("lean_away_lateral", "Yon tomonga og'ib yelka ko'tarish", "Отведение в наклоне в сторону", "Lean-Away Lateral Raise", "side_delts", "cable", False),
    ("rear_delt_fly_db", "Gantel bilan orqa delta", "Разведения гантелей в наклоне", "Dumbbell Rear Delt Fly", "rear_delts", "dumbbell", False),
    ("band_pull_apart", "Rezina bilan yoyish", "Разведение резинки", "Band Pull-Apart", "rear_delts", "bodyweight", False),
    ("front_squat", "Old skvat", "Фронтальный присед", "Front Squat", "quads", "barbell", True),
    ("bulgarian_split_squat", "Bolgar split-skvat", "Болгарский сплит-присед", "Bulgarian Split Squat", "quads", "dumbbell", True),
    ("walking_lunge", "Yurib bukish (lanj)", "Выпады в ходьбе", "Walking Lunge", "quads", "dumbbell", True),
    ("goblet_squat", "Goblet skvat", "Гоблет-присед", "Goblet Squat", "quads", "dumbbell", True),
    ("lying_leg_curl", "Yotib oyoq bukish", "Сгибание ног лёжа", "Lying Leg Curl", "hamstrings", "machine", False),
    ("good_morning", "Gud-morning", "Наклоны со штангой", "Good Morning", "hamstrings", "barbell", True),
    ("hip_thrust", "Xip-trast (son ko'prigi)", "Ягодичный мостик со штангой", "Barbell Hip Thrust", "hamstrings", "barbell", True),
    ("glute_ham_raise", "Glute-ham ko'tarish", "Гиперэкстензия GHR", "Glute-Ham Raise", "hamstrings", "bodyweight", False),
    ("standing_calf_raise", "Tik turib boldir ko'tarish", "Подъём на носки стоя", "Standing Calf Raise", "calves", "machine", False),
    ("seated_calf_raise", "O'tirib boldir ko'tarish", "Подъём на носки сидя", "Seated Calf Raise", "calves", "machine", False),
    ("trap_bar_deadlift", "Trap-bar stanovoy", "Становая в трэп-грифе", "Trap-Bar Deadlift", "lower_back", "barbell", True),
    ("sumo_deadlift", "Sumo stanovoy", "Становая тяга сумо", "Sumo Deadlift", "lower_back", "barbell", True),
    ("back_extension", "Giperekstenziya", "Гиперэкстензия", "Back Extension", "lower_back", "bodyweight", False),
    ("ez_bar_curl", "EZ-gril biseps", "Подъём EZ-грифа на бицепс", "EZ-Bar Curl", "biceps", "barbell", False),
    ("preacher_curl", "Skott skameykasida biseps", "Сгибания на скамье Скотта", "Preacher Curl", "biceps", "machine", False),
    ("close_grip_bench", "Tor tutqichli jim", "Жим узким хватом", "Close-Grip Bench Press", "triceps", "barbell", True),
    ("overhead_tricep_extension", "Boshdan yuqorida triseps", "Французский жим на блоке", "Overhead Triceps Extension", "triceps", "cable", False),
    ("triceps_dips", "Triseps brusya", "Отжимания на брусьях (трицепс)", "Triceps Dips", "triceps", "bodyweight", True),
    ("wrist_curl", "Bilak bukish", "Сгибание запястий", "Wrist Curl", "forearms", "barbell", False),
    ("farmer_walk", "Fermer yurishi", "Прогулка фермера", "Farmer's Walk", "forearms", "dumbbell", True),
    ("cable_crunch", "Blokda press burish", "Скручивания на блоке", "Cable Crunch", "abs", "cable", False),
    ("ab_wheel_rollout", "G'ildirak bilan press", "Ролик для пресса", "Ab Wheel Rollout", "abs", "bodyweight", False),
    # --- uyda (jihozsiz) shug'ullanuvchilar uchun ---
    ("bodyweight_squat", "O'z vazn bilan skvat", "Приседания без веса", "Bodyweight Squat", "quads", "bodyweight", True),
    ("reverse_lunge_bw", "Orqaga lanj (o'z vazn)", "Обратные выпады", "Bodyweight Reverse Lunge", "quads", "bodyweight", True),
    ("glute_bridge", "Dumba ko'prigi", "Ягодичный мостик", "Glute Bridge", "hamstrings", "bodyweight", False),
    ("single_leg_rdl_bw", "Bir oyoqda rumin tortish", "Румынская тяга на одной ноге", "Single-Leg Romanian Deadlift", "hamstrings", "bodyweight", True),
    ("pike_push_up", "Pike otjimaniya (yelka uchun)", "Отжимания пайк", "Pike Push-Up", "front_delts", "bodyweight", True),
    ("inverted_row", "Gorizontal tortilish (avstraliya)", "Австралийские подтягивания", "Inverted Row", "lats", "bodyweight", True),
    ("single_leg_calf_raise", "Bir oyoqda boldir ko'tarish", "Подъём на носок на одной ноге", "Single-Leg Calf Raise", "calves", "bodyweight", False),
    ("push_up", "Poldan otjimaniya", "Отжимания от пола", "Push-Up", "chest", "bodyweight", True),
    ("plank", "Planka", "Планка", "Plank", "abs", "bodyweight", False),
]

_HIGH_SPINAL = {"front_squat", "good_morning", "rack_pull", "trap_bar_deadlift", "sumo_deadlift", "pendlay_row", "t_bar_row", "romanian_deadlift_db"}
_MEDIUM_SPINAL = {"walking_lunge", "bulgarian_split_squat", "arnold_press", "hack_squat_machine", "hip_thrust", "farmer_walk", "upright_row"}

# Mushak guruhi bo'yicha umumiy texnika ko'rsatmalari (uz / ru / en)
_CUES = {
    "chest": (["1. Kuraklarni birlashtir.", "2. Pastki nuqtada cho'zilishni his qil.", "3. Yuqorida ko'krakni qisib ber."],
              ["1. Своди лопатки.", "2. Растяжение в нижней точке.", "3. Сжимай грудь вверху."],
              ["1. Retract scapula.", "2. Feel the stretch at the bottom.", "3. Squeeze the chest at the top."]),
    "upper_chest": (["1. Skameyka 30° da.", "2. Tirsaklarni 45° da tut.", "3. Yuqorida ko'krakni qisib ber."],
                    ["1. Угол скамьи 30°.", "2. Локти под 45°.", "3. Сжимай верх груди."],
                    ["1. 30° incline.", "2. Elbows at 45°.", "3. Squeeze the upper chest."]),
    "lats": (["1. Tirsak bilan torting, bilak bilan emas.", "2. Pastki nuqtada to'liq cho'zil.", "3. Beldan aldamasdan ishla."],
             ["1. Тяни локтем, не кистью.", "2. Полная растяжка внизу.", "3. Без читинга корпусом."],
             ["1. Pull with the elbows, not the hands.", "2. Full stretch at the bottom.", "3. No body swing."]),
    "traps": (["1. Yelkani quloqqa ko'tar.", "2. Yuqorida 1 soniya ushla.", "3. Boshni aylantirma."],
              ["1. Тяни плечи к ушам.", "2. Задержка 1 сек вверху.", "3. Без вращения головой."],
              ["1. Shrug straight up.", "2. Hold 1s at the top.", "3. Don't roll the neck."]),
    "lower_back": (["1. Bel neytral holatda.", "2. Chanoqdan egil.", "3. Yukni oyoqlar bilan itar."],
                   ["1. Поясница нейтральна.", "2. Наклон от таза.", "3. Жми ногами в пол."],
                   ["1. Neutral spine.", "2. Hinge at the hips.", "3. Drive through the floor."]),
    "front_delts": (["1. Qorin va dumbani tarang tut.", "2. Tirsaklar biroz oldinda.", "3. Yuqorida to'liq cho'zma."],
                    ["1. Пресс и ягодицы напряжены.", "2. Локти чуть впереди.", "3. Не переразгибай локти."],
                    ["1. Brace core and glutes.", "2. Elbows slightly forward.", "3. Don't hyperextend at lockout."]),
    "side_delts": (["1. Tirsakni kaftdan yuqori tut.", "2. Yelka chizig'igacha ko'tar.", "3. Sekin tushir."],
                   ["1. Локоть выше кисти.", "2. Поднимай до уровня плеч.", "3. Медленный негатив."],
                   ["1. Elbow above the wrist.", "2. Raise to shoulder height.", "3. Slow negative."]),
    "rear_delts": (["1. Ko'krakni biroz oldinga egib tur.", "2. Tirsaklarni yon tomonga yoy.", "3. Yuqorida qisib ber."],
                   ["1. Лёгкий наклон корпуса.", "2. Разводи локти в стороны.", "3. Пиковое сокращение."],
                   ["1. Slight torso hinge.", "2. Flare the elbows out.", "3. Peak contraction."]),
    "biceps": (["1. Tirsaklar tanaga yaqin.", "2. Tebranmasdan ko'tar.", "3. Pastda to'liq cho'zil."],
               ["1. Локти прижаты.", "2. Без раскачки.", "3. Полная растяжка внизу."],
               ["1. Elbows pinned.", "2. No swinging.", "3. Full stretch at the bottom."]),
    "triceps": (["1. Tirsaklar qimirlamasin.", "2. Pastda to'liq yoz.", "3. Sekin qayt."],
                ["1. Локти неподвижны.", "2. Полное разгибание.", "3. Медленный возврат."],
                ["1. Elbows locked in place.", "2. Full lockout.", "3. Controlled return."]),
    "forearms": (["1. Tutishni mahkam ushla.", "2. Bilakni to'liq harakatlantir.", "3. Tez emas, nazorat bilan."],
                 ["1. Крепкий хват.", "2. Полная амплитуда.", "3. Под контролем."],
                 ["1. Strong grip.", "2. Full range of motion.", "3. Controlled tempo."]),
    "quads": (["1. Tizzalar oyoq uchi yo'nalishida.", "2. Tovonga tayan.", "3. Pastda chuqur o'tir."],
              ["1. Колени по линии носков.", "2. Опора на пятки.", "3. Глубокая амплитуда."],
              ["1. Knees track over toes.", "2. Drive through the heels.", "3. Hit full depth."]),
    "hamstrings": (["1. Chanoqni orqaga surib egil.", "2. Orqa son cho'zilishini his qil.", "3. Orqani tekis tut."],
                   ["1. Таз назад при наклоне.", "2. Чувствуй растяжку бицепса бедра.", "3. Спина прямая."],
                   ["1. Push the hips back.", "2. Feel the hamstring stretch.", "3. Keep the back flat."]),
    "calves": (["1. Pastda to'liq cho'zil.", "2. Yuqorida 1 soniya ushla.", "3. Sakramasdan ishla."],
               ["1. Полная растяжка внизу.", "2. Пауза 1 сек вверху.", "3. Без отскока."],
               ["1. Full stretch at the bottom.", "2. Pause 1s at the top.", "3. No bouncing."]),
    "abs": (["1. Qorinni ichga tort.", "2. Beldan emas, qorindan ishla.", "3. Nafasni nazorat qil."],
            ["1. Втягивай живот.", "2. Работай прессом, не поясницей.", "3. Контролируй дыхание."],
            ["1. Brace the abs.", "2. Curl with the abs, not the lower back.", "3. Control your breathing."]),
}


def _build() -> list:
    out = []
    for ex_id, uz, ru, en, muscle, equipment, compound in _ROWS:
        cues_uz, cues_ru, cues_en = _CUES[muscle]
        out.append({
            "id": ex_id,
            "name_uz": uz, "name_ru": ru, "name_en": en,
            "is_compound": compound,
            "primary_muscle": muscle,
            "secondary_muscles": [],
            "equipment": equipment,
            "spinal_load": "high" if ex_id in _HIGH_SPINAL else "medium" if ex_id in _MEDIUM_SPINAL else "low",
            "video_webm_url": f"https://cdn.peakcoach.ai/exercises/{ex_id}.webm",
            "cues_uz": cues_uz, "cues_ru": cues_ru, "cues_en": cues_en,
            "swap_options": [],
        })
    return out


EXTRA_EXERCISES = _build()

# Universal "tana maqsadlari" (ayol va erkaklar uchun). id'lar o'zgarmaydi (mavjud ma'lumotlar buzilmasin), nomlar yangilanadi.
ARCHETYPE_RENAMES = {
    "toji_fushiguro": {"name_uz": "Atletik V-shakl", "name_ru": "Атлетический V-силуэт", "name_en": "Lean Athlete", "title_uz": "Keng yelka, ingichka bel, quruq kuch (10-12% yog')"},
    "guts_berserk": {"name_uz": "Kuch va massa", "name_ru": "Сила и масса", "name_en": "Strength & Mass", "title_uz": "Og'ir bazaviy mashqlar, qalin orqa va kuchli oyoqlar"},
    "baki_hanma": {"name_uz": "Funksional jangchi", "name_ru": "Функциональный боец", "name_en": "Functional Fighter", "title_uz": "Funksional kuch, chidamlilik va kesilgan press"},
    "cbum_classic": {"name_uz": "Klassik estetika", "name_ru": "Классическая эстетика", "name_en": "Classic Aesthetic", "title_uz": "Klassik proporsiya: keng yelka, ko'krak, yuqori hajm"},
    "fight_club": {"name_uz": "Quruq relyef", "name_ru": "Сухой рельеф", "name_en": "Shredded Lean", "title_uz": "Yog'ni kamaytirish, kesilgan relyef va 12 000 qadam"},
}

EXTRA_ARCHETYPES = [
    {
        "id": "fight_club",
        "name_uz": "Quruq relyef", "name_ru": "Сухой рельеф", "name_en": "Shredded Lean",
        "title_uz": "Yog'ni kamaytirish, kesilgan relyef va 12 000 qadam",
        "avatar_url": "/physiques/fight_club.svg",
        "target_body_fat_pct": 10.0,
        "focus_muscles": ["abs", "upper_chest", "side_delts", "lats"],
        "training_style": "high_intensity_circuit",
        "diet_strategy": "aggressive_cut",
    },
    {
        "id": "athletic_hourglass",
        "name_uz": "Atletik qum soati", "name_ru": "Атлетические песочные часы", "name_en": "Athletic Hourglass",
        "title_uz": "Yelka–bel–son nisbati: kuchli oyoqlar va dumba, tor bel",
        "avatar_url": "/physiques/athletic_hourglass.svg",
        "target_body_fat_pct": 22.0,
        "focus_muscles": ["quads", "hamstrings", "side_delts", "abs"],
        "training_style": "lower_body_emphasis",
        "diet_strategy": "balanced_recomp",
    },
    {
        "id": "toned_lean",
        "name_uz": "Tonusli va ozg'in", "name_ru": "Подтянутая и стройная", "name_en": "Toned & Lean",
        "title_uz": "Yengil relyef, kuchli core, energiya va chidamlilik",
        "avatar_url": "/physiques/toned_lean.svg",
        "target_body_fat_pct": 20.0,
        "focus_muscles": ["abs", "quads", "lats", "front_delts"],
        "training_style": "full_body_high_reps",
        "diet_strategy": "mild_deficit",
    },
]
