'use client';

import React, { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { useI18n } from '@/lib/i18n';

export type DifficultyMode = 'easy' | 'middle' | 'hard' | 'survival';

interface Props {
  selectedMode: DifficultyMode;
  onSelect: (mode: DifficultyMode) => void;
}

// Oddiy so'zlar bilan: foydalanuvchi "Survival", "RPE" kabi atamalarni bilishi shart emas
const MODES: { id: DifficultyMode; label: string; desc: string }[] = [
  { id: 'easy', label: 'Yengil', desc: "Charchagan kunlar uchun: kam yuk, bo'g'imlar tiklanadi" },
  { id: 'middle', label: "O'rta", desc: "Har kungi standart: mushak o'stirish uchun eng yaxshi tanlov" },
  { id: 'hard', label: "Og'ir", desc: "Kuchli kunlar uchun: og'irroq vazn, sekin tushirish" },
  { id: 'survival', label: 'Maksimal', desc: "Tajribalilar uchun: dropset va supersetlar, oxirigacha" },
];

export const ModeSelector: React.FC<Props> = ({ selectedMode, onSelect }) => {
  const { t } = useI18n();
  // Mashq/set sonlari foydalanuvchi darajasiga qarab backenddan keladi
  const [info, setInfo] = useState<{ tier: string; modes: Record<string, { total: number; sets: number }> } | null>(null);
  useEffect(() => {
    api('/workouts/modes').then(setInfo).catch(() => {});
  }, []);

  const current = MODES.find((m) => m.id === selectedMode) ?? MODES[1];
  const stats = info?.modes[current.id];

  return (
    <div className="space-y-2">
      <span className="text-xs font-semibold text-slate-400 px-1">{t('Bugungi kuchingiz qanday?')}</span>
      <div role="radiogroup" className="grid grid-cols-4 gap-1 p-1 rounded-2xl bg-white/[0.04] border border-white/5">
        {MODES.map((m) => {
          const on = m.id === selectedMode;
          return (
            <button
              key={m.id}
              role="radio"
              aria-checked={on}
              onClick={() => onSelect(m.id)}
              className={`min-h-[44px] rounded-xl text-[13px] font-bold transition active:scale-95 ${on ? 'bg-lime-400 text-slate-950 shadow-[0_4px_16px_rgba(163,230,53,0.25)]' : 'text-slate-300'}`}
            >
              {t(m.label)}
            </button>
          );
        })}
      </div>
      <p className="text-xs text-slate-400 px-1 leading-relaxed">
        {t(current.desc)}
        {stats ? <span className="text-slate-500"> · {t('{n} ta mashq', { n: stats.total })}, ~{stats.sets} {t('set')}</span> : null}
      </p>
    </div>
  );
};
