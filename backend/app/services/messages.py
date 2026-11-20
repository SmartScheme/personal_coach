"""Botdan yuboriladigan 3 tilli xabarlar (uz/ru/en). msg(key, lang, **vars)."""

MESSAGES = {
    "streak_started": {"uz": "🔥 1-kunlik oloving yoqildi!", "ru": "🔥 Твоя серия началась: 1 день!", "en": "🔥 Your streak has started: day 1!"},
    "streak_active": {"uz": "🔥 {n}-kunlik olov yonmoqda!", "ru": "🔥 Серия: {n} дн.!", "en": "🔥 {n}-day streak is burning!"},
    "streak_up": {"uz": "🔥 Daxshat! {n}-kunlik uzluksiz olov!", "ru": "🔥 Огонь! Серия {n} дн. подряд!", "en": "🔥 Awesome! {n} days in a row!"},
    "streak_freeze": {"uz": "🛡 'Streak Freeze' olovingni qutqarib qoldi! ({n}-kun)", "ru": "🛡 «Streak Freeze» спас твою серию! (день {n})", "en": "🛡 Streak Freeze saved your streak! (day {n})"},
    "streak_gift": {"uz": "🎁 {n} kunlik olov uchun sovg'a: <b>+{d} kun PRO</b>!", "ru": "🎁 Подарок за серию {n} дн.: <b>+{d} дн. PRO</b>!", "en": "🎁 Gift for a {n}-day streak: <b>+{d} days PRO</b>!"},
    "new_record": {"uz": "🏆 <b>Yangi rekord!</b> {ex}: {kg} kg (oldin {old} kg). Davom eting! 💪", "ru": "🏆 <b>Новый рекорд!</b> {ex}: {kg} кг (было {old} кг). Так держать! 💪", "en": "🏆 <b>New record!</b> {ex}: {kg} kg (was {old} kg). Keep going! 💪"},
    "streak_reset": {"uz": "🔥 Yangi olov boshlandi! Bu safar rekordni yangilaymiz!", "ru": "🔥 Новая серия началась! Побьём рекорд!", "en": "🔥 A new streak begins! Let's beat the record!"},
    "decay": {
        "uz": "🚨 Diqqat! {muscle} oxirgi marta {days} kun oldin ishlangan! Mushak shakli va kuchi pasayishni boshlamoqda. Bugun hech bo'lmasa 20 daqiqa qon haydab qo'y!",
        "ru": "🚨 Внимание! {muscle}: последняя тренировка {days} дн. назад! Форма и сила начинают падать. Сегодня хотя бы 20 минут на памп!",
        "en": "🚨 Heads up! {muscle} was last trained {days} days ago and is starting to fade. Get at least a 20-minute pump in today!",
    },
    "muscle_chest": {"uz": "Ko'krak mushaklaring", "ru": "Грудь", "en": "Your chest"},
    "muscle_lats": {"uz": "Orqa qanotlaring (Lats)", "ru": "Широчайшие", "en": "Your lats"},
    "muscle_quads": {"uz": "Oyoq mushaklaring (Quads)", "ru": "Ноги (квадрицепс)", "en": "Your quads"},
    "muscle_abs": {"uz": "Qorin matbuoting (Press)", "ru": "Пресс", "en": "Your abs"},
    "report": {
        "uz": "📈 {days} kun natijasi: BF% {bf1} → {bf2} ({dbf:+}), maqsad tana bilan moslik {m1}% → {m2}% ({dm:+}). PRO tugashiga 3 kun qoldi — davom etish: /pro",
        "ru": "📈 Результат за {days} дн.: BF% {bf1} → {bf2} ({dbf:+}), совпадение с целевой формой {m1}% → {m2}% ({dm:+}). До конца PRO 3 дня — продлить: /pro",
        "en": "📈 {days}-day result: BF% {bf1} → {bf2} ({dbf:+}), target-physique match {m1}% → {m2}% ({dm:+}). PRO ends in 3 days — renew: /pro",
    },
    "pro_ok": {"uz": "⭐️ PRO faollashtirildi! Cheksiz reja ochildi.", "ru": "⭐️ PRO активирован! Безлимитный план открыт.", "en": "⭐️ PRO activated! Your unlimited plan is unlocked."},
    "duel_started": {"uz": "🥊 {name} bilan 30 kunlik 1v1 duel boshlandi! Ball: har faol kun +1.", "ru": "🥊 30-дневная дуэль 1v1 с {name} началась! Балл за каждый активный день.", "en": "🥊 30-day 1v1 duel with {name} has started! +1 point per active day."},
    "duel_accepted": {"uz": "🥊 {name} chaqiruvingizni qabul qildi — 30 kunlik duel boshlandi!", "ru": "🥊 {name} принял(а) вызов — 30-дневная дуэль началась!", "en": "🥊 {name} accepted your challenge — the 30-day duel has started!"},
    "creatine": {
        "uz": "💊 Kreatin vaqti: 5 g — bugun ham unutma! (Kuch va massa rejimi)",
        "ru": "💊 Время креатина: 5 г — не забудь сегодня! (режим «Сила и масса»)",
        "en": "💊 Creatine time: 5 g — don't skip it today! (Strength & Mass mode)",
    },
    "trial_ok": {"uz": "🎁 1 haftalik bepul PRO yoqildi! Cheksiz reja va ovqat tahlili ochiq.", "ru": "🎁 Бесплатный PRO на 7 дней включён! Безлимитный план и анализ еды открыты.", "en": "🎁 7-day free PRO is on! Unlimited plans and food analysis unlocked."},
    "trial_ending": {"uz": "⏳ Bepul PRO ertaga tugaydi. Ertangi mashqingiz allaqachon tayyor — vaznlar o'tgan safargidan hisoblangan. To'xtab qolsangiz, mushak va odat 1–2 haftada sekinlashadi. Birinchi mijozlar narxi: kuniga ~{per_day} so'm. Davom etish: ilovada Profil → PRO yoki /pro", "ru": "⏳ Бесплатный PRO заканчивается завтра. Завтрашняя тренировка уже готова — веса рассчитаны от прошлой. Если остановиться, прогресс и привычка за 1–2 недели замедляются. Цена для первых клиентов: ~{per_day} сум в день. Продолжить: Профиль → PRO или /pro", "en": "⏳ Your free PRO ends tomorrow. Tomorrow's workout is already built — weights calculated from your last session. Stop now and progress and habit slow down within 1–2 weeks. First-customer price: about {per_day} so'm a day. Continue: Profile → PRO or /pro"},
    "pro_ending": {"uz": "⏳ PRO obunangiz ertaga tugaydi. Kunlik mashq rejasi to'xtab qolmasin — uzaytirish: ilovada Profil → PRO yoki /pro", "ru": "⏳ Ваша подписка PRO заканчивается завтра. Чтобы план тренировок не остановился — продлите: Профиль → PRO в приложении или /pro", "en": "⏳ Your PRO ends tomorrow. Keep your daily training plan going — renew in the app: Profile → PRO, or /pro"},
    "pro_ended": {"uz": "PRO muddati tugadi. Kunlik mashq rejasi yopildi; natijalaringiz, ovqat tarixi va rasmlaringiz saqlanib qoldi. Davom etish: ilovada Profil → PRO yoki /pro", "ru": "Срок PRO закончился. Ежедневный план тренировок закрыт; ваши результаты, история питания и фото сохранены. Продолжить: Профиль → PRO в приложении или /pro", "en": "Your PRO has ended. The daily training plan is locked; your results, food history and photos are kept. Continue: Profile → PRO in the app, or /pro"},
    "trial_offer": {"uz": "⏰ <b>Faqat 24 soat:</b> birinchi oy <b>{price} so'm</b> (odatda {old} so'm). Ertaga narx odatiy holiga qaytadi.", "ru": "⏰ <b>Только 24 часа:</b> первый месяц <b>{price} сум</b> (обычно {old} сум). Завтра цена вернётся к обычной.", "en": "⏰ <b>24 hours only:</b> first month <b>{price} so'm</b> (usually {old} so'm). Tomorrow the price goes back to normal."},
    "invite_alt": {"uz": "💡 Yoki bepul yo'l: har bir do'stingiz qo'shilsa sizga <b>+3 kun PRO</b>. Pastdagi tugma 👇", "ru": "💡 Или бесплатно: за каждого друга, который присоединится, — <b>+3 дня PRO</b>. Кнопка ниже 👇", "en": "💡 Or the free way: every friend who joins gives you <b>+3 days of PRO</b>. Button below 👇"},
    "card_rejected": {"uz": "❌ Karta to'lovingiz topilmadi. Pul yechilgan bo'lsa, ilovada Profil → PRO → karta bilan to'lashni qayta oching va chek rasmini yuklang.", "ru": "❌ Ваш перевод на карту не найден. Если деньги списаны — откройте в приложении Профиль → PRO → оплата картой и загрузите фото чека.", "en": "❌ We couldn't find your card transfer. If you were charged, open Profile → PRO → pay by card in the app and upload the receipt photo."},
    "trial_used": {"uz": "Siz bepul trialdan allaqachon foydalangansiz yoki PRO faol. PRO: /pro", "ru": "Вы уже использовали пробный период или PRO активен. PRO: /pro", "en": "You've already used the trial or PRO is active. PRO: /pro"},
    "welcome_back": {
        "uz": "👋 Qaytganingiz bilan! Mashq, ovqat va arena Mini App'da. Yangi skan: /scan • Yordam: /help",
        "ru": "👋 С возвращением! Тренировки, питание и арена — в Mini App. Новый скан: /scan • Помощь: /help",
        "en": "👋 Welcome back! Workouts, nutrition and the arena are in the Mini App. New scan: /scan • Help: /help",
    },
    "duel_invite": {
        "uz": "🥊 {name} sizni 30 kunlik 1v1 duelga chaqirdi! Qabul qilish: {link}",
        "ru": "🥊 {name} вызывает вас на 30-дневную дуэль 1v1! Принять: {link}",
        "en": "🥊 {name} challenges you to a 30-day 1v1 duel! Accept: {link}",
    },
    "coach_on": {
        "uz": "🏋️ Trener kabineti yoqildi!\nShogirdlaringizga shu havolani yuboring:\n{link}\n\nShogirdlar: {n}/{max}. Ro'yxat: /students",
        "ru": "🏋️ Кабинет тренера включён!\nОтправьте ученикам эту ссылку:\n{link}\n\nУченики: {n}/{max}. Список: /students",
        "en": "🏋️ Coach cabinet enabled!\nSend this link to your students:\n{link}\n\nStudents: {n}/{max}. List: /students",
    },
    "coach_none": {"uz": "Hali shogird yo'q. Havolani yuboring: {link}", "ru": "Учеников пока нет. Отправьте ссылку: {link}", "en": "No students yet. Share your link: {link}"},
    "coach_header": {"uz": "👥 Shogirdlar ({n}/{max}):", "ru": "👥 Ученики ({n}/{max}):", "en": "👥 Students ({n}/{max}):"},
    "coach_not": {"uz": "Avval /coach bilan trener kabinetini yoqing.", "ru": "Сначала включите кабинет тренера: /coach", "en": "Enable the coach cabinet first with /coach"},
    "coach_linked": {"uz": "✅ Siz {name} trenerning shogirdi bo'ldingiz!", "ru": "✅ Вы стали учеником тренера {name}!", "en": "✅ You are now a student of coach {name}!"},
    "coach_new_student": {"uz": "🆕 Yangi shogird: {name}", "ru": "🆕 Новый ученик: {name}", "en": "🆕 New student: {name}"},
    "coach_full": {"uz": "Bu trenerning joylari to'lgan.", "ru": "У этого тренера нет свободных мест.", "en": "This coach has no free slots."},
}


def msg(key: str, lang: str, **vars) -> str:
    text = MESSAGES[key].get(lang) or MESSAGES[key]["uz"]
    return text.format(**vars) if vars else text
