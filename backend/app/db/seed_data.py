"""
Boshlang'ich Arxetiplar (Toji, Baki, Guts, CBum) va Asosiy Mashqlar Bazasi.
"""

INITIAL_ARCHETYPES = [
    {
        "id": "toji_fushiguro",
        "name_uz": "Toji Fushiguro (JJK)",
        "name_ru": "Тоджи Фушигуро (JJK)",
        "name_en": "Toji Fushiguro (JJK)",
        "title_uz": "V-Taper & Mutlaq Quruq Kuch (10-12% Yog')",
        "avatar_url": "/archetypes/toji.png",
        "target_body_fat_pct": 11.0,
        "focus_muscles": ["lats", "side_delts", "abs", "upper_chest"],
        "training_style": "explosive_hybrid",
        "diet_strategy": "lean_recomp"
    },
    {
        "id": "guts_berserk",
        "name_uz": "Guts — The Berserker",
        "name_ru": "Гатс — Берсерк",
        "name_en": "Guts — The Berserker",
        "title_uz": "Massiv Kuch & Qalin Orqa (Powerbuilding)",
        "avatar_url": "/archetypes/guts.png",
        "target_body_fat_pct": 14.5,
        "focus_muscles": ["traps", "lower_back", "forearms", "chest", "quads"],
        "training_style": "powerbuilding",
        "diet_strategy": "mass_surplus"
    },
    {
        "id": "baki_hanma",
        "name_uz": "Baki Hanma (Fighter)",
        "name_ru": "Баки Ханма (Боец)",
        "name_en": "Baki Hanma (Fighter)",
        "title_uz": "Funksional Relyef & Jangovar Chidamlilik (8-10% Yog')",
        "avatar_url": "/archetypes/baki.png",
        "target_body_fat_pct": 9.0,
        "focus_muscles": ["abs", "forearms", "calves", "rear_delts", "lats"],
        "training_style": "calisthenics_combat",
        "diet_strategy": "clean_performance"
    },
    {
        "id": "cbum_classic",
        "name_uz": "Chris Bumstead (CBum)",
        "name_ru": "Крис Бамстед (CBum)",
        "name_en": "Chris Bumstead (CBum)",
        "title_uz": "Oltin Era Proporsiyasi & Keng Ko'krak",
        "avatar_url": "/archetypes/cbum.png",
        "target_body_fat_pct": 9.5,
        "focus_muscles": ["upper_chest", "side_delts", "quads", "lats"],
        "training_style": "arnold_split_hypertrophy",
        "diet_strategy": "carb_cycling"
    }
]

INITIAL_EXERCISES = [
    {
        "id": "incline_db_press",
        "name_uz": "Gantel bilan qiya skameykada jim (Incline DB Press)",
        "name_ru": "Жим гантелей на наклонной скамье",
        "name_en": "Incline Dumbbell Bench Press",
        "is_compound": True,
        "primary_muscle": "upper_chest",
        "secondary_muscles": ["front_delts", "triceps"],
        "equipment": "dumbbell",
        "spinal_load": "low",
        "video_webm_url": "https://cdn.peakcoach.ai/exercises/incline_db_press.webm",
        "cues_uz": [
            "1. Skameykani 30 gradusga qo'y (undan balandi yelkaga o'tib ketadi).",
            "2. Kuraklarni birlashtir, ko'krakni oldinga chiqar.",
            "3. Pastga tushirganda 2 sekund ushlab, ko'krakni to'liq cho'z."
        ],
        "cues_ru": [
            "1. Угол скамьи 30 градусов.",
            "2. Сведи лопатки, подай грудь вперед.",
            "3. Опускай под контролем 2 секунды."
        ],
        "cues_en": [
            "1. Set bench to 30-degree incline.",
            "2. Retract scapula, keep chest proud.",
            "3. 2-second controlled eccentric stretch."
        ],
        "swap_options": [
            {"id": "incline_smith_press", "weight_ratio": 1.15},
            {"id": "incline_machine_press", "weight_ratio": 1.20}
        ]
    },
    {
        "id": "weighted_pull_up",
        "name_uz": "Turnikda og'irlik bilan tortinish (Weighted Pull-Up)",
        "name_ru": "Подтягивания с отягощением",
        "name_en": "Weighted Pull-Up",
        "is_compound": True,
        "primary_muscle": "lats",
        "secondary_muscles": ["biceps", "rear_delts", "forearms"],
        "equipment": "bodyweight",
        "spinal_load": "low",
        "video_webm_url": "https://cdn.peakcoach.ai/exercises/weighted_pull_up.webm",
        "cues_uz": [
            "1. Keng qanotlar bilan boshla, yelkani pastga tushir (depressiya).",
            "2. Iyak turnikdan o'tsin, tirsakni cho'ntakka tortgandek harakat qil.",
            "3. Pastda to'liq osilib tur (Dead hang) va qanotni cho'z."
        ],
        "cues_ru": [
            "1. Тяни локти к талии.",
            "2. Подбородок строго выше перекладины.",
            "3. Внизу полная растяжка широчайших."
        ],
        "cues_en": [
            "1. Drive elbows down towards your hips.",
            "2. Clear chin over the bar cleanly.",
            "3. Full active dead hang at the bottom."
        ],
        "swap_options": [
            {"id": "lat_pulldown_wide", "weight_ratio": 1.0},
            {"id": "close_grip_pulldown", "weight_ratio": 1.05}
        ]
    },
    {
        "id": "barbell_deadlift",
        "name_uz": "Klassik Stanoviya tyaga (Barbell Deadlift)",
        "name_ru": "Становая тяга со штангой",
        "name_en": "Conventional Barbell Deadlift",
        "is_compound": True,
        "primary_muscle": "lower_back",
        "secondary_muscles": ["traps", "glutes", "hamstrings", "forearms"],
        "equipment": "barbell",
        "spinal_load": "high",
        "video_webm_url": "https://cdn.peakcoach.ai/exercises/deadlift.webm",
        "cues_uz": [
            "1. Grif oyoq suyagiga (boldirga) tegib tursin.",
            "2. Belni qotir, qorin ichiga nafas olib karkas qil.",
            "3. Polni oyoqlaring bilan itarib uz (shtangani tortma, polni itar)."
        ],
        "cues_ru": [
            "1. Гриф скользит по голени.",
            "2. Жесткий прогиб и внутрибрюшное давление.",
            "3. Толкай пол ногами."
        ],
        "cues_en": [
            "1. Bar drags along your shins.",
            "2. Lock spine in neutral with deep intra-abdominal pressure.",
            "3. Push the floor away through your mid-foot."
        ],
        "swap_options": [
            {"id": "trap_bar_deadlift", "weight_ratio": 1.05},
            {"id": "romanian_deadlift_db", "weight_ratio": 0.65}
        ]
    }
]
