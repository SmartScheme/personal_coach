'use client';

import React from 'react';
import { useI18n } from '@/lib/i18n';

export const WEEKDAYS = ['Du', 'Se', 'Ch', 'Pa', 'Ju', 'Sh', 'Ya'];
export const WEEKDAY_FULL = ['Dushanba', 'Seshanba', 'Chorshanba', 'Payshanba', 'Juma', 'Shanba', 'Yakshanba'];

// Bugungi kun indeksi: 0 = dushanba ... 6 = yakshanba
export const todayIndex = () => (new Date().getDay() + 6) % 7;

// Tajribaga mos tavsiya: yangi — 3 kun (Du/Cho/Ju), o'rta — 4, tajribali — 5
export const suggestedDays = (experience?: string) =>
  experience === 'experienced' ? [0, 1, 3, 4, 5] : experience === 'some' ? [0, 1, 3, 4] : [0, 2, 4];

export function nextTrainingDay(days: number[]): number | null {
  if (!days.length) return null;
  const now = todayIndex();
  for (let i = 1; i <= 7; i++) if (days.includes((now + i) % 7)) return (now + i) % 7;
  return null;
}

export function SchedulePicker({ value, onChange }: { value: number[]; onChange: (days: number[]) => void }) {
  const { t } = useI18n();
  const toggle = (d: number) => onChange(value.includes(d) ? value.filter((x) => x !== d) : [...value, d].sort());
  return (
    <div className="space-y-2">
      <div className="grid grid-cols-7 gap-1">
        {WEEKDAYS.map((d, i) => (
          <button
            key={d}
            onClick={() => toggle(i)}
            aria-pressed={value.includes(i)}
            className={`min-h-[44px] rounded-xl text-sm font-bold transition active:scale-95 ${value.includes(i) ? 'bg-lime-400 text-slate-950' : 'bg-white/[0.05] text-slate-400'}`}
          >
            {t(d)}
          </button>
        ))}
      </div>
      <p className="text-xs text-slate-400">
        {t('Haftasiga {n} kun mashq, {r} kun dam (mushak dam kunida o‘sadi).', { n: value.length, r: 7 - value.length })}
        {value.length > 5 ? ` ${t('Kamida 1–2 kun dam olish tavsiya etiladi.')}` : ''}
      </p>
    </div>
  );
}
