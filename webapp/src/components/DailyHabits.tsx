'use client';

import React, { useEffect, useState } from 'react';
import { Droplets, Footprints } from 'lucide-react';
import { api, apiPost } from '@/lib/api';
import { triggerHaptic } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

interface Daily {
  today: { water_ml: number; steps: number };
  targets: { water_ml: number; steps: number };
}

// Kunlik suv (stakan bilan) va qadam (qo'lda — Telegram ichida qadam sensori yo'q)
export function DailyHabits() {
  const { t } = useI18n();
  const [d, setD] = useState<Daily | null>(null);
  const [steps, setSteps] = useState('');

  useEffect(() => {
    api('/nutrition/daily').then((r) => { setD(r); setSteps(r.today.steps ? String(r.today.steps) : ''); }).catch(() => {});
  }, []);

  if (!d) return null;
  const water = (ml: number) => {
    triggerHaptic('light');
    setD((x) => (x ? { ...x, today: { ...x.today, water_ml: Math.max(0, x.today.water_ml + ml) } } : x));
    apiPost('/nutrition/water', { add_ml: ml }).then(setD).catch(() => {});
  };
  const saveSteps = () => {
    const n = parseInt(steps || '0', 10);
    if (Number.isNaN(n)) return;
    triggerHaptic('light');
    apiPost('/nutrition/steps', { steps: Math.min(100000, n) }).then(setD).catch(() => {});
  };
  const wPct = Math.min(100, (d.today.water_ml / d.targets.water_ml) * 100);
  const sPct = Math.min(100, (d.today.steps / d.targets.steps) * 100);

  return (
    <section className="rounded-3xl p-4 bg-white/[0.04] border border-white/5 space-y-4">
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-sm font-bold text-white flex items-center gap-1.5"><Droplets className="w-4 h-4 text-sky-400" /> {t('Suv')}</span>
          <span className="text-xs text-slate-400"><strong className="text-white">{Number((d.today.water_ml / 1000).toFixed(2))}</strong> / {d.targets.water_ml / 1000} {t('litr')}</span>
        </div>
        <div className="h-2 rounded-full bg-white/[0.08] overflow-hidden"><div className="h-full bg-sky-400 rounded-full transition-all" style={{ width: `${wPct}%` }} /></div>
        <div className="grid grid-cols-[1fr_auto] gap-2">
          <button onClick={() => water(250)} className="min-h-[44px] rounded-xl bg-sky-400/15 border border-sky-400/30 text-sky-200 text-sm font-bold active:scale-95">+ 1 {t('stakan')} (250 ml)</button>
          <button onClick={() => water(-250)} disabled={!d.today.water_ml} aria-label={t('Kamaytirish')} className="min-h-[44px] w-12 rounded-xl bg-white/[0.06] text-white font-bold disabled:opacity-30">−</button>
        </div>
      </div>
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-sm font-bold text-white flex items-center gap-1.5"><Footprints className="w-4 h-4 text-amber-300" /> {t('Qadamlar')}</span>
          <span className="text-xs text-slate-400"><strong className="text-white">{d.today.steps.toLocaleString()}</strong> / {d.targets.steps.toLocaleString()}</span>
        </div>
        <div className="h-2 rounded-full bg-white/[0.08] overflow-hidden"><div className="h-full bg-amber-300 rounded-full transition-all" style={{ width: `${sPct}%` }} /></div>
        <div className="flex gap-2">
          <input
            inputMode="numeric"
            value={steps}
            onChange={(e) => setSteps(e.target.value.replace(/\D/g, '').slice(0, 6))}
            placeholder={t('Telefoningizdagi qadamlar soni')}
            className="flex-1 min-h-[44px] bg-slate-950 border border-white/10 rounded-xl px-3 text-white text-sm outline-none focus:border-amber-300"
          />
          <button onClick={saveSteps} className="min-h-[44px] px-4 rounded-xl bg-amber-300 text-slate-950 text-sm font-black active:scale-95">{t('Saqlash')}</button>
        </div>
      </div>
    </section>
  );
}
