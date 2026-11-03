'use client';

import React, { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { useI18n } from '@/lib/i18n';

export type DifficultyMode = 'easy' | 'middle' | 'hard' | 'survival';

interface Props {
  selectedMode: DifficultyMode;
  onSelect: (mode: DifficultyMode) => void;
}

export const ModeSelector: React.FC<Props> = ({ selectedMode, onSelect }) => {
  const { t } = useI18n();
  // Mashq/set sonlari foydalanuvchi darajasiga qarab backenddan keladi
  const [info, setInfo] = useState<{ tier: string; modes: Record<string, { total: number; sets: number }> } | null>(null);
  useEffect(() => {
    api('/workouts/modes').then(setInfo).catch(() => {});
  }, []);

  const modes: { id: DifficultyMode; label: string; badge: string; desc: string; icon: string }[] = [
    {
      id: 'easy',
      label: 'Easy',
      badge: '',
      desc: 'Faol Pamp & Bo\'g\'imlar tiklanishi',
      icon: '🟢'
    },
    {
      id: 'middle',
      label: 'Middle',
      badge: '',
      desc: 'Klassik Gipertrofiya va Mushak o\'stirish',
      icon: '🟡'
    },
    {
      id: 'hard',
      label: 'Hard',
      badge: '',
      desc: 'Og\'ir Yuklama + 3s Negativ Faza',
      icon: '🔴'
    },
    {
      id: 'survival',
      label: 'Survival',
      badge: '',
      desc: '💀 Survival: Drop-set + Superset + Beyond Failure',
      icon: '⚡️'
    }
  ];

  return (
    <div className="flex flex-col gap-2.5 my-3">
      <div className="flex justify-between items-center px-1">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
          {t("Zal Intensivlik Rejimi")}
        </span>
        <span className="text-[11px] font-bold text-emerald-400 capitalize">{info ? `${info.tier} ${t("darajasi")}` : ""}</span>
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
                  {info ? t('{n} ta mashq', { n: info.modes[m.id].total }) : '…'}
                </span>
              </div>
              <p className="text-[11px] text-slate-400 line-clamp-2 leading-relaxed">
                {t(m.desc)}{info ? ` ${t('(~{n} set)', { n: info.modes[m.id].sets })}` : ''}
              </p>
            </button>
          );
        })}
      </div>
    </div>
  );
};
