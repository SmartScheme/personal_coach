'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { Gift, Timer } from 'lucide-react';
import { api } from '@/lib/api';
import { useI18n } from '@/lib/i18n';

interface Status { active: boolean; kind?: 'trial' | 'offer'; days_left?: number; hours_left?: number; workouts?: number; meals?: number; bf?: [number, number] | null; price_uzs?: number; regular_price_uzs?: number }

const som = (n: number) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');

// Bepul PRO hisoblagichi: necha kun qoldi + shu davrdagi shaxsiy natija ("nimani yo'qotasan"); trial tugagach — 24 soatlik narx
export function TrialCountdown() {
  const { t } = useI18n();
  const [s, setS] = useState<Status | null>(null);

  useEffect(() => {
    api('/users/trial-status').then(setS).catch(() => {});
  }, []);

  if (!s?.active) return null;
  const offer = s.kind === 'offer';
  const left = offer || (s.days_left ?? 0) < 1 ? t('{h} soat', { h: s.hours_left ?? 0 }) : t('{d} kun', { d: s.days_left ?? 0 });
  const stats = [
    s.workouts ? t('{n} ta mashg‘ulot', { n: s.workouts }) : null,
    s.meals ? t('{n} ta ovqat', { n: s.meals }) : null,
    s.bf ? `${t("yog'")} ${s.bf[0]}–${s.bf[1]}%` : null,
  ].filter(Boolean);

  return (
    <section className={`rounded-3xl p-4 space-y-2.5 border ${offer ? 'bg-gradient-to-br from-rose-500/20 to-amber-400/10 border-rose-400/40' : 'bg-gradient-to-br from-amber-400/15 to-lime-400/10 border-amber-400/30'}`}>
      <div className="flex items-center gap-3">
        <span className={`w-10 h-10 rounded-2xl flex items-center justify-center shrink-0 ${offer ? 'bg-rose-500' : 'bg-amber-400'}`}>
          {offer ? <Timer className="w-5 h-5 text-white" aria-hidden /> : <Gift className="w-5 h-5 text-slate-950" aria-hidden />}
        </span>
        <div className="min-w-0">
          <p className="font-black text-white">
            {offer ? t('Maxsus narx: {l} qoldi', { l: left }) : t('Bepul PRO: {l} qoldi', { l: left })}
          </p>
          <p className="text-xs text-slate-300">
            {stats.length ? `${t('Natijangiz:')} ${stats.join(' · ')}` : t('Bugun birinchi mashqni qiling — natija shu yerda ko‘rinadi.')}
          </p>
        </div>
      </div>
      {offer ? (
        <Link href="/profile?pro=1" className="block w-full min-h-[48px] rounded-xl bg-rose-500 text-white font-black text-sm text-center leading-[48px]">
          {t('Birinchi oy {p} so‘m', { p: som(s.price_uzs ?? 0) })} <s className="opacity-70 font-semibold">{som(s.regular_price_uzs ?? 0)}</s>
        </Link>
      ) : (
        <p className="text-[11px] text-slate-400">{t('Tugagach: kunlik reja, vaznlar va cheksiz AI yopiladi. Natijalaringiz saqlanadi.')}</p>
      )}
    </section>
  );
}
