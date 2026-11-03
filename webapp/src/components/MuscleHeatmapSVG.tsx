'use client';

import React, { useMemo, useState } from 'react';
import type { Slug } from 'react-muscle-highlighter';
import { useI18n } from '@/lib/i18n';
import { muscleLabel } from '@/lib/muscles';
import { BodyModel, MUSCLE_TO_SLUG, slugToMuscle } from '@/components/BodyModel';

interface MuscleStatus {
  recovery_pct: number;
  status_color: 'green' | 'yellow' | 'red';
  hours_until_fresh: number;
}

interface Props {
  heatmapData: Record<string, MuscleStatus>;
  onSelectMuscle?: (muscle: string) => void;
}

const COLOR = { green: '#a3e635', yellow: '#eab308', red: '#ef4444' } as const;
const RANK = { green: 0, yellow: 1, red: 2 } as const;

export const MuscleHeatmapCard: React.FC<Props> = ({ heatmapData, onSelectMuscle }) => {
  const { t } = useI18n();
  const [view, setView] = useState<'front' | 'back'>('front');
  const [selected, setSelected] = useState<string | null>(null);

  // Bir nechta mushak bitta model qismiga tushsa (masalan ko'krak + yuqori ko'krak), eng charchaganini ko'rsatamiz
  const colors = useMemo(() => {
    const worst: Partial<Record<Slug, MuscleStatus['status_color']>> = {};
    for (const [key, st] of Object.entries(heatmapData)) {
      const slug = MUSCLE_TO_SLUG[key];
      if (!slug || !st) continue;
      const prev = worst[slug];
      if (!prev || RANK[st.status_color] > RANK[prev]) worst[slug] = st.status_color;
    }
    return Object.fromEntries(Object.entries(worst).map(([s, c]) => [s, COLOR[c!]])) as Partial<Record<Slug, string>>;
  }, [heatmapData]);

  const select = (slug: Slug | undefined) => {
    const key = slugToMuscle(slug, view);
    if (!key || !heatmapData[key]) return;
    setSelected(key);
    onSelectMuscle?.(key);
  };
  const sel = selected ? heatmapData[selected] : null;

  return (
    <div className="bg-white/[0.04] border border-white/5 rounded-3xl p-4 space-y-3">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 className="font-black text-white">{t('Mushaklar holati')}</h3>
          <p className="text-xs text-slate-400">{t("Bugungi mashg'ulotga qaysi mushak tayyor?")}</p>
        </div>
        <div className="flex gap-1 bg-white/[0.06] rounded-xl p-1 text-xs font-bold">
          {(['front', 'back'] as const).map((v) => (
            <button
              key={v}
              onClick={() => setView(v)}
              className={`min-h-[32px] px-3 rounded-lg ${view === v ? 'bg-lime-400 text-slate-950' : 'text-slate-400'}`}
            >
              {v === 'front' ? t('Old') : t('Orqa')}
            </button>
          ))}
        </div>
      </div>

      <BodyModel colors={colors} side={view} onPress={select} className="w-full max-w-[200px] mx-auto aspect-[1/2]" />

      <div className="min-h-[44px] bg-white/[0.04] border border-white/10 rounded-xl p-2.5 text-xs text-center">
        {selected && sel ? (
          <span className="text-slate-200">
            <strong className="text-white">{muscleLabel(selected, t)}</strong>: {sel.recovery_pct}%
            {sel.hours_until_fresh > 0 ? ` • ${Math.ceil(sel.hours_until_fresh)} ${t('soatda tiklanadi')}` : ` • ${t('tayyor')}`}
          </span>
        ) : (
          <span className="text-slate-400">{t('Mushak ustiga bosing')}</span>
        )}
      </div>

      <div className="flex justify-center gap-4 text-[11px] text-slate-400">
        <span className="flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-full bg-lime-400" /> {t('Tayyor')}</span>
        <span className="flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-full bg-yellow-500" /> {t('Tiklanmoqda')}</span>
        <span className="flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-full bg-red-500" /> {t('Charchagan')}</span>
      </div>
    </div>
  );
};
