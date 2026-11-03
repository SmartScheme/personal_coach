'use client';

import React from 'react';
import type { Slug } from 'react-muscle-highlighter';
import { BodyModel } from '@/components/BodyModel';

interface Build {
  female: boolean;
  focus: Slug[]; // maqsad tanada eng ko'p ishlanadigan mushaklar
}

// Har bir maqsad tana turi: anatomik modelda urg'u beriladigan mushaklar
export const BUILDS: Record<string, Build> = {
  toji_fushiguro: { female: false, focus: ['deltoids', 'upper-back', 'trapezius', 'abs', 'obliques'] },
  guts_berserk: { female: false, focus: ['trapezius', 'upper-back', 'lower-back', 'quadriceps', 'hamstring', 'gluteal', 'forearm'] },
  baki_hanma: { female: false, focus: ['abs', 'obliques', 'forearm', 'biceps', 'triceps', 'calves'] },
  cbum_classic: { female: false, focus: ['chest', 'deltoids', 'upper-back', 'quadriceps'] },
  fight_club: { female: false, focus: ['abs', 'obliques', 'chest', 'deltoids'] },
  athletic_hourglass: { female: true, focus: ['gluteal', 'quadriceps', 'hamstring', 'deltoids', 'abs'] },
  toned_lean: { female: true, focus: ['abs', 'obliques', 'gluteal', 'quadriceps', 'triceps'] },
};

const FALLBACK: Build = { female: false, focus: [] };
const FOCUS_COLOR = '#a3e635';

// Maqsad tana turi: oldi va orqa anatomik ko'rinish, urg'u mushaklari yashil
export function PhysiqueArt({ id, className = '' }: { id: string; className?: string }) {
  const b = BUILDS[id] ?? FALLBACK;
  const colors = Object.fromEntries(b.focus.map((s) => [s, FOCUS_COLOR])) as Partial<Record<Slug, string>>;
  const gender = b.female ? 'female' : 'male';
  return (
    <div className={`flex items-center justify-center rounded-xl bg-gradient-to-b from-slate-900 to-slate-800/60 p-1 ${className}`} role="img" aria-label={id}>
      <BodyModel colors={colors} side="front" gender={gender} className="h-full flex-1 min-w-0" />
      <BodyModel colors={colors} side="back" gender={gender} className="h-full flex-1 min-w-0" />
    </div>
  );
}
