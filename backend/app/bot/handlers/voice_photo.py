from io import BytesIO
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select
from app.core.database import async_session_maker
from app.core.config import settings
from app.db.models import User, Archetype, BodyScan
from app.services.ai_vision import analyze_physique_ram_only, analyze_food_dish
from app.services.ai_coach import transcribe_voice_groq, process_coach_conversation
from app.services.retention_engine import update_daily_streak
from app.bot.keyboards import get_webapp_keyboard

router = Router()

# 1. Qahramon tanlanganda Body Scan so'rash
@router.callback_query(F.data.startswith("hero_"))
async def handle_hero_selection(callback: CallbackQuery):
    hero_id = callback.data.replace("hero_", "")
    tg_id = callback.from_user.id

    async with async_session_maker() as session:
        stmt = select(User).where(User.tg_id == tg_id)
        res = await session.execute(stmt)
        user = res.scalar_one_or_none()
        if user:
            user.archetype_id = hero_id
            await session.commit()
            lang = user.lang
        else:
            lang = "uz"

    scan_requests = {
        "uz": (
            "<b>📸 2-QADAM: 'AI BODY SCAN' — BEPUL VIZUAL DIAGNOSTIKA</b>\n\n"
            "Oyna oldida tushilgan 1 ta rasmingni (old tomondan) yubor.\n\n"
            "🔒 <i>Maxfiylik 100% kafolatlangan: Rasm diskka yozilmaydi, "
            "RAM xotira orqali AI tahlil qilishi bilan 5 soniyada butunlay o'chiriladi. "
            "Yuzingni berkitib tashlashing mumkin.</i>\n\n"
            "AI rasmdan yog' foizi, oqsoq mushaklar va tanlangan qahramon bilan moslik % ni hisoblab beradi! 👇"
        ),
        "ru": (
            "<b>📸 ШАГ 2: 'AI BODY SCAN' — БЕСПЛАТНАЯ ВИЗУАЛЬНАЯ ДИАГНОСТИКА</b>\n\n"
            "Отправь 1 фото перед зеркалом (спереди в полный рост).\n\n"
            "🔒 <i>100% Конфиденциально: Фото не сохраняется на диск, "
            "обрабатывается в оперативной памяти (RAM) и удаляется за 5 секунд. "
            "Лицо можно закрыть.</i>\n\n"
            "AI определит процент жира, отстающие мышцы и % совпадения с героем! 👇"
        ),
        "en": (
            "<b>📸 STEP 2: 'AI BODY SCAN' — FREE VISUAL PHYSIQUE DIAGNOSIS</b>\n\n"
            "Send 1 photo in front of a mirror (front posture).\n\n"
            "🔒 <i>100% Private: Photos are never stored on disk. "
            "Analyzed purely in RAM and destroyed within 5 seconds. "
            "You may blur your face.</i>\n\n"
            "AI will calculate body fat, lagging muscles, and Archetype Match %! 👇"
        )
    }

    await callback.message.edit_text(scan_requests.get(lang, scan_requests["uz"]))
    await callback.answer()


# 2. Rasm kelganda (Body Scan yoki Taom)
@router.message(F.photo)
async def handle_photo(message: Message):
    tg_id = message.from_user.id
    caption = message.caption or ""

    async with async_session_maker() as session:
        stmt = select(User).where(User.tg_id == tg_id)
        res = await session.execute(stmt)
        user = res.scalar_one_or_none()
        if not user:
            return

        lang = user.lang
        hero_id = user.archetype_id or "toji_fushiguro"

        # Rasmni RAM xotiraga yuklab olish
        photo = message.photo[-1]
        file_io = BytesIO()
        await message.bot.download(photo.file_id, destination=file_io)
        file_io.seek(0)

        # Agar foydalanuvchi hali onboarding qilmagan bo'lsa -> Body Scan
        if not user.is_onboarded:
            wait_msg = await message.answer(
                "🔍 <i>AI formangizni skaner qilmoqda va proporsiyalarni solishtirmoqda... (3-5 soniya)</i>"
                if lang == "uz" else "🔍 <i>AI сканирует форму и вычисляет пропорции...</i>"
            )

            # Archetype mushaklarini aniqlash
            archetype_stmt = select(Archetype).where(Archetype.id == hero_id)
            arch_res = await session.execute(archetype_stmt)
            arch = arch_res.scalar_one_or_none()
            focus_muscles = arch.focus_muscles if arch else ["lats", "upper_chest", "abs"]

            scan_result = await analyze_physique_ram_only(
                image_bytes=file_io,
                archetype_id=hero_id,
                archetype_focus_muscles=focus_muscles,
                lang=lang,
                height_cm=user.height_cm,
                weight_kg=user.weight_kg
            )

            # Bazaga tahlilni saqlash
            new_scan = BodyScan(
                user_id=user.id,
                estimated_bf_min=scan_result.estimated_bf_min,
                estimated_bf_max=scan_result.estimated_bf_max,
                somatotype=scan_result.somatotype,
                strong_muscles=scan_result.strong_muscles,
                lagging_muscles=scan_result.lagging_muscles,
                posture_issues=scan_result.posture_issues,
                hero_match_pct=scan_result.hero_match_score,
                ai_feedback_uz=scan_result.coach_diagnosis_message
            )
            user.hero_match_pct = scan_result.hero_match_score
            session.add(new_scan)
            await session.commit()

            report = (
                f"🧬 <b>AI VIZUAL TAHLIL NATIJASI</b>\n"
                f"━━━━━━━━━━━━━━━━━━━\n"
                f"🔥 <b>{hero_id.upper()} Moslik:</b> <code>{scan_result.hero_match_score}%</code>\n"
                f"📊 <b>Yog' foizi (BF%):</b> <code>{scan_result.estimated_bf_min}% - {scan_result.estimated_bf_max}%</code>\n"
                f"🦴 <b>Tana turi:</b> <code>{scan_result.somatotype}</code>\n"
                f"💪 <b>Yetakchi mushaklar:</b> <code>{', '.join(scan_result.strong_muscles)}</code>\n"
                f"⚠️ <b>Orqada qolgan (Lagging):</b> <code>{', '.join(scan_result.lagging_muscles)}</code>\n\n"
                f"💬 <b>Murabbiy fikri:</b>\n<i>{scan_result.coach_diagnosis_message}</i>\n\n"
                f"❓ <b>Navbatdagi qadam:</b>\n{scan_result.first_coach_question}"
            )

            await wait_msg.delete()
            await message.answer(report)

        else:
            # Agar foydalanuvchi allaqachon ro'yxatdan o'tgan bo'lsa -> Ovqat tahlili (Vision Calorie Tracker)
            wait_msg = await message.answer("🍲 <i>Taom tahlil qilinmoqda...</i>")
            nutrition = await analyze_food_dish(
                image_bytes=file_io,
                text_or_voice_input=caption,
                lang=lang,
                region=user.region.value
            )

            # Strikni yangilash
            streak_info = update_daily_streak(user)
            await session.commit()

            food_report = (
                f"🍽 <b>{nutrition.dish_name.upper()}</b>\n"
                f"━━━━━━━━━━━━━━━━━━━\n"
                f"🔥 <b>Kaloriya:</b> <code>{nutrition.calories} kkal</code>\n"
                f"🥩 <b>Oqsil (Protein):</b> <code>{nutrition.protein_g}g</code>\n"
                f"🍞 <b>Uglevod (Carbs):</b> <code>{nutrition.carbs_g}g</code>\n"
                f"🥑 <b>Yog' (Fats):</b> <code>{nutrition.fats_g}g</code>\n\n"
                f"💡 <i>{nutrition.coach_nutrition_tip}</i>\n\n"
                f"{streak_info['msg_uz']}"
            )

            await wait_msg.delete()
            await message.answer(food_report, reply_markup=get_webapp_keyboard(lang))


# 3. Ovozli xabar (Voice-to-Text va Jonli Murabbiy Suhbat)
@router.message(F.voice)
async def handle_voice(message: Message):
    tg_id = message.from_user.id

    async with async_session_maker() as session:
        stmt = select(User).where(User.tg_id == tg_id)
        res = await session.execute(stmt)
        user = res.scalar_one_or_none()
        if not user:
            return

        lang = user.lang
        voice_bytes = BytesIO()
        await message.bot.download(message.voice.file_id, destination=voice_bytes)

        # Groq Whisper orqali matnga o'girish
        text = await transcribe_voice_groq(voice_bytes.getvalue(), settings.GROQ_API_KEY)

        # Matnli suhbat AI murabbiyiga uzatiladi
        chat_resp = await process_coach_conversation(
            user_lang=lang,
            body_scan_summary=f"Hero: {user.archetype_id}, Match: {user.hero_match_pct}%",
            archetype_name=user.archetype_id or "Champion",
            chat_history=[{"role": "user", "content": text}]
        )

        if chat_resp.is_onboarding_complete:
            user.is_onboarded = True
            await session.commit()

            congrats = {
                "uz": (
                    f"<i>«{text}»</i>\n\n"
                    f"{chat_resp.reply_message}\n\n"
                    "🎉 <b>SHAXSIY MASHQ VA OVQATLANISH PROTOKOLING TAYYOR!</b>\n"
                    "Titan standartidagi 6–10 talik mashg'ulotlar, mushaklar tiklanishi xaritasi va "
                    "progressiv yuklamang Mini App ichida kutmoqda! 👇"
                ),
                "ru": (
                    f"<i>«{text}»</i>\n\n"
                    f"{chat_resp.reply_message}\n\n"
                    "🎉 <b>ТВОЙ ИНДИВИДУАЛЬНЫЙ ПЛАН ПОЛНОСТЬЮ ГОТОВ!</b>\n"
                    "Заходи в Mini App, чтобы увидеть сегодняшнюю тренировку и карту восстановления! 👇"
                )
            }
            await message.answer(
                congrats.get(lang, congrats["uz"]),
                reply_markup=get_webapp_keyboard(lang)
            )
        else:
            await message.answer(f"<i>«{text}»</i>\n\n{chat_resp.reply_message}")
