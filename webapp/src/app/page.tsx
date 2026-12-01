'use client';

import React, { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Flame, Dumbbell, ChevronRight, Check, Swords, Clock, Camera, Lock, Plus, Zap } from 'lucide-react';
import { MuscleHeatmapCard } from '@/components/MuscleHeatmapSVG';
import { api, ApiError } from '@/lib/api';
import { ErrorCard } from '@/components/ErrorCard';
import { PlanTeaser } from '@/components/PlanTeaser';
import { AvatarCard } from '@/components/AvatarCard';
import { StrengthChart } from '@/components/StrengthChart';
import { DailyHabits } from '@/components/DailyHabits';
import { WEEKDAY_FULL, nextTrainingDay, todayIndex } from '@/components/SchedulePicker';
import { PhysiqueArt } from '@/components/PhysiqueArt';
import { Welcome, welcomeSeen } from '@/components/Welcome';
import { InviteCard } from '@/components/InviteCard';
import { TrialCountdown } from '@/components/TrialCountdown';
import { TrainTimeCard } from '@/components/TrainTimeCard';
import { StreakCard } from '@/components/StreakCard';
import { triggerHaptic } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

// Kaloriya halqasi: qancha yeyildi / qancha qoldi bir qarashda
function Ring({ value, max }: { value: number; max: number }) {
  const r = 34;
  const c = 2 * Math.PI * r;
  const pct = max > 0 ? Math.min(1, value / max) : 0;
  return (
    <svg viewBox="0 0 80 80" className="w-24 h-24 -rotate-90 shrink-0" aria-hidden>
      <circle cx="40" cy="40" r={r} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="8" />
      <circle cx="40" cy="40" r={r} fill="none" stroke="#a3e635" strokeWidth="8" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - pct)} className="transition-all duration-700" />
    </svg>
  );
}

function Macro({ label, value, max, color }: { label: string; value: number; max: number; color: string }) {
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs">
        <span className="text-slate-400">{label}</span>
        <span className="text-white font-semibold">
          {Math.round(value)}
          <span className="text-slate-500">/{max} g</span>
        </span>
      </div>
      <div className="h-1.5 rounded-full bg-white/[0.08] overflow-hidden">
        <div className={`h-full rounded-full ${color} transition-all duration-700`} style={{ width: `${max ? Math.min(100, (value / max) * 100) : 0}%` }} />
      </div>
    </div>
  );
}

export default function Dashboard() {
  const { t } = useI18n();
  const router = useRouter();
  const [profile, setProfile] = useState<any>(null);
  // "Keyinroq" — zal vaqti kartasi 3 kun ko'rinmaydi (bosh sahifa juda uzun edi); faqat shu qurilmada eslab qolinadi
  const [trainLater, setTrainLater] = useState(false);
  useEffect(() => {
    try { setTrainLater(Number(localStorage.getItem('trainTimeLater') || 0) > Date.now()); } catch {}
  }, []);
  const [error, setError] = useState<unknown>(null);
  const [nut, setNut] = useState<any>(null);
  const [heatmap, setHeatmap] = useState<Record<string, any> | null>(null);
  const [plan, setPlan] = useState<any>(null);
  const [planError, setPlanError] = useState<unknown>(null);
  const [showWelcome, setShowWelcome] = useState(false);
  const [trainAnyway, setTrainAnyway] = useState(false);
  const [progress, setProgress] = useState<{ has_baseline: boolean; due: boolean; checkin_days: number } | null>(null);

  const load = useCallback(() => {
    setError(null);
    api('/users/profile')
      .then((p) => {
        setProfile(p);
        if (!p.archetype.id || !p.user.is_onboarded || !welcomeSeen()) setShowWelcome(true);
      })
      .catch(setError);
    api('/workouts/heatmap').then((h) => setHeatmap(h.heatmap)).catch(() => {});
    api('/nutrition/today').then(setNut).catch(() => {});
    api('/users/progress').then(setProgress).catch(() => {});
    setPlan(null);
    setPlanError(null);
    api('/workouts/today?mode=middle').then(setPlan).catch(setPlanError);
  }, []);

  useEffect(load, [load]);

  if (error) return <ErrorCard error={error} onRetry={load} />;
  if (!profile) return <p className="text-center text-sm text-slate-400 pt-16">{t('Yuklanmoqda…')}</p>;

  const u = profile.user;
  const arch = profile.archetype;
  const firstName = (u.full_name || '').split(' ')[0];
  const paywall = planError instanceof ApiError && planError.status === 402;
  const totalSets = plan ? plan.exercises.reduce((s: number, e: any) => s + (e.working_sets_count || 0), 0) : 0;
  const minutes = plan ? Math.max(15, Math.round((totalSets * (plan.rest_seconds + 45)) / 60 / 5) * 5) : 0;
  const kcalEaten = nut?.totals.kcal ?? 0;
  const kcalTarget = nut?.targets.kcal ?? u.targets.kcal ?? 0;

  const journey = [
    // Welcome oqimi bilan bir xil tartib: maqsad → tana skani → 1-mashq → ovqat
    { done: !!arch.id, title: 'Maqsadni tanlash', hint: 'Qanday tanani xohlaysiz', href: '/profile' },
    { done: !!progress?.has_baseline, title: 'Boshlang‘ich (oldin) rasm', hint: '4 haftadan keyin taqqoslab, natijani ko‘rsatamiz', href: '/profile#progress' },
    { done: u.workouts_done > 0, title: 'Birinchi mashqni bajarish', hint: '15–45 daqiqa, telefon qo‘lingizda', href: '/workout' },
    { done: (nut?.meals.length ?? 0) > 0, title: 'Bugungi ovqatni kiritish', hint: 'Taom rasmini yoki nomini yuboring', href: '/nutrition' },
  ];
  const journeyDone = journey.filter((j) => j.done).length;
  const schedule: number[] = profile.schedule ?? [];
  const restDay = schedule.length > 0 && !schedule.includes(todayIndex());
  const nextDay = nextTrainingDay(schedule);

  return (
    <div className="space-y-4">
      {showWelcome && (
        <Welcome
          name={firstName}
          archetypeId={arch.id}
          kcal={kcalTarget || null}
          needsSetup={!u.is_onboarded}
          onDone={(goWorkout, newArch) => {
            setShowWelcome(false);
            load(); // sozlashdan keyin me'yor va reja yangilansin
            if (goWorkout) router.push('/workout');
          }}
        />
      )}

      {/* 1. Salomlashish */}
      <header className="flex items-center justify-between pt-1">
        <div>
          <p className="text-sm text-slate-400">{t('Salom')}{firstName ? `, ${firstName}` : ''} 👋</p>
          <h1 className="text-2xl font-black text-white tracking-tight">{t('Bugungi rejangiz')}</h1>
        </div>
        <div className={`flex items-center gap-1.5 px-3 py-2 rounded-2xl border ${u.streak_days > 0 ? 'bg-orange-500/15 border-orange-400/30 text-orange-300' : 'bg-white/[0.04] border-white/10 text-slate-400'}`}>
          <Flame className={`w-5 h-5 ${u.streak_days > 0 && u.streak_today ? 'fill-orange-400 text-orange-400' : u.streak_days > 0 ? 'text-orange-400' : ''}`} />
          <span className="font-black text-base leading-none">{u.streak_days}</span>
          <span className="text-[11px] leading-none">{t('kun')}</span>
        </div>
      </header>

      <StreakCard days={u.streak_days ?? 0} today={!!u.streak_today} best={u.streak_best ?? 0} freezes={u.streak_freezes ?? 0} />

      {/* Arena: reyting va battle — 2 kun faol bo'lgach chiqadi; birinchi kunda yangi boshlovchini chalg'itmasin */}
      {((u.streak_best ?? 0) >= 2 || (u.workouts_done ?? 0) > 0) && (
      <Link href="/arena" className="flex items-center gap-3 p-4 rounded-3xl bg-gradient-to-r from-violet-500/20 to-fuchsia-500/10 border border-violet-400/20 active:scale-[0.99] transition">
        <span className="w-11 h-11 rounded-2xl bg-violet-500 text-white flex items-center justify-center shrink-0">
          <Swords className="w-5 h-5" />
        </span>
        <div className="flex-1">
          <p className="font-bold text-white">{t('Reyting va Battle ⚔️')}</p>
          <p className="text-xs text-slate-400">{t('Do‘st yoki random raqib bilan 7 kunlik battle — g‘olibga PRO sovg‘a')}</p>
        </div>
        <ChevronRight className="w-5 h-5 text-slate-500" />
      </Link>
      )}

      <TrialCountdown />

      {/* Zal vaqti so'ralmagan bo'lsa: shu vaqtdan 1 soat oldin bot reja yuboradi */}
      {!profile.train_time && !trainLater && (
        <TrainTimeCard
          days={profile.schedule ?? []}
          time={null}
          onLater={() => {
            setTrainLater(true);
            try { localStorage.setItem('trainTimeLater', String(Date.now() + 3 * 86400000)); } catch {}
          }}
        />
      )}

      {/* 2. Maqsad */}
      {arch.id && (
        <Link href="/profile" className="flex items-center gap-3 p-3 rounded-2xl bg-white/[0.04] border border-white/5 active:scale-[0.99] transition">
          <PhysiqueArt id={arch.id} className="w-16 h-16 shrink-0" />
          <div className="flex-1 min-w-0">
            <span className="text-[11px] text-slate-400">{t('Maqsadingiz')}</span>
            <p className="font-bold text-white truncate">{arch.name}</p>
          </div>
          {arch.match_pct > 0 && <span className="text-xs font-bold text-lime-300 bg-lime-400/10 px-2 py-1 rounded-lg">{arch.match_pct}% {t('moslik')}</span>}
          <ChevronRight className="w-5 h-5 text-slate-500" />
        </Link>
      )}

      {/* 3. Asosiy harakat: bugungi mashq */}
      <section className="relative overflow-hidden rounded-3xl p-5 bg-gradient-to-br from-lime-400 to-emerald-500 text-slate-950 shadow-[0_12px_40px_rgba(163,230,53,0.25)]">
        <Dumbbell className="absolute -right-6 -bottom-6 w-36 h-36 opacity-10 rotate-[-20deg]" strokeWidth={1.5} />
        <span className="text-xs font-black uppercase tracking-wider opacity-70">{t('Bugungi mashq')}</span>
        {paywall ? (
          <>
            <h2 className="text-xl font-black mt-1 flex items-center gap-2">
              <Lock className="w-5 h-5" /> {t('Bepul mashq bajarildi')}
            </h2>
            <p className="text-sm font-medium opacity-80 mt-1">{t('Har kungi reja uchun PRO ni yoqing yoki 1 haftalik bepul sinovni boshlang.')}</p>
            <div className="mt-3"><PlanTeaser dark /></div>
            <Link href="/profile?pro=1" className="mt-4 w-full min-h-[52px] rounded-2xl bg-slate-950 text-lime-300 font-black flex items-center justify-center gap-2 active:scale-[0.98] transition">
              {t('PRO ni ochish')} <ChevronRight className="w-5 h-5" />
            </Link>
          </>
        ) : planError ? (
          <div className="mt-2">
            <ErrorCard error={planError} onRetry={load} />
          </div>
        ) : !plan ? (
          <p className="text-sm font-semibold mt-2 opacity-70">{t('Reja tayyorlanmoqda…')}</p>
        ) : restDay && !trainAnyway ? (
          <>
            <h2 className="text-2xl font-black mt-1 leading-tight">{t('Bugun dam kuni')} 😴</h2>
            <p className="text-sm font-medium opacity-80 mt-1">
              {t('Mushak dam olganda o‘sadi. 20–30 daqiqa yurish va cho‘zilish yetarli.')}
              {nextDay !== null ? ` ${t('Keyingi mashq:')} ${t(WEEKDAY_FULL[nextDay])}.` : ''}
            </p>
            <button
              onClick={() => setTrainAnyway(true)}
              className="mt-4 w-full min-h-[50px] rounded-2xl bg-slate-950/80 text-lime-300 font-bold active:scale-[0.98] transition"
            >
              {t('Baribir bugun mashq qilaman')}
            </button>
          </>
        ) : (
          <>
            <h2 className="text-2xl font-black mt-1 leading-tight">{t(plan.program?.day ?? 'Butun tana')}</h2>
            <div className="flex items-center gap-3 text-sm font-semibold mt-2 opacity-80">
              <span className="flex items-center gap-1">
                <Dumbbell className="w-4 h-4" /> {t('{n} ta mashq', { n: plan.total_exercises })}
              </span>
              <span className="flex items-center gap-1">
                <Clock className="w-4 h-4" /> ~{minutes} {t('daqiqa')}
              </span>
            </div>
            <p className="text-sm mt-1 opacity-70 truncate">
              {t('Birinchisi:')} {plan.exercises[0]?.exercise_name}
            </p>
            <Link
              href="/workout"
              onClick={() => triggerHaptic('medium')}
              className="mt-4 w-full min-h-[54px] rounded-2xl bg-slate-950 text-lime-300 text-base font-black flex items-center justify-center gap-2 active:scale-[0.98] transition"
            >
              {t('Mashqni boshlash')} <ChevronRight className="w-5 h-5" strokeWidth={3} />
            </Link>
          </>
        )}
      </section>

      {progress?.has_baseline && progress.due && (
        <Link href="/profile#progress" className="flex items-center gap-3 p-4 rounded-3xl bg-amber-400/10 border border-amber-400/30 active:scale-[0.99] transition">
          <span className="w-11 h-11 rounded-2xl bg-amber-400 text-slate-950 flex items-center justify-center shrink-0">
            <Camera className="w-5 h-5" />
          </span>
          <div className="flex-1">
            <p className="font-bold text-white">{t('Progress rasm vaqti!')}</p>
            <p className="text-xs text-slate-400">{t('{d} kun o‘tdi: rasm yuklang — oldingisi bilan taqqoslab, rejani kuchaytiramiz', { d: progress.checkin_days })}</p>
          </div>
          <ChevronRight className="w-5 h-5 text-slate-500" />
        </Link>
      )}

      {/* Zalga bormagan kun ham: 10 daqiqalik uy mashqi (hamma uchun ochiq) */}
      <Link href="/workout?quick=1" className="flex items-center gap-3 p-4 rounded-3xl bg-gradient-to-r from-sky-500/20 to-cyan-400/10 border border-sky-400/25 active:scale-[0.99] transition">
        <span className="w-11 h-11 rounded-2xl bg-sky-500 text-white flex items-center justify-center shrink-0">
          <Zap className="w-5 h-5" aria-hidden />
        </span>
        <div className="flex-1">
          <p className="font-bold text-white">{t('10 daqiqalik uy mashqi')}</p>
          <p className="text-xs text-slate-400">{t('Jihozsiz, rasmlar bilan — zalga bormagan kun ham olovni saqlang')}</p>
        </div>
        <ChevronRight className="w-5 h-5 text-slate-500" aria-hidden />
      </Link>

      {/* 4. Ovqat */}
      <section className="rounded-3xl p-4 bg-white/[0.04] border border-white/5">
        <div className="flex items-center gap-4">
          <div className="relative">
            <Ring value={kcalEaten} max={kcalTarget} />
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-lg font-black text-white leading-none">{Math.max(0, kcalTarget - kcalEaten)}</span>
              <span className="text-[10px] text-slate-400 mt-0.5">{t('kkal qoldi')}</span>
            </div>
          </div>
          <div className="flex-1 space-y-2.5">
            <Macro label={t('Oqsil')} value={nut?.totals.protein_g ?? 0} max={nut?.targets.protein_g ?? u.targets.protein_g ?? 0} color="bg-lime-400" />
            <Macro label={t('Uglevod')} value={nut?.totals.carbs_g ?? 0} max={nut?.targets.carbs_g ?? u.targets.carbs_g ?? 0} color="bg-sky-400" />
            <Macro label={t('Yog‘')} value={nut?.totals.fats_g ?? 0} max={nut?.targets.fats_g ?? u.targets.fats_g ?? 0} color="bg-amber-400" />
          </div>
        </div>
        <Link href="/nutrition" className="mt-4 w-full min-h-[48px] rounded-2xl bg-white/[0.06] border border-white/10 text-white text-sm font-bold flex items-center justify-center gap-2 active:scale-[0.98] transition">
          <Plus className="w-4 h-4" /> {t('Ovqat qo‘shish')}
        </Link>
      </section>

      <DailyHabits />

      {/* 5. Boshlash yo'li (ketma-ket qadamlar) */}
      {journeyDone < journey.length && (
        <section className="rounded-3xl p-4 bg-white/[0.04] border border-white/5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-black text-white">{t('Boshlash yo‘li')}</h2>
            <span className="text-xs font-bold text-lime-300">
              {journeyDone}/{journey.length}
            </span>
          </div>
          <ol className="space-y-2">
            {journey.map((j, i) => {
              const firstOpen = !j.done && journey.findIndex((x) => !x.done) === i;
              const row = (
                <div className={`flex items-center gap-3 p-3 rounded-2xl ${firstOpen ? 'bg-lime-400/10 border border-lime-400/30' : ''}`}>
                  <span className={`w-8 h-8 shrink-0 rounded-full flex items-center justify-center text-sm font-black ${j.done ? 'bg-lime-400 text-slate-950' : firstOpen ? 'border-2 border-lime-400 text-lime-300' : 'border-2 border-white/15 text-slate-500'}`}>
                    {j.done ? <Check className="w-4 h-4" strokeWidth={3} /> : i + 1}
                  </span>
                  <div className="flex-1 min-w-0">
                    <p className={`text-sm font-bold ${j.done ? 'text-slate-500 line-through' : 'text-white'}`}>{t(j.title)}</p>
                    {!j.done && <p className="text-xs text-slate-400">{t(j.hint)}</p>}
                  </div>
                  {!j.done && j.href && <ChevronRight className="w-5 h-5 text-slate-500" />}
                  {!j.done && !j.href && <Camera className="w-5 h-5 text-slate-500" />}
                </div>
              );
              return <li key={j.title}>{!j.done && j.href ? <Link href={j.href}>{row}</Link> : row}</li>;
            })}
          </ol>
        </section>
      )}

      {/* 6. Progress */}
      <h2 className="font-black text-white pt-2 px-1">{t('Progressingiz')}</h2>
      <StrengthChart />
      {profile.avatar && <AvatarCard avatar={profile.avatar} />}

      {profile.transformation?.days > 0 && (
        <div className="rounded-3xl p-4 bg-white/[0.04] border border-white/5 text-sm text-slate-300 space-y-1">
          <span className="text-xs font-bold text-lime-300">{t('{n} kunlik o‘zgarish', { n: profile.transformation.days })}</span>
          <p>
            {t("Yog' (BF%):")} <strong className="text-white">{profile.transformation.bf_first} → {profile.transformation.bf_last}</strong>
          </p>
          <p>
            {t('Maqsad tanaga moslik:')} <strong className="text-white">{profile.transformation.match_first}% → {profile.transformation.match_last}%</strong>
          </p>
        </div>
      )}

      {heatmap && Object.keys(heatmap).length > 0 && <MuscleHeatmapCard heatmapData={heatmap} onSelectMuscle={() => {}} />}

      {profile.last_scan && (
        <div className="rounded-3xl p-4 bg-white/[0.04] border border-white/5 text-sm text-slate-300 space-y-1">
          <span className="text-xs font-bold text-sky-300">{t('Oxirgi tana skani')}</span>
          <p>
            {t("Yog':")} <strong className="text-white">{profile.last_scan.estimated_bf_min}–{profile.last_scan.estimated_bf_max}%</strong>
          </p>
          {profile.last_scan.lagging_muscles.length > 0 && (
            <p>
              {t('Orqada qolgan mushaklar:')} <strong className="text-amber-300">{profile.last_scan.lagging_muscles.join(', ')}</strong>
            </p>
          )}
        </div>
      )}

      {/* 8. Do'st taklifi: har do'st = 3 kun PRO */}
      <InviteCard />
    </div>
  );
}
