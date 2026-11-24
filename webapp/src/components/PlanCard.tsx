'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { Pencil, MessageCircle, RotateCcw, Sparkles, Loader2 } from 'lucide-react';
import { api, apiPost, ApiError } from '@/lib/api';
import { triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

export interface Plan {
  goal: string | null;
  tier: string;
  equipment: string;
  injury: string;
  split: string;
  style: string;
  ai?: boolean;
  why?: string | null;
  days: string[];
  avoid: { id: string; name: string }[];
}

type Field = 'goal' | 'tier' | 'equipment' | 'injury' | 'split';
// Welcome savolnomasi bilan bir xil variantlar va yozuvlar (tarjimalar allaqachon bor)
const OPTIONS: [Field, string, [string, string][]][] = [
  ['goal', 'Asosiy maqsadingiz', [['fat_loss', '🔥 Yog‘ yoqish'], ['recomp', '⚖️ Yog‘ ↓, mushak ↑'], ['muscle_gain', '💪 Massa olish'], ['strength', '🏋️ Kuch']]],
  ['tier', 'Zaldagi tajribangiz', [['rookie', '🌱 0–6 oy'], ['warrior', '⚔️ 6–24 oy'], ['titan', '🗿 2+ yil']]],
  ['equipment', 'Qayerda shug‘ullanasiz', [['full_gym', '🏢 To‘liq zal'], ['dumbbells_only', '🏠 Faqat gantel'], ['home_calisthenics', '🤸 Uyda, o‘z vazn']]],
  ['injury', 'Bel yoki umurtqada muammo bormi', [['none', '✅ Yo‘q'], ['spine', '⚠️ Bor']]],
  ['split', 'Mashq bo‘linishi', [['auto', '🤖 Avtomatik'], ['full_body', '🧍 Butun tana'], ['upper_lower', '↕️ Yuqori / pastki'], ['ppl', '🔁 Push / Pull / Legs'], ['bro', '🎯 Bo‘lim bo‘yicha']]],
];

// Profil: joriy reja + "Tahrirlash" (o'zi o'zgartiradi) yoki murabbiy chatida gaplashib o'zgartirish
export function PlanCard({ initial, onTargets }: { initial: Plan; onTargets: (kcal: number | null) => void }) {
  const { t } = useI18n();
  const [plan, setPlan] = useState(initial);
  const [edit, setEdit] = useState(false);
  const [draft, setDraft] = useState<Record<Field, string>>({ goal: initial.goal ?? 'recomp', tier: initial.tier, equipment: initial.equipment, injury: initial.injury, split: initial.split ?? 'auto' });
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');

  const [aiBusy, setAiBusy] = useState(false);
  // AI shaxsiy dastur: shablon o'rniga odamga moslab (maqsad, kunlar, orqada qolgan mushaklar) 170+ mashqdan tuziladi
  const buildAi = async () => {
    if (aiBusy) return;
    triggerHaptic('medium');
    setAiBusy(true);
    setErr('');
    try {
      const r = await apiPost('/workouts/ai-program');
      setPlan((p) => ({ ...p, ai: true, style: r.title, why: r.why, days: r.days }));
      triggerNotificationFeedback('success');
    } catch (e) {
      triggerNotificationFeedback('error');
      if (e instanceof ApiError && e.status === 402) window.location.assign('/profile?pro=1');
      else setErr((e as Error)?.message || t('Xatolik. Qayta urinib ko‘ring.'));
    } finally {
      setAiBusy(false);
    }
  };

  const patch = async (body: object) => {
    setBusy(true);
    setErr('');
    try {
      const r = await api('/users/plan', { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      setPlan(r.plan);
      onTargets(r.targets?.kcal ?? null);
      triggerNotificationFeedback('success');
      return true;
    } catch (e: any) {
      setErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
      triggerNotificationFeedback('error');
      return false;
    } finally {
      setBusy(false);
    }
  };

  const label = (f: Field, v: string | null) => {
    const o = OPTIONS.find(([k]) => k === f)?.[2].find(([val]) => val === v);
    return o ? t(o[1]) : '—';
  };

  return (
    <div className="bg-white/[0.04] border border-white/5 rounded-3xl p-4 space-y-3">
      <div className="flex items-center justify-between">
        <span className="text-xs font-bold text-lime-300">{t('Mening rejam')}</span>
        <button
          onClick={() => {
            triggerHaptic('light');
            setDraft({ goal: plan.goal ?? 'recomp', tier: plan.tier, equipment: plan.equipment, injury: plan.injury, split: plan.split ?? 'auto' });
            setEdit((v) => !v);
            setErr('');
          }}
          className="text-xs font-bold px-3 py-1.5 rounded-xl bg-white/10 text-slate-200 active:scale-95 flex items-center gap-1 min-h-[36px]"
        >
          <Pencil className="w-3.5 h-3.5" /> {edit ? t('Yopish') : t('Tahrirlash')}
        </button>
      </div>

      {!edit ? (
        <>
          {plan.ai && <span className="inline-flex items-center gap-1 text-[10px] font-black uppercase text-violet-200 bg-violet-500/20 border border-violet-400/30 rounded-full px-2 py-0.5"><Sparkles className="w-3 h-3" aria-hidden /> {t('AI shaxsiy dastur')}</span>}
          <p className="text-sm font-bold text-white">{t(plan.style)}</p>
          {plan.ai && plan.why && <p className="text-xs text-slate-300">{plan.why}</p>}
          <p className="text-xs text-slate-400">{plan.days.map((d) => t(d)).join(' → ')}</p>
          <button
            onClick={buildAi}
            disabled={aiBusy}
            className="w-full min-h-[48px] rounded-xl bg-gradient-to-r from-violet-500 to-fuchsia-500 text-white font-black text-sm flex items-center justify-center gap-2 disabled:opacity-70"
          >
            {aiBusy ? <><Loader2 className="w-4 h-4 animate-spin" aria-hidden /> {t('AI dastur tuzmoqda… (10–30 soniya)')}</> : <><Sparkles className="w-4 h-4" aria-hidden /> {plan.ai ? t('🔄 Yangi AI dastur tuzish') : t('🤖 AI menga shaxsiy dastur tuzsin')}</>}
          </button>
          <div className="grid grid-cols-2 gap-2 text-xs">
            {OPTIONS.map(([f, title]) => (
              <div key={f} className="bg-slate-800/50 p-2.5 rounded-xl border border-slate-700/50">
                <span className="text-[10px] text-slate-400 block">{t(title)}</span>
                <span className="font-bold text-white">{label(f, plan[f])}</span>
              </div>
            ))}
          </div>
          {plan.avoid.length > 0 && (
            <div className="space-y-1.5">
              <span className="text-[11px] text-slate-400">{t('Rejadan olib tashlangan mashqlar:')}</span>
              {plan.avoid.map((a) => (
                <div key={a.id} className="flex items-center justify-between text-xs text-slate-200 bg-slate-800/40 rounded-xl px-3 py-1">
                  <span>{a.name}</span>
                  <button onClick={() => patch({ restore_exercise_ids: [a.id] })} disabled={busy} className="flex items-center gap-1 text-lime-300 font-bold min-h-[36px]">
                    <RotateCcw className="w-3.5 h-3.5" /> {t('Qaytarish')}
                  </button>
                </div>
              ))}
            </div>
          )}
        </>
      ) : (
        <div className="space-y-3">
          {OPTIONS.map(([key, title, opts]) => (
            <div key={key} className="space-y-1.5">
              <span className="text-sm font-bold text-white">{t(title)}</span>
              <div className={`grid gap-1.5 ${opts.length === 3 ? 'grid-cols-3' : 'grid-cols-2'}`}>
                {opts.map(([v, l]) => (
                  <button
                    key={v}
                    disabled={busy}
                    onClick={() => {
                      // Bosilishi bilan saqlanadi: "Saqlash"gacha tushmay chiqib ketganlarda tanlov yo'qolib qolardi
                      if (draft[key] === v) return;
                      const prev = draft[key];
                      setDraft((d) => ({ ...d, [key]: v }));
                      patch({ [key]: v }).then((ok) => { if (!ok) setDraft((d) => ({ ...d, [key]: prev })); });
                    }}
                    aria-pressed={draft[key] === v}
                    className={`min-h-[44px] rounded-xl text-sm font-bold px-2 border transition ${draft[key] === v ? 'bg-lime-400 text-slate-950 border-lime-300' : 'bg-white/[0.04] border-white/10 text-slate-200'}`}
                  >
                    {t(l)}
                  </button>
                ))}
              </div>
            </div>
          ))}
          <p className="text-[11px] text-slate-400 text-center">{busy ? t('Saqlanmoqda…') : t('Tanlovingiz darhol saqlanadi ✓')}</p>
          <button
            onClick={() => setEdit(false)}
            className="w-full min-h-[48px] rounded-2xl bg-lime-400 text-slate-950 font-black"
          >
            {t('Tayyor')}
          </button>
        </div>
      )}

      {err && <p className="text-xs text-red-400">{err}</p>}
      <Link
        href={`/chat?ask=${encodeURIComponent(t('Rejamni o‘zgartirmoqchiman: '))}`}
        className="flex items-center justify-center gap-2 w-full min-h-[44px] rounded-xl border border-lime-400/30 text-lime-300 text-sm font-bold"
      >
        <MessageCircle className="w-4 h-4" /> {t('Murabbiy bilan gaplashib o‘zgartirish')}
      </Link>
    </div>
  );
}
