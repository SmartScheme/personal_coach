'use client';

import React from 'react';
import { useI18n } from '@/lib/i18n';

export interface AvatarState {
  level: number; // 1-5
  label: string;
  score: number;
}

const LABEL_UZ: Record<string, string> = { Dehydrated: 'Suvsiz', Skinny: 'Oriq', Fit: 'Forma', Pumped: 'Pamp', Titan: 'Titan' };
const COLORS = ['#64748b', '#94a3b8', '#34d399', '#2dd4bf', '#fbbf24'];
const HINTS = [
  "So'liyapsan — bugun mashq qil va oqsilni to'ldir!",
  "Tiklanish kerak: mashq va oqsil normasi.",
  "Yaxshi forma! Olovni uzma.",
  "Pamp! Shu sur'atda davom et.",
  "Titan darajasi — mukammal intizom!",
];

// Avatar mashq, oqsil va olov bo'yicha "bo'rtadi" yoki "so'liydi" (backend hisoblaydi)
export function AvatarCard({ avatar }: { avatar: AvatarState }) {
  const { t } = useI18n();
  const lvl = Math.max(1, Math.min(5, avatar.level));
  const shoulder = 22 + lvl * 7; // yelka kengligi
  const waist = 24 - lvl;
  const color = COLORS[lvl - 1];
  const cx = 60;

  return (
    <div className="bg-white/[0.04] border border-white/5 rounded-2xl p-4 flex items-center gap-4">
      <svg viewBox="0 0 120 150" className="w-20 h-24 shrink-0" role="img" aria-label={`Avatar: ${avatar.label}`}>
        <circle cx={cx} cy="20" r="13" fill={color} opacity="0.9" />
        <path d={`M${cx - shoulder} 42 L${cx + shoulder} 42 L${cx + waist} 100 L${cx - waist} 100 Z`} fill={color} opacity="0.85" />
        <rect x={cx - shoulder - 11} y="44" width="10" height="46" rx="5" fill={color} opacity="0.7" />
        <rect x={cx + shoulder + 1} y="44" width="10" height="46" rx="5" fill={color} opacity="0.7" />
        <rect x={cx - waist + 2} y="100" width="11" height="44" rx="5" fill={color} opacity="0.7" />
        <rect x={cx + waist - 13} y="100" width="11" height="44" rx="5" fill={color} opacity="0.7" />
      </svg>
      <div className="flex-1 space-y-1">
        <span className="text-[10px] uppercase font-bold tracking-wider text-slate-400">{t("Virtual avatar")}</span>
        <h3 className="font-extrabold text-white text-base">
          {t(LABEL_UZ[avatar.label] ?? avatar.label)} <span className="text-xs text-slate-400 font-semibold">• {lvl}/5</span>
        </h3>
        <p className="text-[11px] text-slate-400">{t(HINTS[lvl - 1])}</p>
        <p className="text-[10px] text-slate-500">{t("Olov, oqsil va mashq muntazamligidan hisoblanadi.")}</p>
      </div>
    </div>
  );
}
