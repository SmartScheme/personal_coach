'use client';

import React from 'react';

export type DifficultyMode = 'easy' | 'middle' | 'hard' | 'survival';

interface Props {
  selectedMode: DifficultyMode;
  onSelect: (mode: DifficultyMode) => void;
}

export const ModeSelector: React.FC<Props> = ({ selectedMode, onSelect }) => {
  const modes: { id: DifficultyMode; label: string; badge: string; desc: string; icon: string }[] = [
    {
      id: 'easy',
      label: 'Easy',
      badge: '6 ta mashq',
      desc: 'Faol Pamp & Bo\'g\'imlar tiklanishi (18 set)',
      icon: '🟢'
    },
    {
      id: 'middle',
      label: 'Middle',
      badge: '7 ta mashq',
      desc: 'Klassik Gipertrofiya va Mushak o\'stirish (28 set)',
      icon: '🟡'
    },
    {
      id: 'hard',
      label: 'Hard',
      badge: '8 ta mashq',
      desc: 'Og\'ir Yuklama + 3s Negativ Faza (34 set)',
      icon: '🔴'
    },
    {
      id: 'survival',
      label: 'Survival',
      badge: '10 ta mashq',
      desc: '💀 Berserk: Drop-set + Superset + Beyond Failure (45+ set)',
      icon: '⚡️'
    }
  ];

  return (
    <div className="flex flex-col gap-2.5 my-3">
      <div className="flex justify-between items-center px-1">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
          Zal Intensivlik Rejimi
        </span>
        <span className="text-[11px] font-bold text-emerald-400">Titan Standarti</span>
      </div>

      <div className="grid grid-cols-2 gap-2">
        {modes.map((m) => {
          const isSelected = selectedMode === m.id;
          return (
            <button
              key={m.id}
              onClick={() => onSelect(m.id)}
              className={`p-3 rounded-xl border text-left transition-all active:scale-95 ${
                isSelected
                  ? 'bg-emerald-950/40 border-emerald-500 shadow-[0_0_15px_rgba(16,185,129,0.25)]'
                  : 'bg-slate-900 border-slate-800 hover:border-slate-700'
              }`}
            >
              <div className="flex items-center justify-between mb-1">
                <span className="text-sm font-bold text-white flex items-center gap-1.5">
                  <span>{m.icon}</span> {m.label}
                </span>
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-emerald-300 font-semibold">
                  {m.badge}
                </span>
              </div>
              <p className="text-[11px] text-slate-400 line-clamp-2 leading-relaxed">
                {m.desc}
              </p>
            </button>
          );
        })}
      </div>
    </div>
  );
};
