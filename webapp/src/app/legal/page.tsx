'use client';

import React from 'react';
import Link from 'next/link';
import { ChevronLeft } from 'lucide-react';
import { useI18n } from '@/lib/i18n';

const UPDATED = '2026-11-04';

type Section = { h: string; p: string[] };
type Doc = { title: string; intro: string; privacy: Section[]; termsTitle: string; terms: Section[]; back: string };

// Maxfiylik siyosati va foydalanish shartlari — ilovada nima yig'ilishi va qanday ishlatilishiga to'liq mos
const DOCS: Record<'uz' | 'ru' | 'en', Doc> = {
  uz: {
    title: 'Maxfiylik siyosati',
    intro: `Oxirgi yangilanish: ${UPDATED}. Bu hujjat Peak AI Fitness Coach (Telegram bot va Mini App) qanday ma'lumot yig'ishi, nima uchun va qanday saqlashini tushuntiradi.`,
    privacy: [
      { h: '1. Qanday ma’lumot yig‘amiz', p: [
        'Telegram ma’lumotlari: ID, ism, username, til — hisobingizni tanish uchun.',
        'Tana ma’lumotlari: bo‘y, vazn, yosh, jins, maqsad, tajriba, jarohatlar — rejani hisoblash uchun.',
        'Faoliyat: bajarilgan mashqlar, vaznlar, ovqat yozuvlari, suv, xarid ro‘yxati belgilari.',
        'Rasmlar: ovqat rasmi va bot orqali yuborilgan tana skani faqat tahlil uchun vaqtincha ishlatiladi va saqlanmaydi. Progress (oldin/keyin) va profil rasmi faqat siz roziligingizni bergandan keyin saqlanadi.',
        'Jonli kamera: video telefoningizning o‘zida tahlil qilinadi va hech qayerga yuborilmaydi. Texnika tekshiruvi uchun yuborilgan video kadrlari saqlanmaydi.',
        'Murabbiy bilan suhbat: oxirgi xabarlar 7 kun davomida saqlanadi (suhbat davomiyligi uchun).',
        'To‘lovlar: summa, vaqt va holat. Karta ma’lumotlari bizga kelmaydi — ularni Telegram yoki Payme qayta ishlaydi.',
      ]},
      { h: '2. Ma’lumotdan qanday foydalanamiz', p: [
        'Shaxsiy mashq va ovqat rejasini tuzish, natijani kuzatish, eslatmalar yuborish.',
        'Rasm, matn va savollaringiz tahlil uchun sun’iy intellekt xizmatiga (Microsoft Azure OpenAI) yuboriladi. Ular reklama yoki boshqa maqsadda ishlatilmaydi.',
        'Ma’lumotlaringizni sotmaymiz va reklama uchun uchinchi tomonga bermaymiz.',
      ]},
      { h: '3. Saqlash va himoya', p: [
        'Ma’lumotlar himoyalangan serverda saqlanadi, kirish faqat Telegram imzosi orqali.',
        'Rasmlardan joylashuv (GPS) va boshqa metama’lumotlar olib tashlanadi; rasmlarni faqat siz ko‘rasiz.',
      ]},
      { h: '4. Sizning huquqlaringiz', p: [
        'Profilda ma’lumotlaringizni o‘zgartirishingiz, alohida rasmlarni o‘chirishingiz mumkin.',
        'Profil → “Hisobni o‘chirish” barcha shaxsiy ma’lumotlarni darhol va butunlay o‘chiradi. To‘lov yozuvlari qonun talabi bilan egasiz (anonim) holda qoladi.',
      ]},
      { h: '5. Voyaga yetmaganlar', p: [
        '18 yoshgacha bo‘lgan foydalanuvchilar ota-ona yoki vasiy roziligi bilan foydalanadi. Ular uchun keskin kaloriya kamaytirish rejalari berilmaydi.',
      ]},
      { h: '6. Aloqa', p: ['Savol yoki so‘rov uchun botga yozing — murabbiy bo‘limi orqali yoki /help buyrug‘i bilan.'] },
    ],
    termsTitle: 'Foydalanish shartlari',
    terms: [
      { h: '1. Tibbiy maslahat emas', p: ['Ilova umumiy fitnes va ovqatlanish tavsiyalarini beradi, shifokor maslahatining o‘rnini bosmaydi. Kasallik, jarohat yoki homiladorlikda mashg‘ulotdan oldin shifokor bilan maslahatlashing. Og‘riq sezsangiz — to‘xtating.'] },
      { h: '2. Javobgarlik', p: ['Mashqlarni o‘z holatingizga mos va xavfsiz bajarish sizning javobgarligingizda. AI tahlillari (kaloriya, yog‘ foizi, texnika) taxminiy.'] },
      { h: '3. PRO obuna', p: ['PRO Telegram Stars yoki Payme orqali sotib olinadi va ko‘rsatilgan muddatga beriladi. Stars to‘lovlari Telegram qoidalari asosida, Payme to‘lovlari Payme qoidalari asosida qaytariladi. Pul qaytarilsa, PRO muddati ham bekor qilinadi.'] },
      { h: '4. Taqiqlangan foydalanish', p: ['Boshqa odamning rasmini uning roziligisiz yuklash, tizimni buzishga urinish va xizmatdan noqonuniy maqsadda foydalanish taqiqlanadi.'] },
      { h: '5. O‘zgarishlar', p: ['Shartlar o‘zgarsa, ilovada yangi sana bilan e’lon qilinadi.'] },
    ],
    back: 'Orqaga',
  },
  ru: {
    title: 'Политика конфиденциальности',
    intro: `Последнее обновление: ${UPDATED}. Документ объясняет, какие данные собирает Peak AI Fitness Coach (Telegram-бот и Mini App), зачем и как хранит.`,
    privacy: [
      { h: '1. Какие данные мы собираем', p: [
        'Данные Telegram: ID, имя, username, язык — чтобы узнавать ваш аккаунт.',
        'Данные тела: рост, вес, возраст, пол, цель, опыт, травмы — для расчёта плана.',
        'Активность: тренировки, веса, записи питания, вода, отметки списка покупок.',
        'Фото: фото еды и скан тела через бота используются только для анализа и не сохраняются. Фото прогресса (до/после) и фото профиля сохраняются только с вашего согласия.',
        'Живая камера: видео анализируется на вашем телефоне и никуда не отправляется. Кадры для проверки техники не сохраняются.',
        'Чат с тренером: последние сообщения хранятся 7 дней (для контекста беседы).',
        'Платежи: сумма, время и статус. Данные карты к нам не поступают — их обрабатывают Telegram или Payme.',
      ]},
      { h: '2. Как мы используем данные', p: [
        'Персональный план тренировок и питания, отслеживание результата, напоминания.',
        'Фото, тексты и вопросы отправляются для анализа в сервис ИИ (Microsoft Azure OpenAI). Они не используются для рекламы.',
        'Мы не продаём данные и не передаём их третьим лицам для рекламы.',
      ]},
      { h: '3. Хранение и защита', p: [
        'Данные хранятся на защищённом сервере, доступ — только по подписи Telegram.',
        'Из фото удаляются геолокация (GPS) и метаданные; фото видите только вы.',
      ]},
      { h: '4. Ваши права', p: [
        'В профиле можно изменить данные и удалить отдельные фото.',
        'Профиль → «Удалить аккаунт» сразу и навсегда удаляет все личные данные. Записи о платежах по закону остаются в обезличенном виде.',
      ]},
      { h: '5. Несовершеннолетние', p: ['Пользователи младше 18 лет пользуются сервисом с согласия родителей или опекуна. Для них не назначаются жёсткие дефициты калорий.'] },
      { h: '6. Связь', p: ['По вопросам пишите боту — в разделе «Тренер» или командой /help.'] },
    ],
    termsTitle: 'Условия использования',
    terms: [
      { h: '1. Не медицинская консультация', p: ['Приложение даёт общие рекомендации по фитнесу и питанию и не заменяет врача. При заболеваниях, травмах или беременности проконсультируйтесь с врачом. При боли — остановитесь.'] },
      { h: '2. Ответственность', p: ['Вы сами отвечаете за безопасное выполнение упражнений. Оценки ИИ (калории, процент жира, техника) приблизительны.'] },
      { h: '3. Подписка PRO', p: ['PRO покупается через Telegram Stars или Payme на указанный срок. Возвраты — по правилам Telegram и Payme соответственно. При возврате срок PRO отменяется.'] },
      { h: '4. Запрещено', p: ['Загружать фото других людей без их согласия, пытаться взломать сервис, использовать его в незаконных целях.'] },
      { h: '5. Изменения', p: ['Об изменениях условий сообщается в приложении с новой датой.'] },
    ],
    back: 'Назад',
  },
  en: {
    title: 'Privacy Policy',
    intro: `Last updated: ${UPDATED}. This explains what Peak AI Fitness Coach (Telegram bot and Mini App) collects, why, and how it is stored.`,
    privacy: [
      { h: '1. What we collect', p: [
        'Telegram data: ID, name, username, language — to recognise your account.',
        'Body data: height, weight, age, sex, goal, experience, injuries — to calculate your plan.',
        'Activity: workouts, weights, food logs, water, shopping list ticks.',
        'Photos: food photos and bot body scans are used only for analysis and are not stored. Progress (before/after) and profile photos are stored only with your consent.',
        'Live camera: video is analysed on your phone and never sent anywhere. Frames sent for a technique check are not stored.',
        'Coach chat: recent messages are kept for 7 days (for conversation context).',
        'Payments: amount, time and status. Card details never reach us — Telegram or Payme process them.',
      ]},
      { h: '2. How we use data', p: [
        'Personal workout and meal plans, progress tracking, reminders.',
        'Photos, texts and questions are sent to an AI service (Microsoft Azure OpenAI) for analysis. They are not used for advertising.',
        'We do not sell your data or share it with third parties for advertising.',
      ]},
      { h: '3. Storage and security', p: [
        'Data is stored on a protected server; access requires a Telegram signature.',
        'Location (GPS) and other metadata are stripped from photos; only you can see your photos.',
      ]},
      { h: '4. Your rights', p: [
        'You can edit your data and delete individual photos in your profile.',
        'Profile → “Delete account” permanently deletes all personal data immediately. Payment records remain anonymised as required by law.',
      ]},
      { h: '5. Minors', p: ['Users under 18 use the service with a parent’s or guardian’s consent. Aggressive calorie deficits are not prescribed to them.'] },
      { h: '6. Contact', p: ['For questions, message the bot — in the Coach section or with /help.'] },
    ],
    termsTitle: 'Terms of Use',
    terms: [
      { h: '1. Not medical advice', p: ['The app gives general fitness and nutrition guidance and does not replace a doctor. With an illness, injury or pregnancy, consult a doctor before training. Stop if you feel pain.'] },
      { h: '2. Responsibility', p: ['You are responsible for exercising safely. AI estimates (calories, body fat, technique) are approximate.'] },
      { h: '3. PRO subscription', p: ['PRO is bought with Telegram Stars or Payme for the stated period. Refunds follow Telegram’s and Payme’s rules respectively; a refund cancels the PRO period.'] },
      { h: '4. Prohibited use', p: ['Uploading other people’s photos without consent, attempting to break the service, or using it unlawfully.'] },
      { h: '5. Changes', p: ['Changes are announced in the app with a new date.'] },
    ],
    back: 'Back',
  },
};

export default function LegalPage() {
  const { lang } = useI18n();
  const d = DOCS[(lang as 'uz' | 'ru' | 'en') in DOCS ? (lang as 'uz' | 'ru' | 'en') : 'uz'];
  const block = (sections: Section[]) =>
    sections.map((s) => (
      <section key={s.h} className="space-y-1.5">
        <h3 className="font-bold text-white">{s.h}</h3>
        {s.p.map((x) => <p key={x} className="text-sm text-slate-300 leading-relaxed">{x}</p>)}
      </section>
    ));
  return (
    <div className="space-y-5 pb-4">
      <Link href="/profile" className="inline-flex items-center gap-1 text-sm text-slate-400 min-h-[44px]">
        <ChevronLeft className="w-4 h-4" /> {d.back}
      </Link>
      <h1 className="text-2xl font-black text-white">{d.title}</h1>
      <p className="text-xs text-slate-500">{d.intro}</p>
      {block(d.privacy)}
      <h2 id="terms" className="text-xl font-black text-white pt-4">{d.termsTitle}</h2>
      {block(d.terms)}
    </div>
  );
}
