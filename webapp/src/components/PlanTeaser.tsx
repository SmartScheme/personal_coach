'use client';

import React, { useEffect, useState } from 'react';
import { Lock } from 'lucide-react';
import { api } from '@/lib/api';
import { useI18n } from '@/lib/i18n';

interface Preview { style: string; day: string; total: number; exercises: { name: string; sets: number; reps: string }[] }

// Yopiq reja oldida: foydalanuvchining haqiqiy keyingi mashqi (vaznlar faqat PRO'da) — "tayyor narsani yo'qotmaslik" hissi
export function PlanTeaser({ dark = false }: { dark?: boolean }) {
  const { t } = useI18n();
  const [p, setP] = useState<Preview | null>(null);

  useEffect(() => {
    api('/workouts/preview').then(setP).catch(() => {});
  }, []);

  if (!p || !p.exercises.length) return null;
  const box = dark ? 'bg-slate-950/10 border-slate-950/20 text-slate-950' : 'bg-white/[0.04] border-white/10 text-white';
  const sub = dark ? 'text-slate-900/70' : 'text-slate-400';
  return (
    <div className={`rounded-2xl border p-3 space-y-1.5 text-left ${box}`}>
      <p className="text-xs font-black">
        {t('Keyingi mashqingiz tayyor:')} {t(p.day)}
      </p>
      {p.exercises.map((e) => (
        <div key={e.name} className="flex items-center justify-between gap-2 text-xs">
          <span className="truncate">• {e.name}</span>
          <span className={`shrink-0 font-bold flex items-center gap-1 ${sub}`}>
            {e.sets}×{e.reps} · <Lock className="w-3 h-3" aria-hidden /> {t('kg')}
          </span>
        </div>
      ))}
      {p.total > p.exercises.length && <p className={`text-[11px] ${sub}`}>+ {p.total - p.exercises.length} {t('ta mashq yana')}</p>}
      <p className={`text-[11px] ${sub}`}>{t('Ishchi vaznlar oxirgi natijangizdan hisoblangan — PRO bilan ochiladi.')}</p>
    </div>
  );
}
