'use client';

import React from 'react';
import Link from 'next/link';
import { AlertTriangle } from 'lucide-react';
import { ApiError } from '@/lib/api';
import { getTelegramWebApp } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

const BOT = process.env.NEXT_PUBLIC_BOT_USERNAME;

// Xatoni foydalanuvchiga nima qilish kerakligi bilan ko'rsatadi
export function ErrorCard({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const { t } = useI18n();
  const status = error instanceof ApiError ? error.status : 0;

  let title = 'Ulanishda muammo';
  let text = "Internetni tekshirib, qayta urinib ko'ring.";
  if (status === 401) {
    title = 'Telegram orqali oching';
    text = "Bu ilova faqat Telegram ichida, botdagi tugma orqali ochiladi.";
  } else if (status === 404) {
    title = 'Avval botda ro‘yxatdan o‘ting';
    text = "Botga o'tib /start bosing, til va qahramonni tanlang — keyin bu yerga qayting.";
  } else if (status === 403) {
    title = 'Kabinet yoqilmagan';
    text = "Botga /coach yuboring — trener kabineti yoqiladi.";
  } else if (status === 402) {
    title = 'PRO kerak';
    text = "1-kungi mashq bepul edi. Davom etish uchun PRO obunani yoqing.";
  } else if (status >= 500) {
    title = 'Server xatosi';
    text = "Biz tuzatyapmiz. Bir ozdan keyin qayta urinib ko'ring.";
  }

  const openBot = () => {
    const url = `https://t.me/${BOT}`;
    const tg = getTelegramWebApp();
    if (tg?.openTelegramLink) tg.openTelegramLink(url);
    else window.open(url, '_blank');
  };

  return (
    <div className="bg-white/[0.04] border border-white/5 rounded-2xl p-6 text-center space-y-3">
      <AlertTriangle className="w-8 h-8 text-amber-400 mx-auto" />
      <h3 className="font-bold text-white text-sm">{t(title)}</h3>
      <p className="text-xs text-slate-400">{t(text)}</p>
      <div className="flex gap-2 justify-center">
        {status === 404 && BOT && (
          <button onClick={openBot} className="px-4 py-2 rounded-xl bg-lime-500 text-slate-950 font-bold text-xs">
            {t("Botni ochish")}
          </button>
        )}
        {status === 402 && (
          <Link href="/profile?pro=1" className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs">
            {t("PRO ni ochish")}
          </Link>
        )}
        {onRetry && status !== 402 && (
          <button onClick={onRetry} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-200 font-bold text-xs border border-slate-700">
            {t("Qayta urinish")}
          </button>
        )}
      </div>
    </div>
  );
}
