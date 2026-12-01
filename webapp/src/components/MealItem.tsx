'use client';

import React, { useState } from 'react';
import { Pencil, Share2, Trash2 } from 'lucide-react';
import { api } from '@/lib/api';
import { triggerHaptic, triggerNotificationFeedback, askConfirm, shareInline } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

export interface Meal {
  id: number;
  name: string;
  kcal: number;
  p: number;
  c: number;
  f: number;
  time: string;
}

const SCALES = [0.5, 0.75, 1.5, 2];

// Ovqat yozuvi: bosilsa porsiyani o'zgartirish, raqamlarni tuzatish yoki o'chirish (AI xato hisoblasa)
export function MealItem({ meal, onChange }: { meal: Meal; onChange: (m: Meal | null) => void }) {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const [kcal, setKcal] = useState(String(meal.kcal));
  const [prot, setProt] = useState(String(meal.p));
  const [busy, setBusy] = useState(false);

  const patch = async (body: Record<string, number>) => {
    setBusy(true);
    try {
      const r = await api(`/nutrition/meals/${meal.id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const m = r.meal;
      const next = { ...meal, name: m.dish_name, kcal: m.kcal, p: m.protein_g, c: m.carbs_g, f: m.fats_g };
      setKcal(String(next.kcal));
      setProt(String(next.p));
      onChange(next);
      triggerNotificationFeedback('success');
    } catch {
      triggerNotificationFeedback('error');
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    if (!(await askConfirm(t('Bu ovqatni o‘chiraymi?')))) return;
    setBusy(true);
    try {
      await api(`/nutrition/meals/${meal.id}`, { method: 'DELETE' });
      triggerHaptic('medium');
      onChange(null);
    } catch {
      triggerNotificationFeedback('error');
      setBusy(false);
    }
  };

  return (
    <div className="bg-white/[0.04] border border-white/5 rounded-2xl">
      <button onClick={() => setOpen((v) => !v)} className="w-full p-3 flex justify-between items-center gap-2 text-left">
        <div className="min-w-0">
          <h4 className="font-bold text-sm text-white truncate">{meal.name}</h4>
          <div className="flex gap-2 text-[11px] text-slate-400 mt-1">
            <span>🥩 {meal.p}{t('g Oqsil')}</span>
            <span>🍞 {meal.c}{t('g Uglevod')}</span>
            <span>🥑 {meal.f}{t("g Yog'")}</span>
          </div>
        </div>
        <div className="text-right shrink-0">
          <span className="font-extrabold text-sm text-lime-400">{meal.kcal} {t('kkal')}</span>
          <span className="text-[11px] text-slate-500 flex items-center justify-end gap-1">
            {meal.time} <Pencil className="w-3 h-3" />
          </span>
        </div>
      </button>
      {open && (
        <div className="px-3 pb-3 space-y-2.5 border-t border-white/5 pt-2.5">
          <span className="text-xs text-slate-400">{t('Porsiya noto‘g‘ri bo‘lsa:')}</span>
          <div className="grid grid-cols-4 gap-1.5">
            {SCALES.map((s) => (
              <button key={s} disabled={busy} onClick={() => patch({ scale: s })} className="min-h-[40px] rounded-xl bg-white/[0.06] text-sm font-bold text-white disabled:opacity-40">
                {s === 0.5 ? '½' : s === 0.75 ? '¾' : `${s}×`}
              </button>
            ))}
          </div>
          <div className="flex gap-2 items-end">
            <label className="flex-1">
              <span className="text-[11px] text-slate-400">{t('kkal')}</span>
              <input inputMode="numeric" value={kcal} onChange={(e) => setKcal(e.target.value.replace(/\D/g, '').slice(0, 4))} className="w-full min-h-[40px] bg-slate-950 border border-white/10 rounded-xl px-2 text-white text-center font-bold outline-none" />
            </label>
            <label className="flex-1">
              <span className="text-[11px] text-slate-400">{t('Oqsil')}, g</span>
              <input inputMode="decimal" value={prot} onChange={(e) => setProt(e.target.value.replace(/[^0-9.]/g, '').slice(0, 5))} className="w-full min-h-[40px] bg-slate-950 border border-white/10 rounded-xl px-2 text-white text-center font-bold outline-none" />
            </label>
            <button
              disabled={busy}
              onClick={() => patch({ kcal: parseInt(kcal || '0', 10), protein_g: parseFloat(prot || '0') })}
              className="min-h-[40px] px-3 rounded-xl bg-lime-400 text-slate-950 text-sm font-black disabled:opacity-40"
            >
              {t('Saqlash')}
            </button>
          </div>
          <button
            onClick={() => shareInline(`#${meal.id}`, `🍽 ${meal.name} — ${meal.kcal} ${t('kkal')} (Iron Form AI)`)}
            className="w-full min-h-[44px] rounded-xl bg-lime-400/10 border border-lime-400/30 text-lime-300 text-sm font-bold flex items-center justify-center gap-1.5"
          >
            <Share2 className="w-4 h-4" aria-hidden /> {t('Do‘stga ko‘rsatish')}
          </button>
          <button disabled={busy} onClick={remove} className="w-full min-h-[40px] rounded-xl text-sm font-bold text-red-300 flex items-center justify-center gap-1.5">
            <Trash2 className="w-4 h-4" /> {t('O‘chirish')}
          </button>
        </div>
      )}
    </div>
  );
}
