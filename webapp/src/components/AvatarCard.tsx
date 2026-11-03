'use client';

import React from 'react';
import type { Slug } from 'react-muscle-highlighter';
import { useI18n } from '@/lib/i18n';
import { BodyModel } from '@/components/BodyModel';

// Daraja oshgan sari ko'proq mushak "yonadi" (1-daraja: 4 ta, 5-daraja: hammasi)
const AVATAR_MUSCLES: Slug[] = ['chest', 'abs', 'biceps', 'deltoids', 'quadriceps', 'obliques', 'forearm', 'triceps', 'calves', 'trapezius', 'adductors', 'tibialis'];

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
  const color = COLORS[lvl - 1];

  return (
    <div className="bg-white/[0.04] border border-white/5 rounded-2xl p-4 flex items-center gap-4">
      <BodyModel
        colors={Object.fromEntries(AVATAR_MUSCLES.slice(0, 2 + lvl * 2).map((s) => [s, color]))}
        side="front"
        className="w-14 h-28 shrink-0"
      />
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
