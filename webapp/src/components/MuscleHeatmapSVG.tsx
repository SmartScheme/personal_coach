'use client';

import React, { useState } from 'react';
import { useI18n } from '@/lib/i18n';
import { muscleLabel } from '@/lib/muscles';

interface MuscleStatus {
  recovery_pct: number;
  status_color: 'green' | 'yellow' | 'red';
  hours_until_fresh: number;
}

interface Props {
  heatmapData: Record<string, MuscleStatus>;
  onSelectMuscle?: (muscle: string) => void;
}

type Shape =
  | { kind: 'ellipse'; cx: number; cy: number; rx: number; ry: number; rot?: number }
  | { kind: 'rect'; x: number; y: number; w: number; h: number; r: number }
  | { kind: 'path'; d: string };

// Har bir mushak: SVG shakllari (chap/o'ng juftlari bilan). viewBox 0 0 200 400
const mirror = (cx: number, cy: number, rx: number, ry: number, rot = 0): Shape[] => [
  { kind: 'ellipse', cx, cy, rx, ry, rot: -rot },
  { kind: 'ellipse', cx: 200 - cx, cy, rx, ry, rot },
];

const FRONT: Record<string, Shape[]> = {
  side_delts: mirror(44, 92, 8, 14),
  front_delts: mirror(58, 80, 13, 11),
  upper_chest: mirror(83, 84, 19, 8),
  chest: mirror(84, 103, 18, 13),
  biceps: mirror(46, 128, 9, 22),
  forearms: mirror(38, 178, 8, 24),
  abs: [{ kind: 'rect', x: 85, y: 124, w: 30, h: 68, r: 9 }],
  quads: mirror(80, 266, 17, 46),
  calves: mirror(78, 352, 10, 30),
};

const BACK: Record<string, Shape[]> = {
  traps: [{ kind: 'path', d: 'M100 54 L68 80 Q100 96 132 80 Z' }],
  rear_delts: mirror(57, 82, 12, 11),
  lats: mirror(80, 118, 15, 30, 10),
  triceps: mirror(46, 128, 9, 22),
  forearms: mirror(38, 178, 8, 24),
  lower_back: [{ kind: 'rect', x: 87, y: 152, w: 26, h: 40, r: 9 }],
  hamstrings: mirror(80, 268, 17, 44),
  calves: mirror(78, 352, 10, 30),
};

// Qoplanmagan tana konturi: bosh, bo'yin, gavda, qo'l va oyoq
const BodyBase: React.FC = () => (
  <g fill="#1e293b" stroke="#334155" strokeWidth="1">
    <circle cx="100" cy="30" r="17" />
    <rect x="92" y="44" width="16" height="14" rx="4" />
    <path d="M66 68 Q100 56 134 68 L128 206 Q100 214 72 206 Z" />
    <ellipse cx="44" cy="115" rx="12" ry="48" />
    <ellipse cx="156" cy="115" rx="12" ry="48" />
    <ellipse cx="38" cy="178" rx="9" ry="28" />
    <ellipse cx="162" cy="178" rx="9" ry="28" />
    <path d="M72 206 Q100 216 128 206 L132 240 Q100 250 68 240 Z" />
    <ellipse cx="80" cy="268" rx="20" ry="50" />
    <ellipse cx="120" cy="268" rx="20" ry="50" />
    <ellipse cx="78" cy="352" rx="12" ry="36" />
    <ellipse cx="122" cy="352" rx="12" ry="36" />
  </g>
);

export const MuscleHeatmapCard: React.FC<Props> = ({ heatmapData, onSelectMuscle }) => {
  const { t } = useI18n();
  const [view, setView] = useState<'front' | 'back'>('front');
  const [selected, setSelected] = useState<string | null>(null);

  const colorOf = (key: string) => {
    switch (heatmapData[key]?.status_color) {
      case 'red': return '#ef4444';
      case 'yellow': return '#eab308';
      default: return '#10b981';
    }
  };

  const shapes = view === 'front' ? FRONT : BACK;
  const select = (key: string) => {
    setSelected(key);
    onSelectMuscle?.(key);
  };
  const sel = selected ? heatmapData[selected] : null;

  const renderShape = (key: string, s: Shape, i: number) => {
    const common = {
      fill: colorOf(key),
      fillOpacity: selected === key ? 1 : 0.8,
      stroke: selected === key ? '#ffffff' : '#0f172a',
      strokeWidth: selected === key ? 2 : 1,
      style: { cursor: 'pointer' } as React.CSSProperties,
      onClick: () => select(key),
    };
    if (s.kind === 'ellipse')
      return <ellipse key={`${key}${i}`} cx={s.cx} cy={s.cy} rx={s.rx} ry={s.ry} transform={s.rot ? `rotate(${s.rot} ${s.cx} ${s.cy})` : undefined} {...common} />;
    if (s.kind === 'rect') return <rect key={`${key}${i}`} x={s.x} y={s.y} width={s.w} height={s.h} rx={s.r} {...common} />;
    return <path key={`${key}${i}`} d={s.d} {...common} />;
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 space-y-3">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold text-emerald-400 uppercase tracking-wide">{t('Mushaklar Tiklanishi')}</h3>
          <p className="text-[11px] text-slate-400">{t("Bugungi mashg'ulotga qaysi mushak tayyor?")}</p>
        </div>
        <div className="flex gap-1 bg-slate-800 rounded-lg p-0.5 text-[11px] font-bold">
          {(['front', 'back'] as const).map((v) => (
            <button
              key={v}
              onClick={() => setView(v)}
              className={`px-2.5 py-1 rounded-md ${view === v ? 'bg-emerald-500 text-slate-950' : 'text-slate-400'}`}
            >
              {v === 'front' ? t('Old') : t('Orqa')}
            </button>
          ))}
        </div>
      </div>

      <svg viewBox="0 0 200 400" className="w-full max-w-[220px] mx-auto" role="img" aria-label={t('Mushaklar Tiklanishi')}>
        <BodyBase />
        {Object.entries(shapes).flatMap(([key, list]) => list.map((s, i) => renderShape(key, s, i)))}
      </svg>

      <div className="min-h-[44px] bg-slate-800/60 border border-slate-700/50 rounded-xl p-2.5 text-xs text-center">
        {selected && sel ? (
          <span className="text-slate-200">
            <strong className="text-white">{muscleLabel(selected, t)}</strong>: {sel.recovery_pct}%
            {sel.hours_until_fresh > 0 ? ` • ${Math.ceil(sel.hours_until_fresh)} ${t('soatda tiklanadi')}` : ` • ${t('tayyor')}`}
          </span>
        ) : (
          <span className="text-slate-400">{t('Mushak ustiga bosing')}</span>
        )}
      </div>

      <div className="flex justify-center gap-4 text-[10px] text-slate-400">
        <span className="flex items-center gap-1"><i className="w-2 h-2 rounded-full bg-emerald-500" /> 81–100%</span>
        <span className="flex items-center gap-1"><i className="w-2 h-2 rounded-full bg-yellow-500" /> 41–80%</span>
        <span className="flex items-center gap-1"><i className="w-2 h-2 rounded-full bg-red-500" /> 0–40%</span>
      </div>
    </div>
  );
};
