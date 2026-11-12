'use client';

import React, { useEffect, useState } from 'react';
import { CheckCircle2, Flame, Timer } from 'lucide-react';
import { triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

const STEPS = [
  { title: '3–5 daqiqa yengil kardio', hint: 'Yugurish yo‘lakchasi, velotrenajor yoki joyida yurish — tana qizisin', timer: 300 },
  { title: 'Bo‘g‘imlarni aylantirish', hint: 'Bo‘yin, yelka, tirsak, bel, tizza — har biri 10 martadan' },
  { title: '10 ta o‘tirib-turish + 10 ta qo‘l silkitish', hint: 'O‘z vazningiz bilan, sekin va to‘liq amplituda' },
  { title: 'Birinchi mashq: bo‘sh grif / yengil vazn', hint: '1 set × 12–15 marta — harakatni “eslatib” oling' },
];

const todayKey = () => `peak_warmup_${new Date().toISOString().slice(0, 10)}`;

// Mashqdan oldin umumiy razminka: jarohatdan saqlaydi; kuniga bir marta, bajarilgach yig'ilib qoladi
export function WarmupCard() {
  const { t } = useI18n();
  const [done, setDone] = useState<boolean[]>(STEPS.map(() => false));
  const [closed, setClosed] = useState(false);
  const [left, setLeft] = useState<number | null>(null);

  useEffect(() => {
    try {
      if (localStorage.getItem(todayKey()) === '1') setClosed(true);
    } catch {}
  }, []);

  useEffect(() => {
    if (left === null || left <= 0) {
      if (left === 0) {
        triggerNotificationFeedback('success');
        setDone((d) => d.map((v, i) => (i === 0 ? true : v)));
        setLeft(null);
      }
      return;
    }
    const id = setTimeout(() => setLeft((s) => (s === null ? null : s - 1)), 1000);
    return () => clearTimeout(id);
  }, [left]);

  const close = () => {
    try {
      localStorage.setItem(todayKey(), '1');
    } catch {}
    setLeft(null);
    setClosed(true);
  };

  const toggle = (i: number) => {
    triggerHaptic('light');
    setDone((d) => d.map((v, j) => (j === i ? !v : v)));
  };

  if (closed)
    return (
      <p className="text-xs text-lime-300 flex items-center gap-1.5 px-1">
        <CheckCircle2 className="w-4 h-4" aria-hidden /> {t('Razminka bajarildi')}
      </p>
    );

  const all = done.every(Boolean);
  return (
    <section className="rounded-3xl p-4 space-y-3 bg-gradient-to-br from-orange-500/15 to-amber-400/10 border border-orange-400/30">
      <div className="flex items-start gap-3">
        <span className="w-10 h-10 rounded-2xl bg-orange-500 flex items-center justify-center shrink-0">
          <Flame className="w-5 h-5 text-white" aria-hidden />
        </span>
        <div>
          <h2 className="font-black text-white">{t('Avval razminka (5–7 daqiqa)')}</h2>
          <p className="text-xs text-slate-300 mt-0.5">{t('Mushak va bo‘g‘imlar qizisa — og‘irroq ko‘tarasiz va jarohat olmaysiz.')}</p>
        </div>
      </div>

      <ol className="space-y-2">
        {STEPS.map((s, i) => (
          <li key={s.title}>
            <div className={`flex items-center gap-3 p-3 rounded-2xl border transition ${done[i] ? 'bg-orange-400/10 border-orange-400/40' : 'bg-white/[0.03] border-white/10'}`}>
              <button onClick={() => toggle(i)} className="flex-1 flex items-center gap-3 text-left min-h-[44px]" aria-pressed={done[i]}>
                <CheckCircle2 className={`w-6 h-6 shrink-0 ${done[i] ? 'text-orange-300' : 'text-slate-600'}`} aria-hidden />
                <span>
                  <span className="block text-sm font-bold text-white">{t(s.title)}</span>
                  <span className="block text-xs text-slate-400">{t(s.hint)}</span>
                </span>
              </button>
              {s.timer && !done[i] && (
                <button
                  onClick={() => { triggerHaptic('medium'); setLeft(left === null ? s.timer! : null); }}
                  className="shrink-0 min-h-[40px] px-3 rounded-xl bg-orange-500 text-white text-xs font-black flex items-center gap-1"
                >
                  <Timer className="w-4 h-4" aria-hidden />
                  {left !== null ? `${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}` : '5:00'}
                </button>
              )}
            </div>
          </li>
        ))}
      </ol>

      <button
        onClick={() => { triggerNotificationFeedback('success'); close(); }}
        className={`w-full min-h-[48px] rounded-xl font-black text-sm transition ${all ? 'bg-orange-500 text-white' : 'bg-white/[0.06] text-slate-300'}`}
      >
        {all ? t('Razminka tugadi — mashqni boshlash') : t('Razminkani o‘tkazib yuborish')}
      </button>
    </section>
  );
}
