'use client';

import React from 'react';
import { useI18n } from '@/lib/i18n';

interface MuscleStatus {
  recovery_pct: number;
  status_color: 'green' | 'yellow' | 'red';
  hours_until_fresh: number;
}

interface Props {
  heatmapData: Record<string, MuscleStatus>;
  onSelectMuscle?: (muscle: string) => void;
}

export const MuscleHeatmapCard: React.FC<Props> = ({ heatmapData, onSelectMuscle }) => {
  const { t } = useI18n();
  const getColorHex = (status?: string) => {
    switch (status) {
      case 'red': return '#ef4444'; // Charchagan
      case 'yellow': return '#eab308'; // Qisman tiklangan
      case 'green': default: return '#10b981'; // 100% tayyor
    }
  };

  const keyMuscles = [
    { key: 'upper_chest', label: 'Yuqori Ko\'krak' },
    { key: 'chest', label: 'Ko\'krak' },
    { key: 'lats', label: 'Orqa qanotlar (lats)' },
    { key: 'side_delts', label: "O'rta yelka" },
    { key: 'biceps', label: 'Biseps' },
    { key: 'triceps', label: 'Triseps' },
    { key: 'abs', label: 'Press' },
    { key: 'quads', label: 'Son (quads)' },
    { key: 'lower_back', label: 'Bel' }
  ];

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 text-white shadow-xl">
      <div className="flex justify-between items-center mb-4">
        <div>
          <h3 className="text-sm font-semibold tracking-wide uppercase text-emerald-400">
            {t("Mushaklar Tiklanishi")}
          </h3>
          <p className="text-xs text-slate-400">{t("Bugungi mashg'ulotga qaysi mushak tayyor?")}</p>
        </div>
        <div className="flex gap-2 text-[10px]">
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-emerald-500"></span> 100%</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-yellow-500"></span> ~60%</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-red-500"></span> &lt;40%</span>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-2">
        {keyMuscles.map((m) => {
          const status = heatmapData[m.key] || { recovery_pct: 100, status_color: 'green', hours_until_fresh: 0 };
          const bg = getColorHex(status.status_color);

          return (
            <button
              key={m.key}
              onClick={() => onSelectMuscle?.(m.key)}
              className="bg-slate-800/80 hover:bg-slate-800 border border-slate-700/60 rounded-xl p-2.5 flex flex-col justify-between text-left transition active:scale-95"
            >
              <div className="flex justify-between items-center w-full mb-1">
                <span className="text-[11px] font-medium text-slate-300 truncate">{t(m.label)}</span>
                <span
                  className="w-2 h-2 rounded-full"
                  style={{ backgroundColor: bg, boxShadow: `0 0 8px ${bg}` }}
                />
              </div>
              <div className="text-sm font-bold text-white">
                {status.recovery_pct}%
              </div>
              <div className="text-[10px] text-slate-400">
                {status.hours_until_fresh > 0 ? `${status.hours_until_fresh}s qoldi` : 'Tayyor ⚡️'}
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
};
