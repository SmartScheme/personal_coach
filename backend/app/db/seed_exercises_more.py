"""free-exercise-db (Unlicense) dan saralangan qo'shimcha mashqlar: dublikat va xavfli/ekzotik mashqlarsiz.
Nomlar zal tilida qo'lda to'g'rilangan; ko'rsatmalar AI bilan yozilib, tekshirildi. Rasmlar: webapp/public/exercises/<id>/0.jpg, 1.jpg."""

MORE_EXERCISES = [
 {
  "id": "barbell_walking_lunge",
  "name_uz": "Shtanga bilan yurib vypad",
  "name_ru": "Выпады с штангой ходьбой",
  "name_en": "Barbell Walking Lunge",
  "primary_muscle": "quads",
  "secondary_muscles": [
   "calves",
   "hamstrings"
  ],
  "equipment": "barbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Orqa yelkangizda shtangani barqaror tuting",
   "2. Oldingi oyog'ingiz to'liq yerga tegsin",
   "3. Tizzangiz oyoq barmoqlaridan oldinda bo'lmasin"
  ],
  "cues_ru": [
   "1. Удерживайте штангу на плечах устойчиво",
   "2. Передняя нога полностью касается пола",
   "3. Колено не выходит за пальцы ноги вперед"
  ],
  "cues_en": [
   "1. Keep barbell stable on upper back",
   "2. Front foot flat on the ground",
   "3. Knee stays behind toes"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "bench_dips",
  "name_uz": "Skameykaga tayanib otjimaniya (tritseps)",
  "name_ru": "Отжимания на скамье на трицепс",
  "name_en": "Bench Dips",
  "primary_muscle": "triceps",
  "secondary_muscles": [
   "chest",
   "front_delts"
  ],
  "equipment": "bodyweight",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Qo'llar yelkadan kenglikda stulga tayanadi",
   "2. Elbalarni tanaga yaqin tuting",
   "3. Tana pastga tushganda tirsak 90° dan kam ochilsin"
  ],
  "cues_ru": [
   "1. Руки на ширине плеч на скамье",
   "2. Локти держите близко к телу",
   "3. Опускайтесь до угла локтя чуть меньше 90°"
  ],
  "cues_en": [
   "1. Hands shoulder-width on bench edge",
   "2. Keep elbows close to body",
   "3. Lower until elbows ~90° bend"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "box_squat",
  "name_uz": "Qutiga o'tirib skvat (box squat)",
  "name_ru": "Приседания на коробку",
  "name_en": "Box Squat",
  "primary_muscle": "quads",
  "secondary_muscles": [
   "hamstrings",
   "calves",
   "lower_back"
  ],
  "equipment": "barbell",
  "is_compound": True,
  "spinal_load": "high",
  "cues_uz": [
   "1. Barni elkangizga qo'ying, orqada quti bor",
   "2. Tizzalarni bukib, qutiga o'tiring",
   "3. Tizzalarni oldinga chiqarmaslikka harakat qiling"
  ],
  "cues_ru": [
   "1. Штанга на плечах, коробка сзади",
   "2. Сядьте на коробку, сгибая колени",
   "3. Не выпускайте колени вперед"
  ],
  "cues_en": [
   "1. Bar on shoulders, box behind",
   "2. Sit back onto box bending knees",
   "3. Avoid knees moving too far forward"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "cable_chest_press",
  "name_uz": "Blokda ko'krak jimi",
  "name_ru": "Жим груди на кабеле",
  "name_en": "Cable Chest Press",
  "primary_muscle": "chest",
  "secondary_muscles": [
   "front_delts",
   "triceps"
  ],
  "equipment": "cable",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Tutqichlarni ko'krak darajasida ushlang",
   "2. Qo'llarni to'liq cho'zing, elkalarni siqib",
   "3. Harakatni nazorat bilan bajaring"
  ],
  "cues_ru": [
   "1. Рукоятки на уровне груди",
   "2. Полностью выпрямляйте руки, сведите лопатки",
   "3. Контролируйте движение"
  ],
  "cues_en": [
   "1. Hold handles at chest height",
   "2. Fully extend arms, retract shoulders",
   "3. Perform movement with control"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "cable_crossover",
  "name_uz": "Krossover (yuqoridan pastga)",
  "name_ru": "Кроссовер на кабеле",
  "name_en": "Cable Crossover",
  "primary_muscle": "chest",
  "secondary_muscles": [
   "front_delts"
  ],
  "equipment": "cable",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Kabelni yuqori pozitsiyaga qo'ying",
   "2. Qo'llarni yon tomonga yoying, tirsak egilgan",
   "3. Qo'llarni oldinga tortib, ko'krakni siqib"
  ],
  "cues_ru": [
   "1. Поставьте блоки высоко",
   "2. Руки разводите в стороны с согнутыми локтями",
   "3. Сводите руки перед собой, сжимая грудь"
  ],
  "cues_en": [
   "1. Set pulleys high",
   "2. Spread arms wide with bent elbows",
   "3. Pull hands forward, squeeze chest"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "cable_preacher_curl",
  "name_uz": "Blokda Skott skameykasida biseps",
  "name_ru": "Сгибание на бицепс на скамье Скотта в блоке",
  "name_en": "Cable Preacher Curl",
  "primary_muscle": "biceps",
  "secondary_muscles": [
   "forearms"
  ],
  "equipment": "cable",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Qo'lni skameykaga mahkam qo'ying",
   "2. Qo'lni to'liq egib ko'taring",
   "3. Bicepsni siqib ushlang"
  ],
  "cues_ru": [
   "1. Руку на скамье Скотта",
   "2. Полностью согните руку",
   "3. Сожмите бицепс в верхней точке"
  ],
  "cues_en": [
   "1. Place arm on preacher bench",
   "2. Fully curl the arm up",
   "3. Squeeze biceps at top"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "cable_overhead_triceps",
  "name_uz": "Arqon bilan bosh ustidan tritseps",
  "name_ru": "Разгибание трицепса с канатом над головой",
  "name_en": "Cable Rope Overhead Triceps Extension",
  "primary_muscle": "triceps",
  "secondary_muscles": [],
  "equipment": "cable",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Qo'llarni bosh ustida tuting",
   "2. Elbalarni boshga yaqin tuting",
   "3. Tritsepsni siqib cho'zing"
  ],
  "cues_ru": [
   "1. Руки над головой",
   "2. Локти прижаты к голове",
   "3. Сожмите трицепс при разгибании"
  ],
  "cues_en": [
   "1. Hold hands overhead",
   "2. Keep elbows close to head",
   "3. Squeeze triceps to extend"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "cable_shoulder_press",
  "name_uz": "Blokda yelka jimi",
  "name_ru": "Жим плечами на блоках",
  "name_en": "Cable Shoulder Press",
  "primary_muscle": "front_delts",
  "secondary_muscles": [
   "triceps"
  ],
  "equipment": "cable",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Qo'llarni yelkada tuting",
   "2. Qo'lni to'liq cho'zib, yuqoriga bosim bering",
   "3. Orqa va boshni tekis tuting"
  ],
  "cues_ru": [
   "1. Руки держите на уровне плеч",
   "2. Полностью выпрямляйте руки вверх",
   "3. Спину и голову держите ровно"
  ],
  "cues_en": [
   "1. Hold hands at shoulder height",
   "2. Fully extend arms overhead",
   "3. Keep back and head upright"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "calf_press_machine",
  "name_uz": "Trenajorda boldir pressi",
  "name_ru": "Жим на икры в тренажёре",
  "name_en": "Calf Press",
  "primary_muscle": "calves",
  "secondary_muscles": [],
  "equipment": "machine",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Oyoq barmoqlarini platformaga qo'ying",
   "2. Tizzalarni biroz egilgan holda tuting",
   "3. Oyoq barmoqlari bilan bosim bering"
  ],
  "cues_ru": [
   "1. Поставьте носки на платформу",
   "2. Колени слегка согнуты",
   "3. Жмите через носки"
  ],
  "cues_en": [
   "1. Place toes on platform",
   "2. Keep knees slightly bent",
   "3. Press through toes"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "calf_press_leg_press",
  "name_uz": "Leg pressda boldir ko'tarish",
  "name_ru": "Жим на икры на жим ногами",
  "name_en": "Calf Press On The Leg Press Machine",
  "primary_muscle": "calves",
  "secondary_muscles": [],
  "equipment": "machine",
  "is_compound": False,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Oyoqlar platformada yelkadan kenglikda",
   "2. Tizzalarni to'liq cho'zmang",
   "3. Oyoq barmoqlari bilan bosim bering"
  ],
  "cues_ru": [
   "1. Ноги на платформе на ширине плеч",
   "2. Не выпрямляйте колени полностью",
   "3. Жмите через носки"
  ],
  "cues_en": [
   "1. Feet shoulder-width on platform",
   "2. Do not lock knees",
   "3. Press through toes"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "chin_up",
  "name_uz": "Teskari ushlab tortilish (chin-up)",
  "name_ru": "Подтягивания обратным хватом",
  "name_en": "Chin-Up",
  "primary_muscle": "lats",
  "secondary_muscles": [
   "biceps",
   "forearms"
  ],
  "equipment": "bodyweight",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Qo'llarni yelkadan torroq tuting",
   "2. Ko'krakni oldinga chiqarib torting",
   "3. Tana to'g'ri va qattiq bo'lsin"
  ],
  "cues_ru": [
   "1. Хват уже плеч",
   "2. Грудь вперед при подтягивании",
   "3. Тело прямое и напряженное"
  ],
  "cues_en": [
   "1. Grip narrower than shoulders",
   "2. Pull chest forward",
   "3. Keep body tight and straight"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "close_grip_ez_press",
  "name_uz": "EZ-shtanga bilan tor jim",
  "name_ru": "Жим EZ-штанги узким хватом",
  "name_en": "Close-Grip EZ-Bar Press",
  "primary_muscle": "triceps",
  "secondary_muscles": [
   "chest",
   "front_delts"
  ],
  "equipment": "barbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Tirsaklarni tanaga yaqin tuting",
   "2. Barni pastki ko‘krakka tushiring",
   "3. Tirsaklarni cho‘zib, barni yuqoriga bosing"
  ],
  "cues_ru": [
   "1. Локти прижаты к корпусу",
   "2. Опускайте штангу к нижней части груди",
   "3. Выпрямляйте локти, жмите штангу вверх"
  ],
  "cues_en": [
   "1. Keep elbows close to torso",
   "2. Lower bar to lower chest",
   "3. Extend elbows to press bar up"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "close_grip_ez_curl",
  "name_uz": "EZ-shtanga bilan tor biseps",
  "name_ru": "Сгибание EZ-штанги узким хватом",
  "name_en": "Close-Grip EZ Bar Curl",
  "primary_muscle": "biceps",
  "secondary_muscles": [
   "forearms"
  ],
  "equipment": "barbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Tirsaklarni tanaga yaqin tuting",
   "2. Faqat bilakni egib, bicepsni siqib oling",
   "3. Harakatni sekin va nazorat bilan bajaring"
  ],
  "cues_ru": [
   "1. Локти прижаты к корпусу",
   "2. Сгибайте только предплечья, напрягайте бицепс",
   "3. Выполняйте движение медленно и контролируемо"
  ],
  "cues_en": [
   "1. Keep elbows close to torso",
   "2. Curl forearms only, squeeze biceps",
   "3. Perform movement slow and controlled"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "close_grip_barbell_curl",
  "name_uz": "Shtanga bilan tor ushlab biseps",
  "name_ru": "Сгибание штанги узким хватом стоя",
  "name_en": "Close-Grip Standing Barbell Curl",
  "primary_muscle": "biceps",
  "secondary_muscles": [
   "forearms"
  ],
  "equipment": "barbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Tirsaklarni tanaga yaqin tuting",
   "2. Faqat bilakni egib, bicepsni siqib oling",
   "3. Orqani egmang, harakatni nazorat qiling"
  ],
  "cues_ru": [
   "1. Локти прижаты к корпусу",
   "2. Сгибайте только предплечья, напрягайте бицепс",
   "3. Не сгибайте спину, контролируйте движение"
  ],
  "cues_en": [
   "1. Keep elbows close to torso",
   "2. Curl forearms only, squeeze biceps",
   "3. Avoid back bending, control movement"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "concentration_curl",
  "name_uz": "Konsentratsiyali biseps",
  "name_ru": "Сгибание на бицепс концентрированное",
  "name_en": "Concentration Curls",
  "primary_muscle": "biceps",
  "secondary_muscles": [
   "forearms"
  ],
  "equipment": "dumbbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Qo‘lni tizzaga tayang",
   "2. Faqat bilakni egib, bicepsni siqib oling",
   "3. Harakatni sekin va nazorat bilan bajaring"
  ],
  "cues_ru": [
   "1. Опирайте руку на бедро",
   "2. Сгибайте только предплечья, напрягайте бицепс",
   "3. Выполняйте движение медленно и контролируемо"
  ],
  "cues_en": [
   "1. Rest arm on thigh",
   "2. Curl forearms only, squeeze biceps",
   "3. Perform movement slow and controlled"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "decline_barbell_bench",
  "name_uz": "Pastga qiya skameykada shtanga jim",
  "name_ru": "Жим штанги на наклонной скамье вниз головой",
  "name_en": "Decline Barbell Bench Press",
  "primary_muscle": "chest",
  "secondary_muscles": [
   "front_delts",
   "triceps"
  ],
  "equipment": "barbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Oyoqlarni skameyka oxirida mahkamlang",
   "2. Barni ko‘krak past qismiga sekin tushiring",
   "3. Qo‘llar 90° burchakda bo‘lsin"
  ],
  "cues_ru": [
   "1. Зафиксируйте ноги на скамье",
   "2. Опускайте штангу к нижней части груди",
   "3. Локти под углом 90°"
  ],
  "cues_en": [
   "1. Secure legs at bench end",
   "2. Lower bar slowly to lower chest",
   "3. Keep arms at 90° angle"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "decline_smith_press",
  "name_uz": "Smitda pastga qiya jim",
  "name_ru": "Жим в Смите на наклонной скамье вниз головой",
  "name_en": "Decline Smith Press",
  "primary_muscle": "chest",
  "secondary_muscles": [
   "front_delts",
   "triceps"
  ],
  "equipment": "machine",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Qo‘llar yelkadan kengroq tuting",
   "2. Barni ko‘krak pastiga sekin tushiring",
   "3. Elbalarni egib barni ko‘tarish"
  ],
  "cues_ru": [
   "1. Хват шире плеч",
   "2. Опускайте штангу к нижней части груди",
   "3. Сгибайте локти при подъёме"
  ],
  "cues_en": [
   "1. Grip wider than shoulders",
   "2. Lower bar to lower chest",
   "3. Bend elbows to press up"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "dip_machine",
  "name_uz": "Brus trenajyori (tritseps)",
  "name_ru": "Тренажёр для отжиманий на брусьях",
  "name_en": "Dip Machine",
  "primary_muscle": "triceps",
  "secondary_muscles": [
   "chest",
   "front_delts"
  ],
  "equipment": "machine",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Tutqichlarni mahkam ushlang",
   "2. Elbalarni yonlarga yopishtiring",
   "3. Qo‘llarni cho‘zib ko‘tariling"
  ],
  "cues_ru": [
   "1. Крепко держитесь за ручки",
   "2. Локти прижаты к корпусу",
   "3. Выпрямляйте руки при подъёме"
  ],
  "cues_en": [
   "1. Grip handles firmly",
   "2. Keep elbows close to body",
   "3. Extend arms to lift"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_alternate_curl",
  "name_uz": "Gantel bilan navbatma-navbat biseps",
  "name_ru": "Подъем гантелей на бицепс поочередно",
  "name_en": "Dumbbell Alternate Bicep Curl",
  "primary_muscle": "biceps",
  "secondary_muscles": [
   "forearms"
  ],
  "equipment": "dumbbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Elbongizni tanangizga yaqin tuting",
   "2. Qo'llarni burib, bicepsni siqib ko'taring",
   "3. Harakatni sekin va nazoratda bajaring"
  ],
  "cues_ru": [
   "1. Локти прижмите к туловищу",
   "2. Поворачивайте кисть и напрягайте бицепс",
   "3. Выполняйте движение медленно и контролируемо"
  ],
  "cues_en": [
   "1. Keep elbows close to torso",
   "2. Rotate palms and squeeze biceps",
   "3. Move slowly with control"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_bench_neutral",
  "name_uz": "Neytral ushlab gantel jim",
  "name_ru": "Жим гантелей на скамье нейтральным хватом",
  "name_en": "Dumbbell Bench Press with Neutral Grip",
  "primary_muscle": "chest",
  "secondary_muscles": [
   "front_delts",
   "triceps"
  ],
  "equipment": "dumbbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Qo'llar bir-biriga qaragan holda tuting",
   "2. Elbalarni yon tomonga pastga tushiring",
   "3. Harakatni nazorat bilan bajaring"
  ],
  "cues_ru": [
   "1. Хват ладонями друг к другу",
   "2. Опускайте локти в стороны",
   "3. Контролируйте движение при жиме"
  ],
  "cues_en": [
   "1. Palms facing each other grip",
   "2. Lower elbows out to sides",
   "3. Control the movement carefully"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_bicep_curl",
  "name_uz": "Gantel bilan biseps",
  "name_ru": "Подъем гантелей на бицепс",
  "name_en": "Dumbbell Bicep Curl",
  "primary_muscle": "biceps",
  "secondary_muscles": [
   "forearms"
  ],
  "equipment": "dumbbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Elbongizni tanangizga yaqin tuting",
   "2. Qo'llarni burib bicepsni siqib ko'taring",
   "3. Harakatni sekin va nazoratda bajaring"
  ],
  "cues_ru": [
   "1. Локти прижмите к туловищу",
   "2. Поворачивайте кисти и напрягайте бицепс",
   "3. Выполняйте движение медленно и контролируемо"
  ],
  "cues_en": [
   "1. Keep elbows close to torso",
   "2. Rotate palms and squeeze biceps",
   "3. Move slowly with control"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_floor_press",
  "name_uz": "Polda yotib gantel jim",
  "name_ru": "Жим гантелей лежа на полу",
  "name_en": "Dumbbell Floor Press",
  "primary_muscle": "triceps",
  "secondary_muscles": [
   "chest",
   "front_delts"
  ],
  "equipment": "dumbbell",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Yerdagi bosqichda gantellarni ko'taring",
   "2. Elbalarni tanaga yaqin tuting yoki yon tomonga buring",
   "3. Qo'llarni to'liq cho'zib press qiling"
  ],
  "cues_ru": [
   "1. Лягте на пол и поднимите гантели вверх",
   "2. Локти держите близко к телу или в стороны",
   "3. Полностью выпрямляйте руки при жиме"
  ],
  "cues_en": [
   "1. Lie on floor and press dumbbells up",
   "2. Keep elbows tucked or flared",
   "3. Fully extend arms at top"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_flyes",
  "name_uz": "Gantel bilan razvodka (yotib)",
  "name_ru": "Разводка гантелей лежа",
  "name_en": "Dumbbell Flyes",
  "primary_muscle": "chest",
  "secondary_muscles": [],
  "equipment": "dumbbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Elbalarni biroz bukib keng yoying",
   "2. Gantellarni ko'krak oldida birlashtiring",
   "3. Harakatni sekin va nazoratda bajaring"
  ],
  "cues_ru": [
   "1. Локти слегка согнуты, разводите руки в стороны",
   "2. Сведите гантели перед грудью",
   "3. Двигайтесь медленно и контролируемо"
  ],
  "cues_en": [
   "1. Slightly bend elbows, open arms wide",
   "2. Bring dumbbells together in front",
   "3. Move slowly with control"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_incline_row",
  "name_uz": "Qiya skameykada yotib gantel tyaga",
  "name_ru": "Тяга гантелей лежа на наклонной скамье",
  "name_en": "Dumbbell Incline Row",
  "primary_muscle": "lats",
  "secondary_muscles": [
   "biceps",
   "forearms",
   "front_delts"
  ],
  "equipment": "dumbbell",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Yelkalarni orqaga torting",
   "2. Elbalarni bukib gantellarni yon tomonga torting",
   "3. Harakatni nazorat bilan bajaring"
  ],
  "cues_ru": [
   "1. Сведите лопатки вместе",
   "2. Согните локти и тяните гантели к боку",
   "3. Контролируйте движение"
  ],
  "cues_en": [
   "1. Retract shoulder blades",
   "2. Bend elbows, pull dumbbells to sides",
   "3. Control the movement"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_lunge",
  "name_uz": "Gantel bilan vypad",
  "name_ru": "Выпады с гантелями",
  "name_en": "Dumbbell Lunges",
  "primary_muscle": "quads",
  "secondary_muscles": [
   "calves",
   "hamstrings"
  ],
  "equipment": "dumbbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Torsoni tik tuting, oldinga qadam tashlang",
   "2. Tizzangiz oyoq barmoqlaridan oldinga chiqmasin",
   "3. Orqa oyog'ingizni tizzadan bukib pastga tushiring"
  ],
  "cues_ru": [
   "1. Держите корпус прямо, шагайте вперед",
   "2. Колено не выходит за носок",
   "3. Сгибайте заднюю ногу в колене"
  ],
  "cues_en": [
   "1. Keep torso upright, step forward",
   "2. Knee does not pass toes",
   "3. Bend back knee lowering down"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_one_arm_shoulder_press",
  "name_uz": "Bir qo'lda gantel bilan yelka jimi",
  "name_ru": "Одноручной жим гантели над головой",
  "name_en": "Dumbbell One-Arm Shoulder Press",
  "primary_muscle": "front_delts",
  "secondary_muscles": [
   "triceps"
  ],
  "equipment": "dumbbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Gantelni yelka darajasiga ko'taring",
   "2. Qo'lni to'liq cho'zib press qiling",
   "3. Harakatni sekin va nazoratda bajaring"
  ],
  "cues_ru": [
   "1. Поднимите гантель до уровня плеч",
   "2. Полностью выпрямите руку при жиме",
   "3. Контролируйте движение"
  ],
  "cues_en": [
   "1. Raise dumbbell to shoulder height",
   "2. Fully extend arm overhead",
   "3. Move slowly with control"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_one_arm_triceps_ext",
  "name_uz": "Bir qo'lda gantel bilan fransuzcha jim",
  "name_ru": "Разгибание трицепса одной рукой с гантелью",
  "name_en": "Dumbbell One-Arm Triceps Extension",
  "primary_muscle": "triceps",
  "secondary_muscles": [],
  "equipment": "dumbbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Qo‘lni bosh ustida to‘g‘ri tuting",
   "2. Bilakni oldinga burang, palma oldinga qarasin",
   "3. Qo‘lni pastga va yuqoriga cho‘zing"
  ],
  "cues_ru": [
   "1. Руку держите прямо над головой",
   "2. Поверните кисть ладонью вперёд",
   "3. Разгибайте руку вверх и вниз"
  ],
  "cues_en": [
   "1. Keep arm straight overhead",
   "2. Rotate wrist so palm faces forward",
   "3. Extend arm up and down slowly"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_rear_lunge",
  "name_uz": "Gantel bilan orqaga vypad",
  "name_ru": "Обратный выпад с гантелями",
  "name_en": "Dumbbell Rear Lunge",
  "primary_muscle": "quads",
  "secondary_muscles": [
   "calves",
   "hamstrings"
  ],
  "equipment": "dumbbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Tana to‘g‘ri, gantellar yoningizda",
   "2. Orqaga qadam tashlab tizzani buking",
   "3. Old tizzani oyoq barmoqlaridan oldinga chiqarmang"
  ],
  "cues_ru": [
   "1. Тело прямо, гантели по бокам",
   "2. Сделайте шаг назад и согните колено",
   "3. Переднее колено не выходите за пальцы"
  ],
  "cues_en": [
   "1. Keep torso upright, dumbbells at sides",
   "2. Step back and bend knee",
   "3. Front knee stays behind toes"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_shrug",
  "name_uz": "Gantel bilan shrag",
  "name_ru": "Шраги с гантелями",
  "name_en": "Dumbbell Shrug",
  "primary_muscle": "traps",
  "secondary_muscles": [],
  "equipment": "dumbbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Gantellar yoningizda, qo‘llar cho‘zilgan",
   "2. Yelkalarni yuqoriga ko‘tar",
   "3. Sekin tushir"
  ],
  "cues_ru": [
   "1. Гантели по бокам, руки прямые",
   "2. Поднимайте плечи вверх",
   "3. Медленно опускайте плечи"
  ],
  "cues_en": [
   "1. Dumbbells at sides, arms straight",
   "2. Shrug shoulders up",
   "3. Lower shoulders slowly"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_squat",
  "name_uz": "Gantel bilan skvat",
  "name_ru": "Приседания с гантелями",
  "name_en": "Dumbbell Squat",
  "primary_muscle": "quads",
  "secondary_muscles": [
   "calves",
   "hamstrings",
   "lower_back"
  ],
  "equipment": "dumbbell",
  "is_compound": True,
  "spinal_load": "high",
  "cues_uz": [
   "1. Gantellar yoningizda, oyoqlar yelkada",
   "2. Orqa to‘g‘ri, ko‘z oldinga qarasin",
   "3. Tizzalarni bukib pastga cho‘king"
  ],
  "cues_ru": [
   "1. Гантели по бокам, ноги на ширине плеч",
   "2. Спина прямая, смотрите вперед",
   "3. Согните колени и присядьте"
  ],
  "cues_en": [
   "1. Dumbbells at sides, feet shoulder-width",
   "2. Keep back straight, look forward",
   "3. Bend knees and squat down"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_squat_to_bench",
  "name_uz": "Gantel bilan skameykagacha skvat",
  "name_ru": "Приседания с гантелями до скамьи",
  "name_en": "Dumbbell Squat To A Bench",
  "primary_muscle": "quads",
  "secondary_muscles": [
   "calves",
   "hamstrings",
   "lower_back"
  ],
  "equipment": "dumbbell",
  "is_compound": True,
  "spinal_load": "high",
  "cues_uz": [
   "1. Gantellar yoningizda, skameyka orqada",
   "2. Orqa to‘g‘ri, ko‘z oldinga qarasin",
   "3. Sekin skameykaga o'tiring"
  ],
  "cues_ru": [
   "1. Гантели по бокам, скамья сзади",
   "2. Спина прямая, смотрите вперед",
   "3. Медленно садитесь на скамью"
  ],
  "cues_en": [
   "1. Dumbbells at sides, bench behind",
   "2. Keep back straight, look forward",
   "3. Slowly sit back onto bench"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_step_up",
  "name_uz": "Gantel bilan platformaga chiqish",
  "name_ru": "Подъемы на платформу с гантелями",
  "name_en": "Dumbbell Step Ups",
  "primary_muscle": "quads",
  "secondary_muscles": [
   "calves",
   "hamstrings"
  ],
  "equipment": "dumbbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Gantellar yoningizda, oyoq platformada",
   "2. Tizzani va sonni cho‘zib platformaga chiqing",
   "3. Sekin pastga tushib boshlang‘ich holatga qayt"
  ],
  "cues_ru": [
   "1. Гантели по бокам, нога на платформе",
   "2. Вытяните колено и бедро вверх",
   "3. Медленно опуститесь вниз"
  ],
  "cues_en": [
   "1. Dumbbells at sides, foot on platform",
   "2. Extend hip and knee to step up",
   "3. Step down slowly to start"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "incline_push_up",
  "name_uz": "Qiya otjimaniya (qo'llar balandda)",
  "name_ru": "Отжимания на наклонной со средним хватом",
  "name_en": "Incline Push-Up Medium",
  "primary_muscle": "chest",
  "secondary_muscles": [
   "abs",
   "front_delts",
   "triceps"
  ],
  "equipment": "bodyweight",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Qo'llarni yelka kengligida qo'ying",
   "2. Tana to'g'ri chiziqda bo'lsin",
   "3. Elbalarni bukib ko'krakni pastga tushiring"
  ],
  "cues_ru": [
   "1. Руки на ширине плеч",
   "2. Тело держите прямо",
   "3. Сгибайте локти, опуская грудь"
  ],
  "cues_en": [
   "1. Hands shoulder-width apart",
   "2. Keep body straight",
   "3. Bend elbows to lower chest"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "kneeling_high_pulley_row",
  "name_uz": "Tizzada bir qo'lda yuqori blok tyaga",
  "name_ru": "Тяга одной рукой с колена к верхнему блоку",
  "name_en": "Kneeling Single-Arm High Pulley Row",
  "primary_muscle": "lats",
  "secondary_muscles": [
   "biceps"
  ],
  "equipment": "cable",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Tizzada turib, qo'lni to'liq cho'zilgan holatda tuting",
   "2. Elbongizni bukib, elkangizni orqaga torting",
   "3. Qo'lni burib, oxirida palma o'zingizga qarasin"
  ],
  "cues_ru": [
   "1. Встаньте на колени, рука полностью выпрямлена",
   "2. Согните локоть, сведите лопатки вместе",
   "3. Поверните кисть, ладонь к себе в конце движения"
  ],
  "cues_en": [
   "1. Kneel with arm fully extended",
   "2. Pull elbow back, retract shoulder blade",
   "3. Rotate wrist, palm faces you at end"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "lever_chest_press",
  "name_uz": "Richagli trenajorda ko'krak jimi",
  "name_ru": "Жим груди на тренажере Leverage",
  "name_en": "Leverage Chest Press",
  "primary_muscle": "chest",
  "secondary_muscles": [
   "front_delts",
   "triceps"
  ],
  "equipment": "machine",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Tutqichlarni ko'krak oldida tuting",
   "2. Elkalarni orqaga torting, ko'krakni ko'taring",
   "3. Tirsaklarni cho'zib, og'irlikni oldinga bosing"
  ],
  "cues_ru": [
   "1. Рукоятки у груди держите",
   "2. Лопатки сведите, грудь поднимите",
   "3. Разгибайте локти, жмите вперед"
  ],
  "cues_en": [
   "1. Hold handles near chest",
   "2. Retract shoulder blades, lift chest",
   "3. Extend elbows, press weight forward"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "lever_decline_press",
  "name_uz": "Richagli trenajorda pastki ko'krak jimi",
  "name_ru": "Жим груди под углом вниз на тренажере",
  "name_en": "Leverage Decline Chest Press",
  "primary_muscle": "chest",
  "secondary_muscles": [
   "front_delts",
   "triceps"
  ],
  "equipment": "machine",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Tutqichlarni ko'krak pastida tuting",
   "2. Elkalarni orqaga torting, ko'krakni ko'taring",
   "3. Tirsaklarni cho'zib, og'irlikni oldinga bosing"
  ],
  "cues_ru": [
   "1. Рукоятки держите у нижней части груди",
   "2. Лопатки сведите, грудь поднимите",
   "3. Разгибайте локти, жмите вперед"
  ],
  "cues_en": [
   "1. Hold handles near lower chest",
   "2. Retract shoulder blades, lift chest",
   "3. Extend elbows, press weight forward"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "lever_high_row",
  "name_uz": "Richagli trenajorda yuqoridan tyaga",
  "name_ru": "Тяга сверху на тренажере Leverage",
  "name_en": "Leverage High Row",
  "primary_muscle": "lats",
  "secondary_muscles": [],
  "equipment": "machine",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Tutqichlarni yuqoridan mahkam ushlang",
   "2. Elkalarni orqaga torting, tirsaklarni buking",
   "3. Og'irlikni nazorat bilan boshlang'ich holatga qaytaring"
  ],
  "cues_ru": [
   "1. Рукоятки сверху крепко держите",
   "2. Лопатки сведите, локти согните",
   "3. Контролируемо верните вес в исходное положение"
  ],
  "cues_en": [
   "1. Grip handles firmly from above",
   "2. Retract shoulder blades, bend elbows",
   "3. Control weight returning to start"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "lever_incline_press",
  "name_uz": "Richagli trenajorda yuqori ko'krak jimi",
  "name_ru": "Жим груди под углом вверх на тренажере",
  "name_en": "Leverage Incline Chest Press",
  "primary_muscle": "upper_chest",
  "secondary_muscles": [
   "front_delts",
   "triceps"
  ],
  "equipment": "machine",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Tutqichlarni ko'krak yuqorisida tuting",
   "2. Elkalarni orqaga torting, ko'krakni ko'taring",
   "3. Tirsaklarni cho'zib, og'irlikni oldinga bosing"
  ],
  "cues_ru": [
   "1. Рукоятки держите у верхней части груди",
   "2. Лопатки сведите, грудь поднимите",
   "3. Разгибайте локти, жмите вперед"
  ],
  "cues_en": [
   "1. Hold handles near upper chest",
   "2. Retract shoulder blades, lift chest",
   "3. Extend elbows, press weight forward"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "lever_iso_row",
  "name_uz": "Richagli trenajorda tyaga",
  "name_ru": "Изолированная тяга на тренажере Leverage",
  "name_en": "Leverage Iso Row",
  "primary_muscle": "lats",
  "secondary_muscles": [
   "biceps"
  ],
  "equipment": "machine",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Tutqichlarni ko'krak darajasida ushlang",
   "2. Elkalarni orqaga torting, tirsaklarni buking",
   "3. Og'irlikni nazorat bilan boshlang'ich holatga qaytaring"
  ],
  "cues_ru": [
   "1. Рукоятки держите на уровне груди",
   "2. Лопатки сведите, локти согните",
   "3. Контролируемо верните вес в исходное положение"
  ],
  "cues_en": [
   "1. Hold handles at chest level",
   "2. Retract shoulder blades, bend elbows",
   "3. Control weight returning to start"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "lever_shoulder_press",
  "name_uz": "Richagli trenajorda yelka jimi",
  "name_ru": "Жим плеч на тренажере Leverage",
  "name_en": "Leverage Shoulder Press",
  "primary_muscle": "front_delts",
  "secondary_muscles": [
   "triceps"
  ],
  "equipment": "machine",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Tutqichlarni yelka darajasida ushlang",
   "2. Ko'krakni ko'taring, boshni to'g'ri tuting",
   "3. Tirsaklarni cho'zib, og'irlikni yuqoriga bosing"
  ],
  "cues_ru": [
   "1. Рукоятки держите на уровне плеч",
   "2. Грудь поднимите, голову держите прямо",
   "3. Разгибайте локти, жмите вверх"
  ],
  "cues_en": [
   "1. Hold handles at shoulder height",
   "2. Lift chest, keep head neutral",
   "3. Extend elbows, press weight up"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "machine_shrug",
  "name_uz": "Trenajorda shrag",
  "name_ru": "Тяга на трапеции в тренажере",
  "name_en": "Leverage Shrug",
  "primary_muscle": "traps",
  "secondary_muscles": [
   "forearms"
  ],
  "equipment": "machine",
  "is_compound": False,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Qo'llar to'g'ri, yelkalarni quloqqa yaqin ko'taring",
   "2. Ko'z oldinga qarasin, ko'krakni ko'taring",
   "3. Harakatni yuqoriga-pastga tekis bajaring"
  ],
  "cues_ru": [
   "1. Руки прямые, поднимайте плечи к ушам",
   "2. Смотрите вперед, грудь держите высоко",
   "3. Движение вверх-вниз ровное"
  ],
  "cues_en": [
   "1. Keep arms straight, shrug shoulders to ears",
   "2. Look forward, keep chest up",
   "3. Move weight straight up and down"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "oblique_crunch",
  "name_uz": "Yon press (qiyshiq skruchivaniya)",
  "name_ru": "Косые скручивания",
  "name_en": "Oblique Crunches",
  "primary_muscle": "abs",
  "secondary_muscles": [],
  "equipment": "bodyweight",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Orqa yotib, oyoqlarni ko'taring",
   "2. Qo'lingizni bosh yoniga qo'ying",
   "3. Elka va tizzani birlashtiring"
  ],
  "cues_ru": [
   "1. Лягте на спину, ноги подняты",
   "2. Руку положите у головы",
   "3. Поднимайте локоть к колену"
  ],
  "cues_en": [
   "1. Lie on back, feet elevated",
   "2. Place hand beside head",
   "3. Crunch elbow to opposite knee"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "landmine_row",
  "name_uz": "Bir qo'lda uzun grif tyagasi",
  "name_ru": "Тяга длинного грифа одной рукой",
  "name_en": "One-Arm Long Bar Row",
  "primary_muscle": "lats",
  "secondary_muscles": [
   "biceps",
   "rear_delts"
  ],
  "equipment": "barbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Shtanqani burchakda joylashtiring",
   "2. Belni egib, shtanqani yon tomonga torting",
   "3. Harakatni nazorat qiling"
  ],
  "cues_ru": [
   "1. Поставьте гриф в угол",
   "2. Наклонитесь, тяните к боку",
   "3. Контролируйте движение"
  ],
  "cues_en": [
   "1. Place bar in corner",
   "2. Bend over, pull bar to side",
   "3. Control the movement"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "one_arm_lateral_raise",
  "name_uz": "Bir qo'lda yon tomonga ko'tarish",
  "name_ru": "Подъем гантели в сторону одной рукой",
  "name_en": "One-Arm Side Laterals",
  "primary_muscle": "side_delts",
  "secondary_muscles": [],
  "equipment": "dumbbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Gantelni yoningizda ushlang",
   "2. Torsoni tekis tuting, ko'taring",
   "3. Elbongizni biroz buking"
  ],
  "cues_ru": [
   "1. Держите гантель у бедра",
   "2. Спину ровно держите, поднимайте",
   "3. Локоть слегка согните"
  ],
  "cues_en": [
   "1. Hold dumbbell by side",
   "2. Keep torso straight, lift arm",
   "3. Slightly bend elbow"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "one_arm_db_bench",
  "name_uz": "Bir qo'lda gantel jim",
  "name_ru": "Жим гантели одной рукой лежа",
  "name_en": "One Arm Dumbbell Bench Press",
  "primary_muscle": "chest",
  "secondary_muscles": [
   "front_delts",
   "triceps"
  ],
  "equipment": "dumbbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Tekis skameykada yoting, gantelni ko'taring",
   "2. Qo'lingizni to'g'ri tuting",
   "3. Sekin pastga tushiring"
  ],
  "cues_ru": [
   "1. Лягте на скамью, поднимите гантель",
   "2. Держите руку прямо",
   "3. Медленно опускайте вниз"
  ],
  "cues_en": [
   "1. Lie on bench, lift dumbbell",
   "2. Keep arm straight",
   "3. Lower slowly"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "one_arm_lat_pulldown",
  "name_uz": "Bir qo'lda yuqori blok tyaga",
  "name_ru": "Тяга верхнего блока одной рукой",
  "name_en": "One Arm Lat Pulldown",
  "primary_muscle": "lats",
  "secondary_muscles": [
   "biceps",
   "rear_delts"
  ],
  "equipment": "cable",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Tizzalaringizni pad ostiga joylashtiring",
   "2. Tutqichni pastga torting",
   "3. Elkangizni yon tomonga torting"
  ],
  "cues_ru": [
   "1. Зафиксируйте колени под валиком",
   "2. Тяните ручку вниз",
   "3. Локоть тяните к боку"
  ],
  "cues_en": [
   "1. Secure knees under pad",
   "2. Pull handle down",
   "3. Pull elbow to side"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "pallof_press",
  "name_uz": "Pallof press (kor mashqi)",
  "name_ru": "Пресс Паллофа",
  "name_en": "Pallof Press",
  "primary_muscle": "abs",
  "secondary_muscles": [
   "chest",
   "front_delts",
   "triceps"
  ],
  "equipment": "cable",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Kabelni ko‘krak oldida ushlang",
   "2. Tananing burilmasligini ta’minlang",
   "3. Qo‘llarni to‘liq cho‘zib, siqishni ushlab turing"
  ],
  "cues_ru": [
   "1. Держите кабель перед грудью",
   "2. Не поворачивайте корпус",
   "3. Полностью выпрямите руки и удерживайте напряжение"
  ],
  "cues_en": [
   "1. Hold cable at chest height",
   "2. Keep torso stable, no rotation",
   "3. Fully extend arms, hold tension"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "plyo_push_up",
  "name_uz": "Portlovchi otjimaniya",
  "name_ru": "Плиометрические отжимания",
  "name_en": "Plyo Push-up",
  "primary_muscle": "chest",
  "secondary_muscles": [
   "front_delts",
   "triceps"
  ],
  "equipment": "bodyweight",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Qo‘llar yelkadan kengroq, tana to‘g‘ri",
   "2. Tizzalarni bukib, ko‘krakni pastga tushiring",
   "3. Tez kuch bilan qo‘llarni yerga tepib ko‘tariling"
  ],
  "cues_ru": [
   "1. Руки шире плеч, тело ровное",
   "2. Опускайтесь к полу, сгибая локти",
   "3. Взрывным движением оттолкнитесь вверх"
  ],
  "cues_en": [
   "1. Hands wider than shoulders, body straight",
   "2. Lower chest by bending elbows",
   "3. Explosively push off ground"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "wide_push_up",
  "name_uz": "Keng otjimaniya",
  "name_ru": "Отжимания широким хватом",
  "name_en": "Push-Up Wide",
  "primary_muscle": "chest",
  "secondary_muscles": [
   "abs",
   "front_delts",
   "triceps"
  ],
  "equipment": "bodyweight",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Qo'llarni kengroq qo'ying",
   "2. Tana to'g'ri chiziqda bo'lsin",
   "3. Ko'krakni yerga tushiring va itaring"
  ],
  "cues_ru": [
   "1. Руки шире плеч",
   "2. Тело прямое, не провисать",
   "3. Опускайтесь грудью к полу, выжимайте вверх"
  ],
  "cues_en": [
   "1. Place hands wider than shoulders",
   "2. Keep body straight, no sagging",
   "3. Lower chest to floor, push up"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "close_push_up",
  "name_uz": "Tor otjimaniya (tritseps)",
  "name_ru": "Отжимания узким хватом (трицепс)",
  "name_en": "Push-Ups Close Triceps Position",
  "primary_muscle": "triceps",
  "secondary_muscles": [
   "chest",
   "front_delts"
  ],
  "equipment": "bodyweight",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Qo'llarni yelkadan torroq qo'ying",
   "2. Tana to'g'ri chiziqda bo'lsin",
   "3. Tirsaklarni tanaga yaqin tuting"
  ],
  "cues_ru": [
   "1. Руки ближе друг к другу",
   "2. Тело прямое, не провисать",
   "3. Локти прижаты к телу"
  ],
  "cues_en": [
   "1. Place hands closer than shoulders",
   "2. Keep body straight, no sagging",
   "3. Keep elbows close to body"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "decline_push_up",
  "name_uz": "Oyoqlar balandda otjimaniya",
  "name_ru": "Отжимания с поднятыми ногами",
  "name_en": "Push-Ups With Feet Elevated",
  "primary_muscle": "chest",
  "secondary_muscles": [
   "front_delts",
   "triceps"
  ],
  "equipment": "bodyweight",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Oyoqlarni balandlikka qo'ying",
   "2. Qo'llar yelkadan kengroq",
   "3. Ko'krakni yerga tushiring va itaring"
  ],
  "cues_ru": [
   "1. Ноги на возвышении",
   "2. Руки шире плеч",
   "3. Опускайтесь грудью к полу, выжимайте вверх"
  ],
  "cues_en": [
   "1. Place feet on elevated surface",
   "2. Hands wider than shoulders",
   "3. Lower chest to floor, push up"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "reverse_crunch",
  "name_uz": "Teskari skruchivaniya",
  "name_ru": "Обратный скручивание",
  "name_en": "Reverse Crunch",
  "primary_muscle": "abs",
  "secondary_muscles": [],
  "equipment": "bodyweight",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Qo'llar yoningizda, oyoqlar ko'tarilgan",
   "2. Tizzalarni ko'krakka yaqinlashtiring",
   "3. Pelvisni orqaga burib ko'taring"
  ],
  "cues_ru": [
   "1. Руки вдоль тела, ноги подняты",
   "2. Колени подтягивайте к груди",
   "3. Поднимайте таз, скручивая позвоночник"
  ],
  "cues_en": [
   "1. Arms by sides, legs raised",
   "2. Bring knees toward chest",
   "3. Roll pelvis backward, lift hips"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "reverse_grip_row",
  "name_uz": "Teskari ushlab shtanga tyaga",
  "name_ru": "Тяга в наклоне обратным хватом",
  "name_en": "Reverse Grip Bent-Over Rows",
  "primary_muscle": "lats",
  "secondary_muscles": [
   "biceps",
   "front_delts"
  ],
  "equipment": "barbell",
  "is_compound": True,
  "spinal_load": "high",
  "cues_uz": [
   "1. Teskari tutqichda barni ushlang, orqani tekis tuting",
   "2. Tirsaklarni tanaga yaqin tutib, torting",
   "3. Boshni ko'taring, tanani harakatda ushlang"
  ],
  "cues_ru": [
   "1. Возьмите штангу обратным хватом, спина ровная",
   "2. Локти прижмите к телу, тяните к поясу",
   "3. Держите голову поднятой, корпус неподвижен"
  ],
  "cues_en": [
   "1. Hold bar with supinated grip, keep back flat",
   "2. Pull elbows close to body towards waist",
   "3. Keep head up, torso stationary"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "russian_twist_bw",
  "name_uz": "Rus burilishi (o'z vazn)",
  "name_ru": "Русский твист",
  "name_en": "Russian Twist",
  "primary_muscle": "abs",
  "secondary_muscles": [
   "lower_back"
  ],
  "equipment": "bodyweight",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Oyoqlarni mahkam tuting, tanani V shaklida ushlang",
   "2. Qo'llarni oldinga cho'zing, tanani burang",
   "3. Harakatni nazorat qilib, har ikki tomonga bajaring"
  ],
  "cues_ru": [
   "1. Зафиксируйте ноги, корпус в форме буквы V",
   "2. Руки вытяните вперед, поворачивайте корпус",
   "3. Контролируйте движение в обе стороны"
  ],
  "cues_en": [
   "1. Secure feet, hold torso in V shape",
   "2. Extend arms forward, twist torso",
   "3. Control movement side to side"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "seated_military_press",
  "name_uz": "O'tirib shtanga bilan armeyskiy jim",
  "name_ru": "Жим штанги сидя (армейский жим)",
  "name_en": "Seated Barbell Military Press",
  "primary_muscle": "front_delts",
  "secondary_muscles": [
   "triceps"
  ],
  "equipment": "barbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Barni yelkadan biroz keng tuting, tirsak 90°",
   "2. Barni bosh oldida biroz oldinga ko'taring",
   "3. Barni nazorat bilan yuqoriga bosib ko'taring"
  ],
  "cues_ru": [
   "1. Возьмите штангу шире плеч, локти под 90°",
   "2. Поднимайте штангу чуть впереди головы",
   "3. Контролируемо жмите вверх, не блокируйте локти"
  ],
  "cues_en": [
   "1. Grip bar slightly wider than shoulders, elbows 90°",
   "2. Press bar slightly in front of head",
   "3. Press up controlled, do not lock elbows"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "seated_rear_delt_raise",
  "name_uz": "O'tirib egilib orqa delta",
  "name_ru": "Сидя наклонившись, разведение гантелей на задние дельты",
  "name_en": "Seated Bent-Over Rear Delt Raise",
  "primary_muscle": "rear_delts",
  "secondary_muscles": [],
  "equipment": "dumbbell",
  "is_compound": False,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Orqa to'g'ri, tanani harakatlantirmang",
   "2. Qo'llar biroz bukilgan holda yon tomonga ko'taring",
   "3. Og'irlikni nazorat bilan ko'taring va tushiring"
  ],
  "cues_ru": [
   "1. Спина ровная, корпус неподвижен",
   "2. Руки слегка согнуты, поднимайте в стороны",
   "3. Контролируйте вес при подъеме и опускании"
  ],
  "cues_en": [
   "1. Keep back straight, torso still",
   "2. Slightly bend arms, lift to sides",
   "3. Control weight up and down"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "seated_db_curl",
  "name_uz": "O'tirib gantel bilan biseps",
  "name_ru": "Сидя, подъем гантелей на бицепс",
  "name_en": "Seated Dumbbell Curl",
  "primary_muscle": "biceps",
  "secondary_muscles": [],
  "equipment": "dumbbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Tirsaklarni tanaga yaqin tut",
   "2. Qo'llarni burab, bicepsni siq",
   "3. Faqat bilak harakatlanadi"
  ],
  "cues_ru": [
   "1. Локти близко к телу",
   "2. Поворачивайте кисти, сжимайте бицепс",
   "3. Двигайте только предплечья"
  ],
  "cues_en": [
   "1. Keep elbows close to torso",
   "2. Rotate wrists, squeeze biceps",
   "3. Move forearms only"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "seated_one_arm_cable_row",
  "name_uz": "O'tirib bir qo'lda blok tyaga",
  "name_ru": "Тяга кабеля одной рукой сидя",
  "name_en": "Seated One-arm Cable Pulley Rows",
  "primary_muscle": "lats",
  "secondary_muscles": [
   "biceps",
   "traps"
  ],
  "equipment": "cable",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Orqa to'g'ri, ko'krak oldinga chiqsin",
   "2. Qo'lni to'liq cho'zib, keyin torting",
   "3. Elbongizni orqaga torting, yelkani siqib"
  ],
  "cues_ru": [
   "1. Спина ровная, грудь вперед",
   "2. Руку полностью выпрямить, затем тянуть",
   "3. Локоть тяните назад, сжимая лопатки"
  ],
  "cues_en": [
   "1. Keep back straight, chest out",
   "2. Fully extend arm, then pull back",
   "3. Pull elbow back, squeeze shoulder blades"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "seated_lateral_raise",
  "name_uz": "O'tirib gantel bilan yon ko'tarish",
  "name_ru": "Сидя, подъем гантелей в стороны",
  "name_en": "Seated Side Lateral Raise",
  "primary_muscle": "side_delts",
  "secondary_muscles": [],
  "equipment": "dumbbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Orqa to'g'ri, gantellar yoningizda",
   "2. Elbongizni biroz buking, yon tomonga ko'taring",
   "3. Harakatni nazorat bilan bajaring, to'xtab turing"
  ],
  "cues_ru": [
   "1. Спина ровная, гантели у боков",
   "2. Локти слегка согнуты, поднимайте в стороны",
   "3. Двигайтесь контролируемо, задержитесь вверху"
  ],
  "cues_en": [
   "1. Keep back straight, dumbbells at sides",
   "2. Slightly bend elbows, raise to sides",
   "3. Move controlled, pause at top"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "seated_triceps_press",
  "name_uz": "O'tirib gantel bilan fransuzcha jim",
  "name_ru": "Сидя, жим гантели на трицепс из-за головы",
  "name_en": "Seated Triceps Press",
  "primary_muscle": "triceps",
  "secondary_muscles": [],
  "equipment": "dumbbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Gantelni bosh ustida ushlang, tirsaklar yoningizda",
   "2. Tirsaklarni harakatda ushlab, gantelni orqaga tushiring",
   "3. Qo'lni to'liq cho'zib, trisepsni siqib ko'taring"
  ],
  "cues_ru": [
   "1. Гантель над головой, локти прижаты",
   "2. Локти неподвижны, опускайте гантель назад",
   "3. Полностью выпрямите руки, сжимая трицепсы"
  ],
  "cues_en": [
   "1. Hold dumbbell overhead, elbows close",
   "2. Keep elbows fixed, lower dumbbell behind head",
   "3. Fully extend arms, squeeze triceps"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "shotgun_row",
  "name_uz": "Bir qo'lda pastki blok tyaga (shotgun)",
  "name_ru": "Тяга кабеля Shotgun Row",
  "name_en": "Shotgun Row",
  "primary_muscle": "lats",
  "secondary_muscles": [
   "biceps"
  ],
  "equipment": "cable",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Qo'lni to'liq cho'zib, elkani oldinga torting",
   "2. Elbongizni orqaga torting, bilakni supinatsiya qiling",
   "3. Harakatni nazorat bilan bajaring, elkani siqib"
  ],
  "cues_ru": [
   "1. Руку полностью выпрямить, плечо вперед",
   "2. Тяните локоть назад, супинация кисти",
   "3. Двигайтесь контролируемо, сжимая лопатки"
  ],
  "cues_en": [
   "1. Fully extend arm, shoulder forward",
   "2. Pull elbow back, supinate wrist",
   "3. Move controlled, squeeze shoulder blades"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "side_plank",
  "name_uz": "Yon planka",
  "name_ru": "Боковая планка",
  "name_en": "Side Bridge",
  "primary_muscle": "abs",
  "secondary_muscles": [
   "side_delts"
  ],
  "equipment": "bodyweight",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Tananing to'g'ri chizig'ini saqlang",
   "2. Tirsak yoki qo'l ustida turing",
   "3. Qorin mushaklarini siqib, tana barqaror bo'lsin"
  ],
  "cues_ru": [
   "1. Держите тело в прямой линии",
   "2. Опирайтесь на локоть или руку",
   "3. Напрягайте пресс, сохраняйте стабильность"
  ],
  "cues_en": [
   "1. Keep body in straight line",
   "2. Support on elbow or hand",
   "3. Tighten abs, keep stable"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "single_arm_crossover",
  "name_uz": "Bir qo'lda krossover",
  "name_ru": "Одноручный кроссовер на грудь с кабелем",
  "name_en": "Single-Arm Cable Crossover",
  "primary_muscle": "chest",
  "secondary_muscles": [],
  "equipment": "cable",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Qo'lni yon tomonga cho'zib, tirsakni biroz buking",
   "2. Qo'lni oldinga qaytaring, ko'krakni siqib",
   "3. Harakatni nazorat bilan bajaring, tana barqaror"
  ],
  "cues_ru": [
   "1. Руку вытяните в сторону, локоть слегка согнут",
   "2. Верните руку вперед, сжимая грудь",
   "3. Двигайтесь контролируемо, корпус стабилен"
  ],
  "cues_en": [
   "1. Extend arm to side, slight elbow bend",
   "2. Bring arm forward, squeeze chest",
   "3. Move controlled, keep torso stable"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "smith_incline_press",
  "name_uz": "Smitda qiya jim",
  "name_ru": "Жим на наклонной скамье в Смите",
  "name_en": "Smith Machine Incline Bench Press",
  "primary_muscle": "upper_chest",
  "secondary_muscles": [
   "front_delts",
   "triceps"
  ],
  "equipment": "machine",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Barni yuqori ko'krak darajasiga joylashtiring",
   "2. Qo'llar yelkadan kengroq, barni sekin tushiring",
   "3. Nafas chiqarib, barni yuqoriga itaring"
  ],
  "cues_ru": [
   "1. Расположите штангу на уровне верхней части груди",
   "2. Руки шире плеч, опускайте штангу медленно",
   "3. Выдыхайте, поднимая штангу вверх"
  ],
  "cues_en": [
   "1. Position bar at upper chest level",
   "2. Grip wider than shoulders, lower slowly",
   "3. Exhale and press bar upward"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "smith_overhead_press",
  "name_uz": "Smitda yelka jimi",
  "name_ru": "Жим штанги над головой в Смите",
  "name_en": "Smith Machine Overhead Shoulder Press",
  "primary_muscle": "front_delts",
  "secondary_muscles": [
   "triceps"
  ],
  "equipment": "machine",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Barni bosh ustida tuting, qo'llar biroz kengroq",
   "2. Barni sekin pastga tushiring, tirsaklar oldinda",
   "3. Nafas chiqarib, barni yuqoriga itaring"
  ],
  "cues_ru": [
   "1. Держите штангу над головой, руки чуть шире плеч",
   "2. Медленно опускайте штангу, локти впереди",
   "3. Выдыхайте, поднимая штангу вверх"
  ],
  "cues_en": [
   "1. Hold bar overhead, hands slightly wider than shoulders",
   "2. Lower bar slowly, elbows forward",
   "3. Exhale and press bar upward"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "smith_squat",
  "name_uz": "Smitda skvat",
  "name_ru": "Приседания в Смите",
  "name_en": "Smith Machine Squat",
  "primary_muscle": "quads",
  "secondary_muscles": [
   "calves",
   "hamstrings",
   "lower_back"
  ],
  "equipment": "machine",
  "is_compound": True,
  "spinal_load": "high",
  "cues_uz": [
   "1. Barni orqa yelkangizga qo'ying, oyoqlar yelkadan kengroq",
   "2. Tizzalarni biroz oldinga qarating, orqani tekis tuting",
   "3. Tizzalarni bukib, pastga tushing, keyin ko'taring"
  ],
  "cues_ru": [
   "1. Штанга на плечах, ноги шире плеч",
   "2. Колени немного наружу, спина прямая",
   "3. Сгибайте колени, опускайтесь, поднимайтесь"
  ],
  "cues_en": [
   "1. Place bar on back, feet shoulder-width apart",
   "2. Knees slightly out, keep back straight",
   "3. Bend knees, squat down, then rise up"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "smith_rdl",
  "name_uz": "Smitda rumin tyagasi",
  "name_ru": "Румынская тяга в Смите",
  "name_en": "Smith Machine Stiff-Legged Deadlift",
  "primary_muscle": "hamstrings",
  "secondary_muscles": [
   "lower_back"
  ],
  "equipment": "machine",
  "is_compound": True,
  "spinal_load": "high",
  "cues_uz": [
   "1. Barni tizzalaringiz o'rtasida tuting, tizzalar biroz bukilgan",
   "2. Belni tekis tutib, pastga egiling",
   "3. Tizzalarni harakatlantirmasdan, barni yuqoriga ko'taring"
  ],
  "cues_ru": [
   "1. Штанга на уровне середины бедер, колени слегка согнуты",
   "2. Спина прямая, наклон вперед",
   "3. Не сгибайте колени, поднимайте штангу вверх"
  ],
  "cues_en": [
   "1. Hold bar mid-thigh, knees slightly bent",
   "2. Keep back straight, hinge at hips",
   "3. Keep knees still, lift bar upward"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "smith_upright_row",
  "name_uz": "Smitda iyakka tortish",
  "name_ru": "Тяга к подбородку в Смите",
  "name_en": "Smith Machine Upright Row",
  "primary_muscle": "traps",
  "secondary_muscles": [
   "biceps",
   "lats",
   "front_delts"
  ],
  "equipment": "machine",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Barni tizzalaringiz oldida tuting, yelkadan kengroq ushlang",
   "2. Elbongizni yuqoriga ko'taring, barni ko'krak tomon torting",
   "3. Yuqori nuqtada to'xtang, sekin tushiring"
  ],
  "cues_ru": [
   "1. Держите штангу перед бедрами, хват шире плеч",
   "2. Поднимайте локти вверх, тяните к груди",
   "3. Задержитесь вверху, опускайте медленно"
  ],
  "cues_en": [
   "1. Hold bar in front at thigh level, wide grip",
   "2. Raise elbows up, pull bar to chest",
   "3. Pause at top, lower slowly"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "standing_db_press",
  "name_uz": "Turib gantel bilan yelka jimi",
  "name_ru": "Жим гантелей стоя",
  "name_en": "Standing Dumbbell Press",
  "primary_muscle": "front_delts",
  "secondary_muscles": [
   "triceps"
  ],
  "equipment": "dumbbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Gantellarni bosh darajasiga ko'taring, tirsaklar ochiq",
   "2. Orqaga egilmasdan, to'g'ri turing",
   "3. Qo'llarni to'liq cho'zib, yuqoriga ko'taring"
  ],
  "cues_ru": [
   "1. Гантели на уровне головы, локти в стороны",
   "2. Не отклоняйтесь назад, держите спину прямо",
   "3. Полностью выпрямите руки вверх"
  ],
  "cues_en": [
   "1. Raise dumbbells to head height, elbows out",
   "2. Stand straight, no leaning back",
   "3. Fully extend arms overhead"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_upright_row",
  "name_uz": "Gantel bilan iyakka tortish",
  "name_ru": "Тяга гантелей к подбородку стоя",
  "name_en": "Standing Dumbbell Upright Row",
  "primary_muscle": "traps",
  "secondary_muscles": [
   "biceps",
   "side_delts"
  ],
  "equipment": "dumbbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Gantellarni tizzalaringiz oldida ushlang",
   "2. Elbalarni yuqoriga ko'taring, tanaga yaqin tuting",
   "3. Tirsaklar jag'ga yaqinlashganda to'xtang"
  ],
  "cues_ru": [
   "1. Гантели перед бедрами, хват сверху",
   "2. Поднимайте локти вверх, близко к телу",
   "3. Остановитесь, когда локти у подбородка"
  ],
  "cues_en": [
   "1. Hold dumbbells in front of thighs",
   "2. Lift elbows up close to body",
   "3. Stop when elbows near chin"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "standing_barbell_triceps_ext",
  "name_uz": "Turib shtanga bilan fransuzcha jim",
  "name_ru": "Французский жим стоя со штангой",
  "name_en": "Standing Overhead Barbell Triceps Extension",
  "primary_muscle": "triceps",
  "secondary_muscles": [
   "front_delts"
  ],
  "equipment": "barbell",
  "is_compound": False,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Qo‘llar yelkadan torroq tutilsin",
   "2. Elbalarni boshga yaqin tuting",
   "3. Barbelni orqaga cho‘zing"
  ],
  "cues_ru": [
   "1. Хват уже плеч ширины",
   "2. Локти прижаты к голове",
   "3. Опускайте штангу за голову"
  ],
  "cues_en": [
   "1. Grip narrower than shoulder width",
   "2. Keep elbows close to head",
   "3. Lower barbell behind head"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "palms_in_db_press",
  "name_uz": "Neytral ushlab turib gantel jimi",
  "name_ru": "Жим гантелей стоя с нейтральным хватом",
  "name_en": "Standing Palms-In Dumbbell Press",
  "primary_muscle": "front_delts",
  "secondary_muscles": [
   "triceps"
  ],
  "equipment": "dumbbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Ikkala qo‘l neytral tutishda",
   "2. Qo‘llar 90° burchakda boshlang‘ich",
   "3. Qo‘llarni to‘liq cho‘zing"
  ],
  "cues_ru": [
   "1. Обе руки с нейтральным хватом",
   "2. Начинайте с углом 90° в локтях",
   "3. Полностью выпрямляйте руки"
  ],
  "cues_en": [
   "1. Both hands neutral grip",
   "2. Start with arms at 90° angle",
   "3. Fully extend arms overhead"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "star_jump",
  "name_uz": "Yulduz sakrash",
  "name_ru": "Прыжок-звезда",
  "name_en": "Star Jump",
  "primary_muscle": "quads",
  "secondary_muscles": [
   "calves",
   "hamstrings",
   "front_delts"
  ],
  "equipment": "bodyweight",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. Oyoqlar va qo‘llar yon tomonga ochilsin",
   "2. Tizzalarni bukib sakrashga tayyorlaning",
   "3. Yumshoq yotqizib qo‘nishni unutmang"
  ],
  "cues_ru": [
   "1. Раскройте ноги и руки в стороны",
   "2. Сгибайте колени для прыжка",
   "3. Мягко приземляйтесь на ноги"
  ],
  "cues_en": [
   "1. Spread arms and legs wide",
   "2. Bend knees before jump",
   "3. Land softly absorbing impact"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "bench_mid_row",
  "name_uz": "Skameykaga tayanib shtanga tyaga",
  "name_ru": "Тяга штанги в наклоне средняя",
  "name_en": "Straight Bar Bench Mid Rows",
  "primary_muscle": "lats",
  "secondary_muscles": [
   "biceps"
  ],
  "equipment": "barbell",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Belni tekis tuting, ko'krakni ko'taring",
   "2. Tirsaklarni orqaga torting, elkalarni siqib",
   "3. Harakatni nazorat qiling, tebranmang"
  ],
  "cues_ru": [
   "1. Спина ровная, грудь вперед",
   "2. Тяните локти назад, сжимайте лопатки",
   "3. Контролируйте движение, без рывков"
  ],
  "cues_en": [
   "1. Keep back neutral, chest up",
   "2. Pull elbows back, squeeze shoulder blades",
   "3. Use controlled motion, no jerking"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "triceps_kickback",
  "name_uz": "Gantel bilan tritseps kikbek",
  "name_ru": "Разгибание руки с гантелью в наклоне (кикбек)",
  "name_en": "Tricep Dumbbell Kickback",
  "primary_muscle": "triceps",
  "secondary_muscles": [],
  "equipment": "dumbbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Belni egib, orqaga qarang",
   "2. Qo'l yuqorida, tirsaklar yonida",
   "3. Qo'lni to'liq cho'zib, tricepsni siq"
  ],
  "cues_ru": [
   "1. Наклонитесь вперед, смотрите вперед",
   "2. Локти прижаты к туловищу",
   "3. Разгибайте руки назад, сжимая трицепс"
  ],
  "cues_en": [
   "1. Bend at hips, keep back flat",
   "2. Keep elbows close to torso",
   "3. Extend arms fully, squeeze triceps"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "triceps_pushdown_bar",
  "name_uz": "Blokda tritseps (to'g'ri grif)",
  "name_ru": "Разгибание рук на блоке (прямая рукоять)",
  "name_en": "Triceps Pushdown",
  "primary_muscle": "triceps",
  "secondary_muscles": [],
  "equipment": "cable",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Qo'llarni yon tomonga yaqin tuting",
   "2. Tirsaklarni harakatlantirmang",
   "3. Qo'llarni to'liq pastga torting"
  ],
  "cues_ru": [
   "1. Локти прижаты к туловищу",
   "2. Не двигайте локтями",
   "3. Полностью выпрямите руки вниз"
  ],
  "cues_en": [
   "1. Keep elbows close to sides",
   "2. Do not move elbows",
   "3. Push bar down fully"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "triceps_pushdown_vbar",
  "name_uz": "V-grif bilan tritseps",
  "name_ru": "Тяга на трицепс вниз с V-образной рукоятью",
  "name_en": "Triceps Pushdown V-Bar Attachment",
  "primary_muscle": "triceps",
  "secondary_muscles": [],
  "equipment": "cable",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. V-barni yelkadan kengroq tuting",
   "2. Tirsaklarni yon tomonga yopishtiring",
   "3. Qo'llarni to'liq pastga torting"
  ],
  "cues_ru": [
   "1. Возьмитесь за V-рукоять шире плеч",
   "2. Локти прижаты к туловищу",
   "3. Полностью выпрямите руки вниз"
  ],
  "cues_en": [
   "1. Grip V-bar wider than shoulders",
   "2. Keep elbows close to sides",
   "3. Push bar down fully"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "tuck_crunch",
  "name_uz": "Oyoq bukib skruchivaniya",
  "name_ru": "Скручивание с подтягиванием ног",
  "name_en": "Tuck Crunch",
  "primary_muscle": "abs",
  "secondary_muscles": [],
  "equipment": "bodyweight",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Orqangizni yerga bosib yoting",
   "2. Oyoqlarni ko'taring, tizzalarni buking",
   "3. Qorin mushaklarini siqib, ko'taring"
  ],
  "cues_ru": [
   "1. Лягте на спину, прижмите поясницу",
   "2. Поднимите ноги, согните колени",
   "3. Сожмите пресс, поднимите корпус"
  ],
  "cues_en": [
   "1. Lie on back, press lower back down",
   "2. Raise legs, bend knees",
   "3. Crunch up, squeeze abs"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "db_preacher_curl",
  "name_uz": "Skott skameykasida gantel bilan biseps",
  "name_ru": "Двуручные сгибания на скамье Скотта",
  "name_en": "Two-Arm Dumbbell Preacher Curl",
  "primary_muscle": "biceps",
  "secondary_muscles": [],
  "equipment": "dumbbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Qo'llarni skameykaga qo'ying",
   "2. Sekin pastga tushiring, bicepsni cho'zing",
   "3. Kuch bilan egib, bicepsni siq"
  ],
  "cues_ru": [
   "1. Положите руки на скамью Скотта",
   "2. Медленно опускайте, растягивая бицепс",
   "3. Сильно сгибайте, сжимая бицепс"
  ],
  "cues_en": [
   "1. Place arms on preacher bench",
   "2. Slowly lower, stretch biceps",
   "3. Curl up, squeeze biceps"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "underhand_pulldown",
  "name_uz": "Teskari ushlab yuqori blok tyaga",
  "name_ru": "Тяга верхнего блока обратным хватом",
  "name_en": "Underhand Cable Pulldowns",
  "primary_muscle": "lats",
  "secondary_muscles": [
   "biceps",
   "front_delts"
  ],
  "equipment": "cable",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Supinatsiyali tutqichni yoping",
   "2. Ko'krakni oldinga chiqaring, orqaga egiling",
   "3. Tirsaklarni pastga va orqaga torting"
  ],
  "cues_ru": [
   "1. Возьмитесь обратным хватом",
   "2. Грудь вперед, наклон назад",
   "3. Тяните локти вниз и назад"
  ],
  "cues_en": [
   "1. Use underhand grip",
   "2. Chest out, lean torso back",
   "3. Pull elbows down and back"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "vbar_pulldown",
  "name_uz": "V-grif bilan yuqori blok tyaga",
  "name_ru": "Тяга V-образного грифа вниз",
  "name_en": "V-Bar Pulldown",
  "primary_muscle": "lats",
  "secondary_muscles": [
   "biceps",
   "front_delts"
  ],
  "equipment": "cable",
  "is_compound": True,
  "spinal_load": "medium",
  "cues_uz": [
   "1. Ko‘kragingizni oldinga chiqarib biroz orqaga egiling",
   "2. V-shimgichni ko‘kragingizga torting",
   "3. Yelka pichoqlarini siqib torting"
  ],
  "cues_ru": [
   "1. Грудь вперед, слегка назад наклон",
   "2. Тяните V-гриф к груди",
   "3. Сжимайте лопатки при тяге"
  ],
  "cues_en": [
   "1. Chest out, lean back slightly",
   "2. Pull V-bar to chest",
   "3. Squeeze shoulder blades together"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "vbar_pullup",
  "name_uz": "V-grif bilan tortilish",
  "name_ru": "Подтягивания с V-образным грифом",
  "name_en": "V-Bar Pullup",
  "primary_muscle": "lats",
  "secondary_muscles": [
   "biceps",
   "front_delts"
  ],
  "equipment": "bodyweight",
  "is_compound": True,
  "spinal_load": "low",
  "cues_uz": [
   "1. V-shimgichni ushlang va osiling",
   "2. Ko‘kragingizni oldinga chiqarib biroz orqaga egiling",
   "3. Tananing yuqorisini torting"
  ],
  "cues_ru": [
   "1. Возьмитесь за V-гриф и повисните",
   "2. Грудь вперед, слегка назад наклон",
   "3. Тяните тело вверх"
  ],
  "cues_en": [
   "1. Grab V-bar and hang",
   "2. Chest out, lean back slightly",
   "3. Pull upper body up"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "wide_grip_barbell_curl",
  "name_uz": "Keng ushlab shtanga biseps",
  "name_ru": "Подъем штанги на бицепс стоя широким хватом",
  "name_en": "Wide-Grip Standing Barbell Curl",
  "primary_muscle": "biceps",
  "secondary_muscles": [],
  "equipment": "barbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Keng ushlash bilan shimgichni ushlang",
   "2. Tirsaklarni tanaga yaqin tuting",
   "3. Faqat bilaklarni harakatlantiring"
  ],
  "cues_ru": [
   "1. Широкий хват, держите штангу",
   "2. Локти прижаты к телу",
   "3. Двигайте только предплечья"
  ],
  "cues_en": [
   "1. Hold bar wide grip",
   "2. Keep elbows close to body",
   "3. Move only forearms"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "wide_stance_squat",
  "name_uz": "Keng qo'yib shtanga skvat",
  "name_ru": "Присед со штангой с широкой постановкой ног",
  "name_en": "Wide Stance Barbell Squat",
  "primary_muscle": "quads",
  "secondary_muscles": [
   "calves",
   "hamstrings",
   "lower_back"
  ],
  "equipment": "barbell",
  "is_compound": True,
  "spinal_load": "high",
  "cues_uz": [
   "1. Keng oyoq bilan turing, boshni ko‘tarib",
   "2. Orqangizni to‘g‘ri tuting",
   "3. Tizzalaringizni egib pastga tushing"
  ],
  "cues_ru": [
   "1. Широкая постановка ног, голова вверх",
   "2. Спина ровная",
   "3. Приседайте вниз, сгибая колени"
  ],
  "cues_en": [
   "1. Stand wide stance, head up",
   "2. Keep back straight",
   "3. Squat down bending knees"
  ],
  "swap_options": [],
  "video_webm_url": ""
 },
 {
  "id": "zottman_curl",
  "name_uz": "Zottman biseps",
  "name_ru": "Подъем Зоттмана",
  "name_en": "Zottman Curl",
  "primary_muscle": "biceps",
  "secondary_muscles": [
   "forearms"
  ],
  "equipment": "dumbbell",
  "is_compound": False,
  "spinal_load": "low",
  "cues_uz": [
   "1. Qo'llarni yon tomonga yaqin tuting",
   "2. Bicepsni siqib, og'irlikni ko'taring",
   "3. Pastga tushganda bilakni aylantiring"
  ],
  "cues_ru": [
   "1. Локти прижаты к корпусу",
   "2. Сжимайте бицепс при подъеме веса",
   "3. Поворачивайте запястья при опускании"
  ],
  "cues_en": [
   "1. Keep elbows close to torso",
   "2. Squeeze biceps while lifting",
   "3. Rotate wrists on the way down"
  ],
  "swap_options": [],
  "video_webm_url": ""
 }
]
