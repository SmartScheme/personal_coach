'use client';

import React from 'react';
import Link from 'next/link';
import { Flame, Utensils, Zap, Shield } from 'lucide-react';
import { useI18n } from '@/lib/i18n';

// Olov: bugun yoqilmagan bo'lsa — eng arzon ikki yo'l (ovqat yozish yoki 10 daqiqalik mashq); yoqilgan bo'lsa — rekord va himoya
export function StreakCard({ days, today, best, freezes }: { days: number; today: boolean; best: number; freezes: number }) {
  const { t } = useI18n();

  if (today) {
    return (
      <section className="flex items-center gap-3 rounded-2xl px-4 py-3 bg-orange-500/10 border border-orange-400/25">
        <Flame className="w-7 h-7 fill-orange-400 text-orange-400 shrink-0" aria-hidden />
        <div className="flex-1 min-w-0">
          <p className="font-black text-white">{t('{n} kunlik olov — bugun yoqildi ✓', { n: days })}</p>
          <p className="text-[11px] text-slate-400">{t('Rekord: {n} kun', { n: Math.max(best, days) })}</p>
        </div>
        <span className="flex items-center gap-1 text-xs text-sky-300" title={t('Muzlatish: bitta o‘tkazib yuborilgan kun olovni o‘chirmaydi')}>
          <Shield className="w-4 h-4" aria-hidden /> {freezes}
        </span>
      </section>
    );
  }

  return (
    <section className="rounded-3xl p-4 space-y-3 bg-gradient-to-br from-orange-500/25 to-red-500/10 border border-orange-400/40">
      <div className="flex items-center gap-3">
        <Flame className="w-10 h-10 text-orange-400 shrink-0 animate-pulse" aria-hidden />
        <div className="min-w-0">
          <p className="font-black text-white leading-tight">
            {days > 0 ? t('{n} kunlik olovingiz bugun hali yoqilmadi', { n: days }) : t('Bugun olovni yoqing')}
          </p>
          <p className="text-xs text-slate-300 mt-0.5">{t('Bitta ovqat yozish yoki 10 daqiqalik mashq yetarli.')}</p>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-2">
        <Link href="/nutrition" className="min-h-[48px] rounded-xl bg-orange-400 text-slate-950 font-black text-sm flex items-center justify-center gap-1.5 active:scale-[0.98] transition">
          <Utensils className="w-4 h-4" aria-hidden /> {t('Ovqat yozish')}
        </Link>
        <Link href="/workout?quick=1" className="min-h-[48px] rounded-xl bg-slate-950/60 border border-white/10 text-white font-bold text-sm flex items-center justify-center gap-1.5 active:scale-[0.98] transition">
          <Zap className="w-4 h-4" aria-hidden /> {t('10 daqiqa mashq')}
        </Link>
      </div>
    </section>
  );
}
