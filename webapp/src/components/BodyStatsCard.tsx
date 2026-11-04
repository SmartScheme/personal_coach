'use client';

import React, { useState } from 'react';
import { Ruler } from 'lucide-react';
import { apiPost } from '@/lib/api';
import { triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

export interface BodyStats {
  height_cm: number | null;
  weight_kg: number | null;
  age: number | null;
  sex: 'male' | 'female';
}

// Bo'y, vazn, yosh: o'zgartirilsa kunlik kaloriya va oqsil darhol qayta hisoblanadi
export function BodyStatsCard({ initial, kcal, onSaved }: { initial: BodyStats; kcal: number | null; onSaved: (kcal: number) => void }) {
  const { t } = useI18n();
  const [edit, setEdit] = useState(false);
  const [form, setForm] = useState({ h: String(initial.height_cm ?? ''), w: String(initial.weight_kg ?? ''), a: String(initial.age ?? ''), sex: initial.sex });
  const [stats, setStats] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');

  const save = async () => {
    const h = parseFloat(form.h.replace(',', '.')), w = parseFloat(form.w.replace(',', '.')), a = parseInt(form.a, 10);
    if (!(h >= 120 && h <= 230 && w >= 30 && w <= 250 && a >= 12 && a <= 80)) {
      setErr(t('Tekshiring: bo‘y 120–230 sm, vazn 30–250 kg, yosh 12–80.'));
      return;
    }
    triggerHaptic('medium');
    setBusy(true);
    setErr('');
    try {
      const r = await apiPost('/users/body', { height_cm: h, weight_kg: w, age: a, sex: form.sex });
      setStats({ height_cm: h, weight_kg: w, age: a, sex: form.sex });
      onSaved(r.targets.kcal);
      setEdit(false);
      triggerNotificationFeedback('success');
    } catch (e: any) {
      setErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
    } finally {
      setBusy(false);
    }
  };

  const field = (key: 'h' | 'w' | 'a', label: string, unit: string) => (
    <label className="flex-1">
      <span className="block text-[11px] text-slate-400 mb-1">{t(label)}</span>
      <div className="flex items-center bg-slate-950 border border-white/10 rounded-xl px-2 focus-within:border-lime-400">
        <input
          inputMode="decimal"
          value={form[key]}
          onChange={(e) => setForm((f) => ({ ...f, [key]: e.target.value.replace(/[^0-9.,]/g, '').slice(0, 5) }))}
          className="w-full min-h-[44px] bg-transparent text-white text-center font-bold outline-none"
        />
        <span className="text-xs text-slate-500">{t(unit)}</span>
      </div>
    </label>
  );

  return (
    <div className="bg-white/[0.04] border border-white/5 rounded-3xl p-4 space-y-3">
      <div className="flex items-center justify-between">
        <span className="text-xs font-bold text-lime-300 flex items-center gap-1.5">
          <Ruler className="w-4 h-4" /> {t('Tana ma’lumotlari')}
        </span>
        <button onClick={() => { setEdit((v) => !v); setErr(''); }} className="text-xs font-bold px-3 py-1.5 rounded-xl bg-white/10 text-slate-200 active:scale-95">
          {edit ? t('Bekor qilish') : t('O‘zgartirish')}
        </button>
      </div>
      {!edit ? (
        <>
          <div className="grid grid-cols-3 gap-2 text-center">
            {[
              [stats.height_cm, 'sm', "Bo'y"],
              [stats.weight_kg, 'kg', 'Vazn'],
              [stats.age, 'yosh', 'Yosh'],
            ].map(([v, unit, label]) => (
              <div key={String(label)} className="rounded-2xl bg-white/[0.04] p-2.5">
                <span className="block text-lg font-black text-white">{v ?? '—'}</span>
                <span className="text-[11px] text-slate-400">{t(String(label))}{unit === 'yosh' ? '' : `, ${t(String(unit))}`}</span>
              </div>
            ))}
          </div>
          {kcal ? <p className="text-xs text-slate-400">{t('Kunlik me’yor shundan hisoblanadi:')} <strong className="text-white">{kcal} {t('kkal')}</strong></p> : null}
        </>
      ) : (
        <div className="space-y-3">
          <div className="flex gap-2">
            {field('h', "Bo'y", 'sm')}
            {field('w', 'Vazn', 'kg')}
            {field('a', 'Yosh', 'yosh')}
          </div>
          <div className="grid grid-cols-2 gap-2">
            {(['male', 'female'] as const).map((s) => (
              <button key={s} onClick={() => setForm((f) => ({ ...f, sex: s }))} className={`min-h-[44px] rounded-xl text-sm font-bold border ${form.sex === s ? 'bg-lime-400 text-slate-950 border-lime-300' : 'border-white/10 text-slate-300'}`}>
                {s === 'male' ? t('Erkak') : t('Ayol')}
              </button>
            ))}
          </div>
          {err && <p className="text-xs text-red-400">{err}</p>}
          <button onClick={save} disabled={busy} className="w-full min-h-[48px] rounded-2xl bg-lime-400 text-slate-950 font-black disabled:opacity-40 active:scale-[0.98]">
            {busy ? t('Saqlanmoqda…') : t('Saqlash va me’yorni qayta hisoblash')}
          </button>
        </div>
      )}
    </div>
  );
}
