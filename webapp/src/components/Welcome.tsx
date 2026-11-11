'use client';

import React, { useEffect, useState } from 'react';
import { ArrowRight, Home, Dumbbell, MessageCircle, Sparkles, User, UtensilsCrossed, Camera, Target, Check } from 'lucide-react';
import Link from 'next/link';
import { api, apiPost } from '@/lib/api';
import { triggerHaptic } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';
import { PhysiquePicker, PhysiqueOption } from '@/components/PhysiquePicker';
import { InspirationCard } from '@/components/InspirationCard';

export const WELCOME_KEY = 'peak_welcome_v1';

export function welcomeSeen(): boolean {
  try {
    return localStorage.getItem(WELCOME_KEY) === '1';
  } catch {
    return false;
  }
}

interface Props {
  name: string;
  archetypeId: string | null;
  kcal: number | null;
  needsSetup: boolean;
  onDone: (goToWorkout: boolean, archetypeId: string | null) => void;
}

// Birinchi kirish: 4 qadam — salom, maqsad, ilova qanday ishlaydi, boshlash
export function Welcome({ name, archetypeId, kcal, needsSetup, onDone }: Props) {
  const { t } = useI18n();
  const [step, setStep] = useState(0);
  const [options, setOptions] = useState<PhysiqueOption[]>([]);
  const [goal, setGoal] = useState<string | null>(archetypeId);
  const [saving, setSaving] = useState(false);
  const [showInspo, setShowInspo] = useState(false);
  const STEPS = ['hello', ...(needsSetup ? ['about'] : []), 'goal', 'how', 'done'];
  const cur = STEPS[step];
  const [about, setAbout] = useState({ goal: '', tier: '', equipment: '', injury: 'none', sex: '', h: '', w: '', a: '' });
  const [planKcal, setPlanKcal] = useState<number | null>(kcal);
  const [trial, setTrial] = useState(false);
  const [aboutErr, setAboutErr] = useState('');
  const num = (v: string) => parseFloat(v.replace(',', '.'));
  const aboutValid =
    !!(about.goal && about.tier && about.equipment && about.sex) &&
    num(about.h) >= 120 && num(about.h) <= 230 && num(about.w) >= 30 && num(about.w) <= 250 && num(about.a) >= 12 && num(about.a) <= 80;

  useEffect(() => {
    api('/users/archetypes').then((d) => setOptions(d.archetypes)).catch(() => {});
  }, []);

  const finish = (goToWorkout: boolean) => {
    try {
      localStorage.setItem(WELCOME_KEY, '1');
    } catch {}
    onDone(goToWorkout, goal);
  };

  const pick = async (id: string) => {
    triggerHaptic('light');
    setGoal(id);
    setSaving(true);
    try {
      await apiPost(`/users/update-settings?archetype_id=${id}`);
    } catch {
      setGoal(archetypeId);
    } finally {
      setSaving(false);
    }
  };

  const next = async () => {
    triggerHaptic('medium');
    if (cur === 'about') {
      setSaving(true);
      setAboutErr('');
      try {
        const r = await apiPost('/users/onboarding', {
          goal: about.goal, tier: about.tier, equipment: about.equipment, injury: about.injury, sex: about.sex,
          height_cm: num(about.h), weight_kg: num(about.w), age: Math.round(num(about.a)),
        });
        setPlanKcal(r.targets.kcal);
        setTrial(!!r.trial_started);
      } catch (e: any) {
        setAboutErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
        return;
      } finally {
        setSaving(false);
      }
    }
    setStep((s) => s + 1);
  };

  const goalName = options.find((o) => o.id === goal)?.name;
  const canNext = !saving && (cur === 'goal' ? !!goal : cur === 'about' ? aboutValid : true);

  const howItWorks = [
    { icon: Home, title: 'Bugun', text: 'Har kuni nima qilish kerakligi: mashq, ovqat va keyingi qadam.' },
    { icon: Dumbbell, title: 'Mashq', text: "Har kuni sizga tayyor reja. Bosing, setlarni belgilang — vaznni o'zi hisoblaydi." },
    { icon: UtensilsCrossed, title: 'Ovqat', text: "Taom rasmini yoki nomini yuboring — kaloriya va oqsil hisoblanadi." },
    { icon: MessageCircle, title: 'Murabbiy', text: "Istalgan savol: og'riq, dieta, mashq texnikasi. 24/7 javob beradi." },
    { icon: User, title: 'Profil', text: "Maqsadni o'zgartirish, til, PRO va natijalaringiz." },
  ];

  return (
    <div className="fixed inset-0 z-[60] bg-[#07090f] flex flex-col max-w-md mx-auto">
      {/* yuqori: qadamlar */}
      <div className="flex items-center gap-1.5 px-5 pt-5">
        {STEPS.map((_, i) => (
          <span key={i} className={`h-1.5 rounded-full transition-all ${i <= step ? 'bg-lime-400 flex-[2]' : 'bg-white/10 flex-1'}`} />
        ))}
      </div>

      <div className="flex-1 overflow-y-auto px-5 pt-6 pb-4">
        {cur === 'hello' && (
          <div className="flex flex-col items-center text-center pt-6 space-y-5">
            <div className="w-20 h-20 rounded-3xl bg-gradient-to-br from-lime-300 to-emerald-500 flex items-center justify-center shadow-[0_10px_40px_rgba(163,230,53,0.35)]">
              <Dumbbell className="w-10 h-10 text-slate-950" strokeWidth={2.5} />
            </div>
            <div className="space-y-2">
              <h1 className="text-2xl font-black text-white leading-tight">
                {t('Salom')}{name ? `, ${name}` : ''}! 👋
              </h1>
              <p className="text-[15px] text-slate-300 leading-relaxed">
                {t("Men sizning shaxsiy AI murabbiyingizman. 1 daqiqada hammasini sozlab olamiz.")}
              </p>
            </div>
            <ul className="w-full text-left space-y-2.5 pt-2">
              {[
                { icon: Target, text: 'Maqsadingizga mos kunlik mashq rejasi' },
                { icon: UtensilsCrossed, text: 'Kaloriya va oqsil hisobi — rasm orqali' },
                { icon: MessageCircle, text: 'Savollaringizga javob beradigan murabbiy' },
              ].map(({ icon: Icon, text }) => (
                <li key={text} className="flex items-center gap-3 p-3.5 rounded-2xl bg-white/[0.04] border border-white/5">
                  <span className="w-9 h-9 shrink-0 rounded-xl bg-lime-400/15 text-lime-300 flex items-center justify-center">
                    <Icon className="w-5 h-5" />
                  </span>
                  <span className="text-sm text-slate-200">{t(text)}</span>
                </li>
              ))}
            </ul>
            <p className="text-[11px] text-slate-500">
              {t('Davom etib, siz')} <Link href="/legal" className="underline">{t('maxfiylik siyosati va shartlarga')}</Link> {t('rozilik bildirasiz.')}
            </p>
          </div>
        )}

        {cur === 'about' && (
          <div className="space-y-4">
            <div>
              <span className="text-xs font-bold text-lime-400">{t('{n}-qadam', { n: step })}</span>
              <h2 className="text-xl font-black text-white mt-1">{t('Siz haqingizda')}</h2>
              <p className="text-sm text-slate-400 mt-1">{t('Kaloriya, oqsil va mashq rejasi shu javoblardan hisoblanadi.')}</p>
            </div>
            {([
              ['goal', 'Asosiy maqsadingiz', [['fat_loss', '🔥 Yog‘ yoqish'], ['recomp', '⚖️ Yog‘ ↓, mushak ↑'], ['muscle_gain', '💪 Massa olish'], ['strength', '🏋️ Kuch']]],
              ['tier', 'Zaldagi tajribangiz', [['rookie', '🌱 0–6 oy'], ['warrior', '⚔️ 6–24 oy'], ['titan', '🗿 2+ yil']]],
              ['equipment', 'Qayerda shug‘ullanasiz', [['full_gym', '🏢 To‘liq zal'], ['dumbbells_only', '🏠 Faqat gantel'], ['home_calisthenics', '🤸 Uyda, o‘z vazn']]],
              ['injury', 'Bel yoki umurtqada muammo bormi', [['none', '✅ Yo‘q'], ['spine', '⚠️ Bor']]],
              ['sex', 'Jinsingiz', [['male', '👨 Erkak'], ['female', '👩 Ayol']]],
            ] as [keyof typeof about, string, [string, string][]][]).map(([key, label, opts]) => (
              <div key={key} className="space-y-1.5">
                <span className="text-sm font-bold text-white">{t(label)}</span>
                <div className={`grid gap-1.5 ${opts.length === 4 ? 'grid-cols-2' : opts.length === 3 ? 'grid-cols-3' : 'grid-cols-2'}`}>
                  {opts.map(([v, l]) => (
                    <button
                      key={v}
                      onClick={() => setAbout((a) => ({ ...a, [key]: v }))}
                      className={`min-h-[46px] rounded-xl text-sm font-bold px-2 border transition ${about[key] === v ? 'bg-lime-400 text-slate-950 border-lime-300' : 'bg-white/[0.04] border-white/10 text-slate-200'}`}
                    >
                      {t(l)}
                    </button>
                  ))}
                </div>
              </div>
            ))}
            <div className="grid grid-cols-3 gap-2">
              {([['h', "Bo'y", 'sm'], ['w', 'Vazn', 'kg'], ['a', 'Yosh', 'yosh']] as const).map(([k, label, unit]) => (
                <label key={k}>
                  <span className="block text-xs text-slate-400 mb-1">{t(label)}</span>
                  <div className="flex items-center bg-slate-950 border border-white/10 rounded-xl px-2 focus-within:border-lime-400">
                    <input
                      inputMode="decimal"
                      value={about[k]}
                      onChange={(e) => setAbout((a) => ({ ...a, [k]: e.target.value.replace(/[^0-9.,]/g, '').slice(0, 5) }))}
                      className="w-full min-h-[46px] bg-transparent text-white text-center font-bold outline-none"
                    />
                    <span className="text-xs text-slate-500">{t(unit)}</span>
                  </div>
                </label>
              ))}
            </div>
            {aboutErr && <p className="text-xs text-red-400">{aboutErr}</p>}
          </div>
        )}

        {cur === 'goal' && (
          <div className="space-y-4">
            <div>
              <span className="text-xs font-bold text-lime-400">{t('{n}-qadam', { n: step })}</span>
              <h2 className="text-xl font-black text-white mt-1">{t('Qanday tanaga ega bo‘lmoqchisiz?')}</h2>
              <p className="text-sm text-slate-400 mt-1">{t("Rasmga bosing. Mashq va ovqat rejasi shunga moslashadi. Keyin o'zgartirish mumkin.")}</p>
            </div>
            {options.length === 0 ? (
              <p className="text-sm text-slate-500 py-6 text-center">{t('Yuklanmoqda…')}</p>
            ) : (
              <PhysiquePicker items={options} selected={goal} onSelect={pick} />
            )}
            {showInspo ? (
              <InspirationCard onDone={(r) => setGoal(r.archetype_id)} />
            ) : (
              <button
                onClick={() => setShowInspo(true)}
                className="w-full flex items-center gap-3 p-4 rounded-2xl border border-dashed border-lime-400/40 bg-lime-400/5 text-left active:scale-[0.98]"
              >
                <Sparkles className="w-5 h-5 text-lime-300 shrink-0" />
                <span className="text-sm text-slate-200">
                  <strong className="text-white block">{t('Kimgadir o‘xshamoqchimisiz?')}</strong>
                  {t('Personaj, aktyor yoki sportchi nomini yozing yoki rasm yuklang')}
                </span>
                <Camera className="w-5 h-5 text-slate-500 ml-auto shrink-0" />
              </button>
            )}
          </div>
        )}

        {cur === 'how' && (
          <div className="space-y-4">
            <div>
              <span className="text-xs font-bold text-lime-400">{t('{n}-qadam', { n: step })}</span>
              <h2 className="text-xl font-black text-white mt-1">{t('Ilova qanday ishlaydi')}</h2>
              <p className="text-sm text-slate-400 mt-1">{t('Pastdagi menyuda 5 ta bo‘lim bor:')}</p>
            </div>
            <ul className="space-y-2.5">
              {howItWorks.map(({ icon: Icon, title, text }, i) => (
                <li key={title} className="flex gap-3 p-4 rounded-2xl bg-white/[0.04] border border-white/5">
                  <span className="w-10 h-10 shrink-0 rounded-xl bg-lime-400 text-slate-950 flex items-center justify-center">
                    <Icon className="w-5 h-5" strokeWidth={2.5} />
                  </span>
                  <div>
                    <h3 className="text-[15px] font-bold text-white">
                      {i + 1}. {t(title)}
                    </h3>
                    <p className="text-sm text-slate-400 leading-snug mt-0.5">{t(text)}</p>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        )}

        {cur === 'done' && (
          <div className="flex flex-col items-center text-center pt-8 space-y-5">
            <div className="w-20 h-20 rounded-full bg-lime-400 flex items-center justify-center shadow-[0_10px_40px_rgba(163,230,53,0.35)]">
              <Check className="w-10 h-10 text-slate-950" strokeWidth={3} />
            </div>
            <div className="space-y-2">
              <h2 className="text-2xl font-black text-white">{t('Hammasi tayyor!')}</h2>
              <p className="text-[15px] text-slate-300 leading-relaxed">
                {goalName ? <>{t('Maqsad:')} <strong className="text-lime-300">{goalName}</strong>. </> : null}
                {planKcal ? <>{t('Kunlik me’yor:')} <strong className="text-white">{planKcal} {t('kkal')}</strong>.</> : null}
              </p>
              {trial && (
                <p className="text-sm font-bold text-amber-300 bg-amber-400/10 border border-amber-400/30 rounded-xl px-3 py-2">
                  🎁 {t('1 haftalik bepul PRO yoqildi — hamma imkoniyatlar ochiq.')}
                </p>
              )}
              <p className="text-sm text-slate-400">{t('Eng yaxshi boshlanish — bugungi birinchi mashq.')}</p>
            </div>
          </div>
        )}
      </div>

      {/* pastki: katta asosiy tugma */}
      <div className="px-5 pt-3 pb-[max(env(safe-area-inset-bottom),1.25rem)] space-y-2 border-t border-white/5 bg-[#07090f]">
        {cur !== 'done' ? (
          <button
            onClick={next}
            disabled={!canNext}
            className="w-full min-h-[54px] rounded-2xl bg-lime-400 text-slate-950 text-base font-black flex items-center justify-center gap-2 disabled:opacity-40 active:scale-[0.98] transition"
          >
            {cur === 'hello' ? t('Boshladik') : cur === 'goal' && !goal ? t('Avval maqsadni tanlang') : cur === 'about' && !aboutValid ? t('Hamma savollarga javob bering') : saving ? t('Saqlanmoqda…') : t('Keyingisi')}
            <ArrowRight className="w-5 h-5" strokeWidth={2.5} />
          </button>
        ) : (
          <>
            <button
              onClick={() => finish(true)}
              className="w-full min-h-[54px] rounded-2xl bg-lime-400 text-slate-950 text-base font-black flex items-center justify-center gap-2 active:scale-[0.98] transition"
            >
              <Dumbbell className="w-5 h-5" strokeWidth={2.5} /> {t('Birinchi mashqni boshlash')}
            </button>
            <button onClick={() => finish(false)} className="w-full min-h-[44px] text-sm font-semibold text-slate-400">
              {t('Keyinroq, bosh sahifaga')}
            </button>
          </>
        )}
        {step > 0 && cur !== 'done' && (
          <button onClick={() => setStep((s) => s - 1)} className="w-full min-h-[40px] text-sm font-semibold text-slate-500">
            {t('Orqaga')}
          </button>
        )}
      </div>
    </div>
  );
}
