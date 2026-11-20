'use client';

import React, { useState } from 'react';
import { AlarmClock, Check } from 'lucide-react';
import { apiPost } from '@/lib/api';
import { triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';
import { SchedulePicker } from '@/components/SchedulePicker';

const PRESETS = ['07:00', '09:00', '12:00', '17:00', '19:00', '21:00'];

// "Soat nechada zalga borasan?" — shu vaqtdan 1 soat oldin bot bugungi rejani yuboradi
export function TrainTimeCard({ days, time, withDays = true, onSaved, onLater }: { days: number[]; time: string | null; withDays?: boolean; onSaved?: (t: string, d: number[]) => void; onLater?: () => void }) {
  const { t } = useI18n();
  const [sel, setSel] = useState<number[]>(days.length ? days : [0, 2, 4]);
  const [tm, setTm] = useState<string>(time ?? '');
  const [saved, setSaved] = useState<string | null>(time);
  const [err, setErr] = useState('');

  // kunlar tanlanmaydigan joyda (profil) mavjud jadval saqlanadi — vaqt o'zgarishi kunlarni buzmasin
  const save = async (nt: string, nd = withDays ? sel : days.length ? days : sel) => {
    if (!nt || !nd.length) return;
    triggerHaptic('light');
    setTm(nt);
    setErr('');
    try {
      await apiPost('/users/schedule', { days: nd, time: nt });
      setSaved(nt);
      triggerNotificationFeedback('success');
      onSaved?.(nt, nd);
    } catch (e: any) {
      setErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
    }
  };

  return (
    <section className="rounded-3xl p-4 space-y-3 bg-white/[0.04] border border-sky-400/30">
      <div className="flex items-start gap-3">
        <span className="w-10 h-10 rounded-2xl bg-sky-500 flex items-center justify-center shrink-0">
          <AlarmClock className="w-5 h-5 text-white" aria-hidden />
        </span>
        <div>
          <h2 className="font-black text-white">{t('Soat nechada zalga borasiz?')}</h2>
          <p className="text-xs text-slate-300 mt-0.5">{t('Mashqdan 1 soat oldin bugungi rejangizni yuboraman — vaznlari bilan.')}</p>
        </div>
      </div>

      {withDays && (
        <SchedulePicker
          value={sel}
          onChange={(d) => {
            setSel(d);
            if (saved && d.length) save(saved, d);
          }}
        />
      )}

      <div className="grid grid-cols-3 gap-1.5">
        {PRESETS.map((p) => (
          <button
            key={p}
            onClick={() => save(p)}
            aria-pressed={tm === p}
            className={`min-h-[44px] rounded-xl text-sm font-bold transition active:scale-95 ${tm === p ? 'bg-sky-500 text-white' : 'bg-white/[0.05] text-slate-300'}`}
          >
            {p}
          </button>
        ))}
      </div>
      <label className="flex items-center justify-between gap-2 text-sm text-slate-300">
        {t('Boshqa vaqt:')}
        <input
          type="time"
          value={tm}
          onChange={(e) => setTm(e.target.value)}
          onBlur={(e) => e.target.value && e.target.value !== saved && save(e.target.value)}
          className="min-h-[44px] bg-slate-950 border border-white/10 rounded-xl px-3 text-white font-bold outline-none focus:border-sky-400"
        />
      </label>
      {saved && (
        <p className="text-xs text-lime-300 flex items-center gap-1.5">
          <Check className="w-4 h-4" aria-hidden /> {t('Har zal kuni soat {t} da mashq — 1 soat oldin eslataman.', { t: saved })}
        </p>
      )}
      {err && <p className="text-xs text-red-400">{err}</p>}
      {onLater && !saved && (
        <button onClick={onLater} className="w-full min-h-[40px] text-xs text-slate-400 underline underline-offset-4">{t('Keyinroq')}</button>
      )}
    </section>
  );
}
