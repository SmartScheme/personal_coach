'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Camera, CalendarClock, TrendingUp, Trash2, Lock } from 'lucide-react';
import { api, apiBlobUrl } from '@/lib/api';
import { shrinkImage } from '@/lib/image';
import { muscleLabel } from '@/lib/muscles';
import { triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

interface Photo {
  id: number;
  date: string;
  weight_kg: number | null;
  bf: number | null;
  match_pct: number | null;
  comparison: null | { summary: string; improved: string[]; still_lagging: string[]; plan_advice: string; days: number };
}
interface State {
  checkin_days: number;
  has_baseline: boolean;
  due: boolean;
  next_date: string | null;
  days_left: number;
  photos: Photo[];
  focus: string[];
}

function Thumb({ id, label, sub }: { id: number; label: string; sub: string }) {
  const [src, setSrc] = useState<string | null>(null);
  useEffect(() => {
    let url: string | null = null;
    apiBlobUrl(`/users/progress-photo/${id}`).then((u) => { url = u; setSrc(u); });
    return () => { if (url) URL.revokeObjectURL(url); };
  }, [id]);
  return (
    <figure className="flex-1 min-w-0">
      <div className="aspect-[3/4] rounded-2xl overflow-hidden bg-slate-900 border border-white/10">
        {src && <img src={src} alt={label} className="w-full h-full object-cover" />}
      </div>
      <figcaption className="text-center mt-1">
        <span className="block text-xs font-black text-white">{label}</span>
        <span className="block text-[11px] text-slate-400">{sub}</span>
      </figcaption>
    </figure>
  );
}

// Oldin / keyin: 1-rasm saqlanadi, har {checkin_days} kunda yangi rasm so'raladi, taqqoslanadi va reja kuchaytiriladi
export function ProgressPhotos({ weightKg, onTargets }: { weightKg: number | null; onTargets?: (kcal: number) => void }) {
  const { t } = useI18n();
  const [state, setState] = useState<State | null>(null);
  const [consent, setConsent] = useState(false);
  const [weight, setWeight] = useState(weightKg ? String(weightKg) : '');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [last, setLast] = useState<any>(null);
  const ref = useRef<HTMLInputElement>(null);

  const load = useCallback(() => api('/users/progress').then(setState).catch(() => {}), []);
  useEffect(() => { load(); }, [load]);

  const upload = async (file?: File) => {
    if (!file) return;
    triggerHaptic('medium');
    setBusy(true);
    setErr('');
    try {
      const fd = new FormData();
      fd.append('file', await shrinkImage(file, 1280), 'progress.jpg');
      fd.append('consent', 'true');
      const w = parseFloat(weight.replace(',', '.'));
      if (w >= 30 && w <= 250) fd.append('weight_kg', String(w));
      const r = await api('/users/progress-photo', { method: 'POST', body: fd });
      setLast(r);
      if (r.targets && onTargets) onTargets(r.targets.kcal);
      await load();
      triggerNotificationFeedback('success');
    } catch (e: any) {
      setErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
    } finally {
      setBusy(false);
      if (ref.current) ref.current.value = '';
    }
  };

  const remove = async (id: number) => {
    if (!window.confirm(t('Bu rasmni butunlay o‘chiraymi?'))) return;
    await api(`/users/progress-photo/${id}`, { method: 'DELETE' }).catch(() => {});
    setLast(null);
    load();
  };

  if (!state) return null;
  const photos = state.photos;
  const first = photos[0];
  const latest = photos[photos.length - 1];
  const cmp = latest?.comparison;
  const canUpload = !state.has_baseline || state.due;

  return (
    <div id="progress" className="bg-white/[0.04] border border-white/5 rounded-3xl p-4 space-y-3">
      <div>
        <span className="text-xs font-bold text-lime-300 flex items-center gap-1.5">
          <TrendingUp className="w-4 h-4" /> {t('Oldin / keyin natija')}
        </span>
        <p className="text-xs text-slate-400 mt-1">
          {t('Boshlang‘ich rasm saqlanadi. Har {d} kunda yangi rasm so‘raymiz, taqqoslaymiz va rejani kuchaytiramiz.', { d: state.checkin_days })}
        </p>
      </div>

      {photos.length >= 2 ? (
        <div className="flex gap-2">
          <Thumb id={first.id} label={t('Oldin')} sub={`${first.date}${first.weight_kg ? ` · ${first.weight_kg} kg` : ''}`} />
          <Thumb id={latest.id} label={t('Hozir')} sub={`${latest.date}${latest.weight_kg ? ` · ${latest.weight_kg} kg` : ''}`} />
        </div>
      ) : first ? (
        <div className="flex gap-2">
          <Thumb id={first.id} label={t('Oldin')} sub={`${first.date}${first.weight_kg ? ` · ${first.weight_kg} kg` : ''}`} />
          <div className="flex-1 aspect-[3/4] rounded-2xl border-2 border-dashed border-white/15 flex flex-col items-center justify-center text-center p-2">
            <CalendarClock className="w-6 h-6 text-slate-500" />
            <span className="text-xs text-slate-400 mt-1">{t('Keyin')}</span>
            <span className="text-[11px] text-slate-500">{state.next_date}</span>
          </div>
        </div>
      ) : null}

      {cmp && (
        <div className="rounded-2xl bg-lime-400/10 border border-lime-400/25 p-3 space-y-2 text-sm">
          <p className="text-slate-200">{cmp.summary}</p>
          {first?.bf != null && latest?.bf != null && (
            <p className="text-xs text-slate-300">
              {t("Yog' (BF%):")} <strong className="text-white">{first.bf}% → {latest.bf}%</strong>
              {first.weight_kg && latest.weight_kg ? <> · {t('Vazn')}: <strong className="text-white">{first.weight_kg} → {latest.weight_kg} kg</strong></> : null}
            </p>
          )}
          {cmp.improved.length > 0 && <p className="text-xs text-lime-300">✓ {t('Yaxshilandi:')} {cmp.improved.map((m) => muscleLabel(m, t)).join(', ')}</p>}
          {cmp.still_lagging.length > 0 && (
            <p className="text-xs text-amber-300">→ {t('Reja kuchaytirildi, urg‘u:')} {cmp.still_lagging.map((m) => muscleLabel(m, t)).join(', ')}</p>
          )}
          <p className="text-xs text-slate-400">{cmp.plan_advice}</p>
        </div>
      )}

      {last?.is_baseline && last.scan && (
        <p className="text-xs text-slate-300 bg-white/[0.04] rounded-xl p-3">
          ✓ {t('Boshlang‘ich rasm saqlandi.')} {t("Yog' (BF%):")} {last.scan.bf_min}–{last.scan.bf_max}%. {last.focus?.length ? `${t('Urg‘u:')} ${last.focus.map((m: string) => muscleLabel(m, t)).join(', ')}` : ''}
        </p>
      )}

      {canUpload ? (
        <div className="space-y-2">
          {state.has_baseline && <p className="text-sm font-bold text-amber-300">⏰ {t('{d} kun o‘tdi — progress rasm vaqti!', { d: state.checkin_days })}</p>}
          <label className="flex items-center gap-2">
            <span className="text-sm text-slate-300 flex-1">{t('Bugungi vazningiz')}</span>
            <input
              inputMode="decimal"
              value={weight}
              onChange={(e) => setWeight(e.target.value.replace(/[^0-9.,]/g, '').slice(0, 5))}
              className="w-20 min-h-[44px] text-center bg-slate-950 border border-white/10 rounded-xl text-white font-bold outline-none focus:border-lime-400"
            />
            <span className="text-xs text-slate-500">{t('kg')}</span>
          </label>
          <label className="flex items-start gap-2 text-xs text-slate-300">
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5 w-5 h-5 accent-lime-400" />
            <span>
              <Lock className="w-3 h-3 inline mr-1" />
              {t('Rasmim taqqoslash uchun saqlanishiga roziman. Uni faqat men ko‘raman va istalgan payt o‘chira olaman.')}{' '}
              <a href="/legal" className="underline">{t('Batafsil')}</a>
            </span>
          </label>
          <input ref={ref} type="file" accept="image/*" hidden onChange={(e) => upload(e.target.files?.[0])} />
          <button
            onClick={() => ref.current?.click()}
            disabled={!consent || busy}
            className="w-full min-h-[52px] rounded-2xl bg-lime-400 text-slate-950 font-black flex items-center justify-center gap-2 disabled:opacity-40 active:scale-[0.98]"
          >
            <Camera className="w-5 h-5" /> {busy ? t('Tahlil qilinmoqda…') : state.has_baseline ? t('Yangi rasmni yuklash') : t('Boshlang‘ich (oldin) rasmni yuklash')}
          </button>
          <p className="text-[11px] text-slate-500">{t('Maslahat: har safar bir xil joyda, bir xil yorug‘likda, old tomondan to‘liq bo‘yingiz bilan tushing.')}</p>
        </div>
      ) : (
        <p className="text-xs text-slate-400 flex items-center gap-1.5">
          <CalendarClock className="w-4 h-4" /> {t('Keyingi rasm: {date} ({n} kun qoldi)', { date: state.next_date ?? '', n: state.days_left })}
        </p>
      )}

      {err && <p className="text-xs text-red-400">{err}</p>}
      {photos.length > 0 && (
        <div className="flex flex-wrap gap-1.5 pt-1">
          {photos.map((p) => (
            <button key={p.id} onClick={() => remove(p.id)} className="text-[11px] text-slate-500 flex items-center gap-1 px-2 py-1 rounded-lg border border-white/10">
              <Trash2 className="w-3 h-3" /> {p.date}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
