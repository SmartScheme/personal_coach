'use client';

import React from 'react';

type Zone = 'shoulders' | 'chest' | 'abs' | 'back' | 'arms' | 'legs' | 'waist';

interface Build {
  shoulder: number; // yelka kengligi
  waist: number;
  hip: number;
  leg: number;
  arm: number;
  female: boolean;
  glow: Zone[]; // urg'u beriladigan zonalar
}

// Har bir maqsad tana turining siluet parametrlari (erkak va ayol shakllari)
export const BUILDS: Record<string, Build> = {
  toji_fushiguro: { shoulder: 56, waist: 30, hip: 34, leg: 17, arm: 11, female: false, glow: ['shoulders', 'back', 'abs'] },
  guts_berserk: { shoulder: 62, waist: 46, hip: 46, leg: 22, arm: 15, female: false, glow: ['back', 'legs', 'arms'] },
  baki_hanma: { shoulder: 52, waist: 32, hip: 36, leg: 18, arm: 12, female: false, glow: ['abs', 'arms'] },
  cbum_classic: { shoulder: 64, waist: 30, hip: 36, leg: 19, arm: 13, female: false, glow: ['shoulders', 'chest'] },
  fight_club: { shoulder: 50, waist: 28, hip: 33, leg: 16, arm: 10, female: false, glow: ['abs', 'chest'] },
  athletic_hourglass: { shoulder: 46, waist: 26, hip: 50, leg: 22, arm: 9, female: true, glow: ['legs', 'shoulders', 'waist'] },
  toned_lean: { shoulder: 44, waist: 30, hip: 42, leg: 17, arm: 9, female: true, glow: ['abs', 'legs'] },
};

const FALLBACK: Build = { shoulder: 52, waist: 32, hip: 38, leg: 18, arm: 11, female: false, glow: [] };

// Tanlangan maqsad tana turining oddiy, universal siluet rasmi (qahramon/belgilarsiz)
export function PhysiqueArt({ id, className = '' }: { id: string; className?: string }) {
  const b = BUILDS[id] ?? FALLBACK;
  const sh = b.shoulder / 2;
  const wa = b.waist / 2;
  const hh = b.hip / 2;
  const on = (z: Zone) => b.glow.includes(z);
  const GLOW = '#10b981';
  const base = '#475569';

  return (
    <svg viewBox="0 0 120 200" className={className} role="img" aria-label={id}>
      <defs>
        <linearGradient id={`bg-${id}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#0f172a" />
          <stop offset="1" stopColor="#1e293b" />
        </linearGradient>
      </defs>
      <rect width="120" height="200" rx="14" fill={`url(#bg-${id})`} />
      {b.female && <ellipse cx="72" cy="22" rx="7" ry="11" fill="#334155" />}
      <circle cx="60" cy="22" r="11" fill={base} />
      <rect x="55" y="32" width="10" height="10" rx="3" fill={base} />
      <ellipse cx={60 - sh - b.arm / 2 + 1} cy="74" rx={b.arm / 2} ry="27" fill={on('arms') ? GLOW : base} opacity={on('arms') ? 0.9 : 1} />
      <ellipse cx={60 + sh + b.arm / 2 - 1} cy="74" rx={b.arm / 2} ry="27" fill={on('arms') ? GLOW : base} opacity={on('arms') ? 0.9 : 1} />
      <path
        d={`M${60 - sh} 46 Q60 38 ${60 + sh} 46 L${60 + wa} 96 Q${60 + hh} 104 ${60 + hh} 114 L${60 - hh} 114 Q${60 - hh} 104 ${60 - wa} 96 Z`}
        fill={base}
      />
      <ellipse cx={60 - hh / 2} cy="156" rx={b.leg / 2} ry="40" fill={on('legs') ? GLOW : base} opacity={on('legs') ? 0.9 : 1} />
      <ellipse cx={60 + hh / 2} cy="156" rx={b.leg / 2} ry="40" fill={on('legs') ? GLOW : base} opacity={on('legs') ? 0.9 : 1} />
      {on('shoulders') && (
        <>
          <ellipse cx={60 - sh + 4} cy="50" rx="8" ry="6" fill={GLOW} opacity="0.9" />
          <ellipse cx={60 + sh - 4} cy="50" rx="8" ry="6" fill={GLOW} opacity="0.9" />
        </>
      )}
      {on('chest') && <ellipse cx="60" cy="62" rx={sh * 0.6} ry="9" fill={GLOW} opacity="0.85" />}
      {on('abs') && <rect x="52" y="76" width="16" height="26" rx="6" fill={GLOW} opacity="0.85" />}
      {on('back') && (
        <>
          <ellipse cx={60 - wa - 2} cy="70" rx="6" ry="15" fill={GLOW} opacity="0.85" />
          <ellipse cx={60 + wa + 2} cy="70" rx="6" ry="15" fill={GLOW} opacity="0.85" />
        </>
      )}
      {on('waist') && <ellipse cx="60" cy="92" rx={wa + 3} ry="4" fill="none" stroke={GLOW} strokeWidth="2.5" />}
    </svg>
  );
}
