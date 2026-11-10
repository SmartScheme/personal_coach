'use client';

import React, { useState } from 'react';
import { Dumbbell } from 'lucide-react';
import { apiPost } from '@/lib/api';
import { triggerHaptic } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';
import { SchedulePicker, suggestedDays } from '@/components/SchedulePicker';

const LEVELS = [
  { id: 'new', label: 'Yangi boshlayapman', hint: 'Zalga endi kelyapman yoki 6 oydan kam' },
  { id: 'some', label: '6 oy – 2 yil', hint: 'Asosiy mashqlarni bilaman' },
  { id: 'experienced', label: '2 yildan ko‘p', hint: 'Muntazam og‘ir mashq qilaman' },
] as const;

const LIFTS = [
  { id: 'flat_barbell_bench', label: 'Shtanga bilan jim (yotib)' },
  { id: 'barbell_squat', label: 'Shtanga bilan o‘tirib-turish' },
  { id: 'barbell_deadlift', label: 'Stanoviya (yerdan ko‘tarish)' },
  { id: 'overhead_press_barbell', label: 'Turib boshdan yuqoriga jim' },
  { id: 'barbell_row', label: 'Shtangani qoringa tortish' },
];

// Boshlang'ich vaznlar shunga qarab hisoblanadi; keyin har mashg'ulotda avtomatik oshib boradi
export function StrengthSetup({ initial, initialDays, tier, onSaved }: { initial?: { experience: string; records: Record<string, number> } | null; initialDays?: number[] | null; tier?: string | null; onSaved: () => void }) {
  const { t } = useI18n();
  // sozlash formasida "Zaldagi tajribangiz" allaqachon so'ralgan — qayta so'ramaslik uchun shundan oldindan tanlanadi
  const [level, setLevel] = useState<string>(initial?.experience ?? ({ rookie: 'new', warrior: 'some', titan: 'experienced' } as Record<string, string>)[tier ?? ''] ?? '');
  const [records, setRecords] = useState<Record<string, string>>(
    Object.fromEntries(Object.entries(initial?.records ?? {}).map(([k, v]) => [k, String(v)])),
  );
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [days, setDays] = useState<number[]>(initialDays ?? []);
  const [daysTouched, setDaysTouched] = useState(!!initialDays?.length);

  const save = async () => {
    if (!level || busy) return;
    triggerHaptic('medium');
    setBusy(true);
    setErr('');
    try {
      const clean = Object.fromEntries(
        Object.entries(records)
          .map(([k, v]) => [k, parseFloat(v.replace(',', '.'))])
          .filter(([, v]) => Number.isFinite(v as number) && (v as number) > 0),
      );
      await apiPost('/users/strength', { experience: level, records: clean });
      if (days.length) await apiPost('/users/schedule', { days });
      onSaved();
    } catch (e: any) {
      setErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="rounded-3xl p-4 bg-white/[0.04] border border-lime-400/30 space-y-4">
      <div className="flex items-start gap-3">
        <span className="w-10 h-10 shrink-0 rounded-xl bg-lime-400 text-slate-950 flex items-center justify-center">
          <Dumbbell className="w-5 h-5" strokeWidth={2.5} />
        </span>
        <div>
          <h2 className="font-black text-white">{t('Vazningizni to‘g‘ri tanlaymiz')}</h2>
          <p className="text-xs text-slate-400 mt-0.5">{t('Har kim har xil vaznda ishlaydi. 2 ta savolga javob bering — boshlang‘ich vaznlar shunga moslanadi va har safar asta-sekin oshib boradi.')}</p>
        </div>
      </div>

      <div className="space-y-2">
        <p className="text-sm font-bold text-white">{t('1. Tajribangiz qancha?')}</p>
        {LEVELS.map((l) => (
          <button
            key={l.id}
            onClick={() => { setLevel(l.id); if (!daysTouched) setDays(suggestedDays(l.id)); }}
            className={`w-full text-left p-3 rounded-2xl border transition active:scale-[0.99] ${level === l.id ? 'border-lime-400 bg-lime-400/10' : 'border-white/10 bg-white/[0.03]'}`}
          >
            <span className="block text-sm font-bold text-white">{t(l.label)}</span>
            <span className="block text-xs text-slate-400">{t(l.hint)}</span>
          </button>
        ))}
      </div>

      <div className="space-y-2">
        <p className="text-sm font-bold text-white">{t('2. Rekordlaringiz (ixtiyoriy)')}</p>
        <p className="text-xs text-slate-400">{t('8 marta ko‘tara oladigan vazningizni yozing. Bilmasangiz — bo‘sh qoldiring, o‘zimiz hisoblaymiz.')}</p>
        {LIFTS.map((l) => (
          <label key={l.id} className="flex items-center gap-3">
            <span className="flex-1 text-sm text-slate-200">{t(l.label)}</span>
            <input
              inputMode="decimal"
              value={records[l.id] ?? ''}
              onChange={(e) => setRecords((r) => ({ ...r, [l.id]: e.target.value.replace(/[^0-9.,]/g, '').slice(0, 5) }))}
              placeholder="—"
              className="w-20 min-h-[44px] text-center bg-slate-950 border border-white/10 rounded-xl text-white outline-none focus:border-lime-400"
            />
            <span className="text-xs text-slate-500 w-6">{t('kg')}</span>
          </label>
        ))}
      </div>

      <div className="space-y-2">
        <p className="text-sm font-bold text-white">{t('3. Haftaning qaysi kunlari mashq qilasiz?')}</p>
        <SchedulePicker value={days} onChange={(d) => { setDays(d); setDaysTouched(true); }} />
      </div>

      {err && <p className="text-xs text-red-400">{err}</p>}
      <button
        onClick={save}
        disabled={!level || busy}
        className="w-full min-h-[52px] rounded-2xl bg-lime-400 text-slate-950 font-black disabled:opacity-40 active:scale-[0.98] transition"
      >
        {busy ? t('Saqlanmoqda…') : level ? t('Saqlash va rejani ko‘rish') : t('Avval tajribani tanlang')}
      </button>
    </div>
  );
}
