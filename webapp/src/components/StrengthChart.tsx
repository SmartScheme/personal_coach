'use client';

import React, { useEffect, useState } from 'react';
import { TrendingUp } from 'lucide-react';
import { api } from '@/lib/api';
import { useI18n } from '@/lib/i18n';

interface Point { date: string; weight: number; reps: number; e1rm: number }
interface Series { exercise_id: string; name: string; points: Point[]; change: number }

// Kuch o'sishi: tanlangan mashqdagi eng og'ir set vazni mashg'ulotlar bo'yicha
export function StrengthChart() {
  const { t } = useI18n();
  const [data, setData] = useState<Series[] | null>(null);
  const [sel, setSel] = useState(0);

  useEffect(() => {
    api('/workouts/history').then((d) => setData(d.exercises)).catch(() => setData([]));
  }, []);

  if (!data) return null;
  if (!data.length)
    return (
      <div className="rounded-3xl p-4 bg-white/[0.04] border border-white/5 text-sm text-slate-400">
        <span className="text-xs font-bold text-lime-300 flex items-center gap-1.5 mb-1"><TrendingUp className="w-4 h-4" /> {t('Kuch o‘sishi')}</span>
        {t('Birinchi mashg‘ulotdan keyin bu yerda vazningiz qanday o‘sayotgani grafikda ko‘rinadi.')}
      </div>
    );

  const s = data[Math.min(sel, data.length - 1)];
  const pts = s.points;
  const W = 320, H = 120, P = 14;
  const ws = pts.map((p) => p.weight);
  const min = Math.min(...ws), max = Math.max(...ws);
  const span = Math.max(1, max - min);
  const x = (i: number) => (pts.length === 1 ? W / 2 : P + (i * (W - 2 * P)) / (pts.length - 1));
  const y = (w: number) => H - P - ((w - min) / span) * (H - 2 * P);
  const line = pts.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(p.weight).toFixed(1)}`).join(' ');
  const first = pts[0].weight, last = pts[pts.length - 1].weight;
  const pct = first > 0 ? Math.round(((last - first) / first) * 100) : 0;

  return (
    <div className="rounded-3xl p-4 bg-white/[0.04] border border-white/5 space-y-3">
      <span className="text-xs font-bold text-lime-300 flex items-center gap-1.5"><TrendingUp className="w-4 h-4" /> {t('Kuch o‘sishi')}</span>
      <div className="flex gap-1.5 overflow-x-auto scrollbar-none -mx-1 px-1">
        {data.slice(0, 8).map((e, i) => (
          <button
            key={e.exercise_id}
            onClick={() => setSel(i)}
            className={`shrink-0 max-w-[150px] truncate text-xs px-2.5 py-1.5 rounded-xl border ${i === sel ? 'bg-lime-400 text-slate-950 border-lime-300 font-bold' : 'border-white/10 text-slate-300'}`}
          >
            {e.name}
          </button>
        ))}
      </div>
      <div className="flex items-end justify-between">
        <div>
          <span className="text-2xl font-black text-white">{first} → {last} kg</span>
          <span className={`ml-2 text-sm font-bold ${last >= first ? 'text-lime-300' : 'text-amber-300'}`}>
            {last >= first ? '+' : ''}{Number((last - first).toFixed(1))} kg ({pct >= 0 ? '+' : ''}{pct}%)
          </span>
        </div>
        <span className="text-[11px] text-slate-500">{t('{n} ta mashg‘ulot', { n: pts.length })}</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-28" role="img" aria-label={t('Kuch o‘sishi')}>
        <defs>
          <linearGradient id="sg" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#a3e635" stopOpacity="0.35" />
            <stop offset="1" stopColor="#a3e635" stopOpacity="0" />
          </linearGradient>
        </defs>
        {pts.length > 1 && <path d={`${line} L${x(pts.length - 1)},${H - P} L${x(0)},${H - P} Z`} fill="url(#sg)" />}
        <path d={line} fill="none" stroke="#a3e635" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
        {pts.map((p, i) => <circle key={i} cx={x(i)} cy={y(p.weight)} r="4" fill="#07090f" stroke="#a3e635" strokeWidth="2.5" />)}
      </svg>
      <div className="flex justify-between text-[10px] text-slate-500">
        <span>{pts[0].date}</span>
        <span>{pts[pts.length - 1].date}</span>
      </div>
    </div>
  );
}
