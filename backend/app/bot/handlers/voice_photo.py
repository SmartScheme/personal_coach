import html
import logging
from io import BytesIO

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from sqlalchemy import select

from app.bot.handlers.onboarding import begin_questionnaire, coach_reply, meal_from_text, skip_scan_keyboard, t
from app.bot.handlers.share import remember_photo, share_row
from app.bot.keyboards import get_webapp_keyboard
from app.core.config import settings
from app.core.ratelimit import allowed
from app.core.database import async_session_maker
from app.db.models import Archetype, BodyScan, MealLog, User
from app.services.ai_coach import transcribe_voice
from app.services.limits import consume_free, limit_text, refund_free
from app.services.ai_vision import analyze_food_dish, analyze_physique_ram_only
from app.services.progress import add_duel_point, transformation
from app.services.retention_engine import streak_message, update_daily_streak

log = logging.getLogger(__name__)
router = Router()

SCAN_FAIL = {
    "uz": "😕 Hozir rasmni tahlil qila olmadim (AI xizmati band). Muammo yo'q — sozlashni davom ettiramiz, skanni keyinroq qayta yuborasan.",
    "ru": "😕 Сейчас не удалось проанализировать фото (AI занят). Ничего страшного — продолжим настройку, скан отправишь позже.",
    "en": "😕 I couldn't analyze the photo right now (AI busy). No problem — let's continue setup, you can resend the scan later.",
}
FOOD_FAIL = {
    "uz": "😕 Taomni tahlil qilib bo'lmadi. Mini App'da nomini yozib kiritib ko'r: /app",
    "ru": "😕 Не удалось разобрать блюдо. Попробуй ввести текстом в Mini App: /app",
    "en": "😕 Couldn't analyze the dish. Try typing it in the Mini App: /app",
}
VOICE_FAIL = {
    "uz": "😕 Ovozni tushuna olmadim. Matn bilan yozib ko'r.",
    "ru": "😕 Не удалось распознать голос. Напиши текстом.",
    "en": "😕 Couldn't understand the voice note. Please type it.",
}
SCAN_REQUEST = {
    "uz": (
        "<b>📸 2-QADAM: 'AI BODY SCAN' — BEPUL VIZUAL DIAGNOSTIKA</b>\n\n"
        "Oyna oldida tushilgan 1 ta rasmingni (old tomondan) yubor.\n\n"
        "🔒 <i>Maxfiylik: rasm diskka yozilmaydi, faqat RAM orqali tahlil qilinadi va darhol o'chiriladi. Yuzingni berkitishing mumkin.</i>\n\n"
        "AI yog' foizi, oqsoq mushaklar va maqsad tana turi bilan moslik % ni hisoblaydi! 👇"
    ),
    "ru": (
        "<b>📸 ШАГ 2: 'AI BODY SCAN' — БЕСПЛАТНАЯ ВИЗУАЛЬНАЯ ДИАГНОСТИКА</b>\n\n"
        "Отправь 1 фото перед зеркалом (спереди в полный рост).\n\n"
        "🔒 <i>Конфиденциально: фото не сохраняется на диск, обрабатывается в RAM и сразу удаляется. Лицо можно закрыть.</i>\n\n"
        "AI определит процент жира, отстающие мышцы и % совпадения с целевой формой! 👇"
    ),
    "en": (
        "<b>📸 STEP 2: 'AI BODY SCAN' — FREE VISUAL DIAGNOSIS</b>\n\n"
        "Send 1 front-facing mirror photo.\n\n"
        "🔒 <i>Private: the photo is never saved to disk — analyzed in RAM and discarded immediately. You may blur your face.</i>\n\n"
        "AI will estimate body fat, lagging muscles and your target-physique match %! 👇"
    ),
}


# 1. Qahramon tanlanganda Body Scan so'rash (o'tkazib yuborish mumkin)
@router.callback_query(F.data.startswith("hero_"))
async def handle_hero_selection(callback: CallbackQuery):
    hero_id = callback.data.replace("hero_", "", 1)

    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == callback.from_user.id))).scalar_one_or_none()
        hero = (await session.execute(select(Archetype.id).where(Archetype.id == hero_id))).scalar_one_or_none()
        if not user or not hero:
            await callback.answer()
            return
        user.archetype_id = hero_id
        lang = user.lang
        await session.commit()

    await callback.message.edit_text(SCAN_REQUEST.get(lang, SCAN_REQUEST["uz"]), reply_markup=skip_scan_keyboard(lang))
    await callback.answer()


# 2. Rasm kelganda (Body Scan yoki Taom)
@router.message(F.photo)
async def handle_photo(message: Message):
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == message.from_user.id))).scalar_one_or_none()
        if not user:
            await message.answer("/start")
            return

        lang = user.lang
        hero_id = user.archetype_id or "toji_fushiguro"
        if not await allowed("media", user.tg_id, 10, 60):
            await message.answer(t(lang, "slow_down"))
            return

        # Sozlash tugmali savollar bosqichida bo'lsa, rasm skanga ham, ovqatga ham emas
        if not user.is_onboarded and (user.ai_profile or {}).get("step"):
            await message.answer(t(lang, "finish"))
            return

        file_io = BytesIO()  # rasm faqat RAM'da
        await message.bot.download(message.photo[-1].file_id, destination=file_io)
        file_io.seek(0)

        rescan = bool((user.ai_profile or {}).get("rescan"))
        if user.is_onboarded and rescan and not await consume_free(user, "scan"):  # birinchi (onboarding) skan doim bepul
            await message.answer(limit_text("scan", lang))
            return
        if not user.is_onboarded or rescan:
            wait_msg = await message.answer("🔍 <i>AI scanning…</i>")
            arch = (await session.execute(select(Archetype).where(Archetype.id == hero_id))).scalar_one_or_none()
            try:
                scan = await analyze_physique_ram_only(
                    image_bytes=file_io,
                    archetype_id=(getattr(arch, f"name_{lang}", None) or hero_id) if arch else hero_id,
                    archetype_focus_muscles=arch.focus_muscles if arch else ["lats", "upper_chest", "abs"],
                    lang=lang,
                    height_cm=user.height_cm,
                    weight_kg=user.weight_kg,
                    archetype_key=hero_id,
                    target_bf_pct=arch.target_body_fat_pct if arch else None,
                    sex=(user.ai_profile or {}).get("sex", "male"),
                )
            except Exception:
                log.exception("body scan failed")
                if user.is_onboarded:
                    await refund_free(user, "scan")
                await wait_msg.delete()
                await message.answer(SCAN_FAIL.get(lang, SCAN_FAIL["uz"]))
                if not rescan:
                    await begin_questionnaire(message, user.tg_id, lang)
                return
            finally:
                file_io.close()

            session.add(
                BodyScan(
                    user_id=user.id,
                    estimated_bf_min=scan.estimated_bf_min,
                    estimated_bf_max=scan.estimated_bf_max,
                    somatotype=scan.somatotype,
                    strong_muscles=scan.strong_muscles,
                    lagging_muscles=scan.lagging_muscles,
                    posture_issues=scan.posture_issues,
                    hero_match_pct=scan.hero_match_score,
                    ai_feedback_uz=scan.coach_diagnosis_message,
                )
            )
            user.hero_match_pct = scan.hero_match_score
            if rescan:
                user.ai_profile = {k: v for k, v in user.ai_profile.items() if k != "rescan"}
            await session.commit()

            await wait_msg.delete()
            await message.answer(
                f"🧬 <b>AI BODY SCAN</b>\n━━━━━━━━━━━━━━━━━━━\n"
                f"🔥 <b>{html.escape((getattr(arch, f'name_{lang}', None) or hero_id) if arch else hero_id)}:</b> <code>{scan.hero_match_score}%</code>\n"
                f"📊 <b>BF%:</b> <code>{scan.estimated_bf_min}–{scan.estimated_bf_max}%</code>\n"
                f"🦴 <code>{html.escape(scan.somatotype)}</code>\n"
                f"💪 {html.escape(', '.join(scan.strong_muscles))}\n"
                f"⚠️ {html.escape(', '.join(scan.lagging_muscles))}\n\n"
                f"💬 <i>{html.escape(scan.coach_diagnosis_message)}</i>"
            )
            if rescan:
                change = await transformation(session, user)
                if change:
                    await message.answer(
                        f"📈 <b>{change['days']} kun</b>: BF% <b>{change['bf_first']} → {change['bf_last']}</b> ({change['bf_change']:+}) • "
                        f"match <b>{change['match_first']}% → {change['match_last']}%</b> ({change['match_change']:+})"
                    )
                return
            await begin_questionnaire(message, user.tg_id, lang)
            return

        # Allaqachon sozlangan => ovqat rasmi (Vision Calorie Tracker)
        if not await consume_free(user, "food_photo"):
            await message.answer(limit_text("food_photo", lang))
            return
        wait_msg = await message.answer("🍲 <i>…</i>")
        try:
            nutrition = await analyze_food_dish(
                image_bytes=file_io, text_or_voice_input=message.caption or "", lang=lang, region=user.region.value
            )
        except Exception:
            log.exception("food analysis failed")
            await refund_free(user, "food_photo")
            await wait_msg.delete()
            await message.answer(FOOD_FAIL.get(lang, FOOD_FAIL["uz"]))
            return
        finally:
            file_io.close()

        meal = MealLog(
            user_id=user.id, dish_name=nutrition.dish_name, source_type="photo_ai", kcal=nutrition.calories,
            protein_g=nutrition.protein_g, carbs_g=nutrition.carbs_g, fats_g=nutrition.fats_g,
            ai_comment=nutrition.coach_nutrition_tip,
        )
        session.add(meal)
        streak = update_daily_streak(user)
        if streak["status"] != "already_active":
            await add_duel_point(session, user)
        await session.flush()
        meal_id = meal.id  # commit'dan keyin obyekt eskiradi
        await session.commit()
        await remember_photo(meal_id, message.photo[-1].file_id)  # "Do'stga ko'rsatish" kartasi shu rasm bilan

        await wait_msg.delete()
        await message.answer(
            f"🍽 <b>{html.escape(nutrition.dish_name.upper())}</b>\n━━━━━━━━━━━━━━━━━━━\n"
            f"🔥 <code>{nutrition.calories} kkal</code>\n"
            f"🥩 <code>{nutrition.protein_g}g</code> • 🍞 <code>{nutrition.carbs_g}g</code> • 🥑 <code>{nutrition.fats_g}g</code>\n"
            + "".join(f"• {html.escape(i.name)} ~{i.grams} g — {i.kcal} kkal\n" for i in nutrition.items)
            + "\n"
            f"💡 <i>{html.escape(nutrition.coach_nutrition_tip)}</i>\n\n{streak_message(streak, lang)}",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[r for r in [await share_row(lang, meal_id)] if r] + get_webapp_keyboard(lang).inline_keyboard),
        )


# 3. Ovozli xabar: Groq Whisper -> murabbiy suhbati
@router.message(F.voice)
async def handle_voice(message: Message):
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == message.from_user.id))).scalar_one_or_none()
        if not user:
            await message.answer("/start")
            return
        lang = user.lang
        if not user.is_onboarded:
            await message.answer(t(lang, "finish"))
            return

        if not await allowed("media", user.tg_id, 10, 60):
            await message.answer(t(lang, "slow_down"))
            return
        voice = BytesIO()
        await message.bot.download(message.voice.file_id, destination=voice)
        try:
            text = await transcribe_voice(voice.getvalue(), lang)
        except Exception:
            log.exception("transcription failed")
            await message.answer(VOICE_FAIL.get(lang, VOICE_FAIL["uz"]))
            return
        finally:
            voice.close()
        if not text.strip():
            await message.answer(VOICE_FAIL.get(lang, VOICE_FAIL["uz"]))
            return
        # "bugun tushlikka osh yedim" — ovoz bilan aytilgan ovqat darhol yoziladi (rasm olish esdan chiqadi)
        logged = await meal_from_text(session, user, text)
        if logged:
            await message.answer(f"<i>«{html.escape(text)}»</i>\n\n{logged[0]}", reply_markup=logged[1])
            return
        reply = await coach_reply(user, text, session)
    await message.answer(f"<i>«{html.escape(text)}»</i>\n\n{html.escape(reply)}")
