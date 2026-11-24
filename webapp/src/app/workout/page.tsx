'use client';

import React, { useState, useEffect } from 'react';
import { 
  Play, CheckCircle2, RotateCcw, RefreshCw, ChevronDown, 
  ChevronUp, Zap, Clock, Dumbbell, AlertTriangle, Trophy, Camera
} from 'lucide-react';
import { getTelegramWebApp, triggerHaptic, triggerNotificationFeedback, askConfirm } from '@/lib/telegram';
import Link from 'next/link';
import { ModeSelector, DifficultyMode } from '@/components/ModeSelector';
import { api, apiPost, ApiError } from '@/lib/api';
import { ErrorCard } from '@/components/ErrorCard';
import { PlanTeaser } from '@/components/PlanTeaser';
import { muscleLabel } from '@/lib/muscles';
import { ExerciseMedia } from '@/components/ExerciseMedia';
import { useI18n } from '@/lib/i18n';
import { StrengthSetup } from '@/components/StrengthSetup';
import { FormCheck } from '@/components/FormCheck';
import { WarmupCard } from '@/components/WarmupCard';
import dynamic from 'next/dynamic';
import { unlockCoachAudio } from '@/lib/coachAudio';
// Jonli kamera faqat ochilganda yuklanadi (MediaPipe og'ir)
const LiveCoach = dynamic(() => import('@/components/LiveCoach').then((m) => m.LiveCoach), { ssr: false });

interface WorkoutSet {
  id: number;
  weight: number;
  reps: number;
  rpe: number;
  isDone: boolean;
  isWarmup?: boolean;
  note?: string;
  notes?: Record<string, string>;
}

interface SwapOption {
  id: string;
  name: string;
  equipment: string;
  weight_ratio: number;
  primary_muscle?: string;
  cues?: string[];
}

interface Exercise {
  id: string;
  name: string;
  muscle: string;
  equipment: string;
  cues: string[];
  warmups: WorkoutSet[];
  workingSets: WorkoutSet[];
  swaps: SwapOption[];
  repsRange: string;
  rest: number;
  nameEn: string;
  loadNote: { key: string; value: string | null } | null;
  bodyweight: boolean;
}

// Backend /workouts/today javobini sahifa modeliga o'giradi
const toExercise = (x: any, idx: number): Exercise => ({
  id: x.exercise_id,
  name: x.exercise_name,
  muscle: x.primary_muscle,
  equipment: x.equipment ?? '',
  cues: x.cues ?? [],
  warmups: x.warmup_sets.map((w: any, i: number) => ({
    id: 1000 * (idx + 1) + i, weight: w.weight, reps: w.reps, rpe: 0, isDone: false, isWarmup: true, note: w.note_uz, notes: { uz: w.note_uz, ru: w.note_ru, en: w.note_en },
  })),
  workingSets: Array.from({ length: x.working_sets_count }, (_, i) => ({
    id: i + 1, weight: x.working_weight, reps: parseInt(x.reps_range, 10) || 8, rpe: x.target_rpe, isDone: false,
  })),
  swaps: x.swap_options ?? [],
  repsRange: String(x.reps_range),
  nameEn: x.name_en ?? x.exercise_name,
  rest: x.rest_seconds,
  loadNote: x.load_note ?? null,
  bodyweight: x.equipment === 'bodyweight',
});

// Vazn qadami: gantel 2 kg, qolganlari 2.5 kg
const weightStep = (ex: Exercise) => (ex.equipment === 'dumbbell' ? 2 : 2.5);

// Vazn nima uchun shunday: oddiy tilda izoh
const LOAD_NOTES: Record<string, string> = {
  estimated: "Boshlang'ich vazn tajribangiz va tana vazningizdan hisoblandi. 1-set og'ir yoki juda yengil bo'lsa, − / + bilan to'g'rilang.",
  from_record: 'Rekordingiz ({v} kg × 8) asosida hisoblandi.',
  overload_up: "Oldingi safar hamma setlar bajarildi — vazn oshdi: {v} kg. Shu tarzda kuch o'sadi.",
  overload_keep: "Oldingi safar ba'zi setlar qolib ketdi — shu vaznda ({v} kg) yana urinib ko'ring.",
  bodyweight: "O'z vazningiz bilan bajariladi. Oson bo'lsa, + bilan qo'shimcha og'irlik qo'shing.",
};

export default function WorkoutPage() {
  const { t, lang } = useI18n();
  const [mode, setMode] = useState<DifficultyMode>('middle');
  // ?quick=1 — 10 daqiqalik uy mashqi (jihozsiz); null — URL hali o'qilmagan (statik eksportda window yo'q)
  const [quick, setQuick] = useState<boolean | null>(null);
  useEffect(() => {
    const q = new URLSearchParams(window.location.search).get('quick') === '1';
    if (q) setMode('easy');
    setQuick(q);
  }, []);
  const [activeExIndex, setActiveExIndex] = useState(0);
  const [timerSeconds, setTimerSeconds] = useState<number | null>(null);
  const [isTimerRunning, setIsTimerRunning] = useState(false);

  const [exercises, setExercises] = useState<Exercise[]>([]);
  const [restSeconds, setRestSeconds] = useState(90);
  const [targetRpe, setTargetRpe] = useState(8.5);
  const [loadState, setLoadState] = useState<'loading' | 'ready' | 'paywall' | 'error'>('loading');
  const [loadError, setLoadError] = useState<unknown>(null);
  const [finishedMsg, setFinishedMsg] = useState<string | null>(null);
  const [finishing, setFinishing] = useState(false);
  const [completeError, setCompleteError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [strengthSet, setStrengthSet] = useState(true);
  const [liveOpen, setLiveOpen] = useState(false);
  const [editStrength, setEditStrength] = useState<{ experience: string; records: Record<string, number> } | null | undefined>(undefined);
  const [editDays, setEditDays] = useState<number[] | null>(null);
  const [tier, setTier] = useState<string | null>(null);
  const [program, setProgram] = useState<{ style: string; day: string; days?: string[]; day_index?: number; note?: string | null; ai?: boolean; finisher: string | null; daily_steps: number | null } | null>(null);
  const [aiBusy, setAiBusy] = useState(false);
  const [aiErr, setAiErr] = useState('');
  // Split kunini o'zi tanlaydi ("bugun orqa"); null — navbatdagi kun
  const [pickDay, setPickDay] = useState<number | null>(null);

  // Bugungi reja backenddan; rejim o'zgarsa qayta yuklanadi
  useEffect(() => {
    if (quick === null) return;
    let cancelled = false;
    setLoadState('loading');
    setActiveExIndex(0);
    setFinishedMsg(null);
    setCompleteError(null);
    api(quick ? '/workouts/quick' : `/workouts/today?mode=${mode}${pickDay !== null ? `&day=${pickDay}` : ''}`)
      .then((data) => {
        if (cancelled) return;
        setExercises(data.exercises.map(toExercise));
        setRestSeconds(data.rest_seconds);
        setTargetRpe(data.target_rpe);
        setProgram(data.program ?? null);
        setStrengthSet(data.strength_set !== false);
        setTier(data.athlete_tier ?? null);
        setLoadState('ready');
      })
      .catch((e) => {
        if (!cancelled) {
          setLoadError(e);
          setLoadState(e instanceof ApiError && e.status === 402 ? 'paywall' : 'error');
        }
      });
    return () => {
      cancelled = true;
    };
  }, [mode, reloadKey, quick, pickDay]);

  // Taymer hisobi
  useEffect(() => {
    let interval: any = null;
    if (isTimerRunning && timerSeconds !== null && timerSeconds > 0) {
      interval = setInterval(() => {
        setTimerSeconds((prev) => (prev ? prev - 1 : 0));
      }, 1000);
    } else if (timerSeconds === 0 && isTimerRunning) {
      triggerNotificationFeedback('success');
      setIsTimerRunning(false);
      setTimerSeconds(null);
    }
    return () => clearInterval(interval);
  }, [isTimerRunning, timerSeconds]);

  const startRestTimer = (seconds: number = 90) => {
    setTimerSeconds(seconds);
    setIsTimerRunning(true);
    triggerHaptic('medium');
  };

  const toggleSetDone = (setIndex: number, isWarmup: boolean = false) => {
    triggerHaptic('heavy');
    const updated = [...exercises];
    const currentEx = updated[activeExIndex];

    if (isWarmup) {
      currentEx.warmups[setIndex].isDone = !currentEx.warmups[setIndex].isDone;
    } else {
      currentEx.workingSets[setIndex].isDone = !currentEx.workingSets[setIndex].isDone;
      if (currentEx.workingSets[setIndex].isDone) {
        startRestTimer(currentEx.rest || restSeconds);
      }
    }
    setExercises(updated);
  };

  const updateWeight = (setIndex: number, delta: number) => {
    triggerHaptic('light');
    const updated = [...exercises];
    const currentSet = updated[activeExIndex].workingSets[setIndex];
    currentSet.weight = Math.max(0, Math.round((currentSet.weight + delta) * 10) / 10);
    setExercises(updated);
  };

  const updateReps = (setIndex: number, delta: number) => {
    triggerHaptic('light');
    const updated = [...exercises];
    const currentSet = updated[activeExIndex].workingSets[setIndex];
    currentSet.reps = Math.max(1, currentSet.reps + delta);
    setExercises(updated);
  };

  const currentExercise = exercises[activeExIndex];

  // 1-Tap Trenajor almashtirish: rejadagi mashqlarda yo'q birinchi muqobil; vazn weight_ratio bo'yicha, orqaga qaytish mumkin
  const swapEquipment = () => {
    const taken = new Set(exercises.map((e) => e.id));
    const opt = currentExercise?.swaps.find((o) => !taken.has(o.id));
    if (!opt) {
      triggerNotificationFeedback('warning');
      return;
    }
    triggerHaptic('medium');
    const updated = [...exercises];
    updated[activeExIndex] = {
      ...currentExercise,
      id: opt.id,
      name: opt.name,
      nameEn: opt.name,
      equipment: opt.equipment,
      muscle: opt.primary_muscle ?? currentExercise.muscle,
      cues: opt.cues ?? currentExercise.cues,
      warmups: [], // eski mashq uchun hisoblangan razminka yangisiga mos emas
      swaps: [
        {
          id: currentExercise.id,
          name: currentExercise.name,
          equipment: currentExercise.equipment,
          weight_ratio: 1 / opt.weight_ratio,
          primary_muscle: currentExercise.muscle,
          cues: currentExercise.cues,
        },
      ],
      workingSets: currentExercise.workingSets.map((s) => ({
        ...s,
        weight: Math.round((s.weight * opt.weight_ratio) / 2.5) * 2.5,
      })),
    };
    setExercises(updated);
  };

  const anySetDone = exercises.some((e) => e.workingSets.some((s) => s.isDone));

  const changeMode = async (m: DifficultyMode) => {
    if (m === mode) return;
    if (anySetDone && !finishedMsg && !(await askConfirm(t("Joriy mashg'ulot natijalari yo'qoladi. Rejimni almashtiraymi?")))) return;
    setMode(m);
  };

  // Bir bosishda: hamma ishchi setlar rejadagi vazn/takror bilan bajarildi deb belgilanadi va yakunlanadi —
  // har setni alohida bosish erinchoqlik sababli tashlab ketilardi
  const finishAll = async () => {
    if (finishing) return;
    if (!(await askConfirm(t('Hamma setlar rejadagidek bajarildi deb yakunlaymi?')))) return;
    const all = exercises.map((e) => ({ ...e, workingSets: e.workingSets.map((s) => ({ ...s, isDone: true })) }));
    setExercises(all);
    await finishWorkout(all);
  };

  const finishWorkout = async (list: Exercise[] = exercises) => {
    if (finishing) return; // ikki marta bosishdan himoya
    setFinishing(true);
    setCompleteError(null);
    triggerHaptic('heavy');
    try {
      const res = await apiPost('/workouts/complete', {
        mode,
        day: quick ? undefined : program?.day,
        exercises: list.map((e) => ({
          exercise_id: e.id,
          warmup_sets: e.warmups.filter((w) => w.isDone).map(({ weight, reps }) => ({ weight, reps })),
          working_sets: e.workingSets.map((s) => ({ weight: s.weight, reps: s.reps, rpe: s.rpe, done: s.isDone })),
        })),
      });
      triggerNotificationFeedback('success');
      const recs = (res.records ?? []).map((r: any) => t('🏆 Yangi rekord: {ex} — {kg} kg (oldin {old})', { ex: r.exercise, kg: r.weight, old: r.old }));
      const gift = res.streak_info?.gift ? [t('🎁 Olov sovg‘asi: +{d} kun PRO', { d: res.streak_info.gift })] : [];
      setFinishedMsg([t('+{xp} XP • 🔥 {days}-kunlik olov', { xp: res.xp_gained, days: res.streak_info.streak }), ...recs, ...gift].join('\n'));
    } catch (e) {
      triggerNotificationFeedback('error');
      if (e instanceof ApiError && e.status === 402) {
        setLoadError(e);
        setLoadState('paywall');
      } else {
        // kiritilgan setlar yo'qolmasin: sahifa o'z holicha qoladi, xabar ko'rsatiladi
        setCompleteError(t("Mashg'ulot saqlanmadi. Internetni tekshirib, qayta urinib ko'ring."));
      }
    } finally {
      setFinishing(false);
    }
  };


  // Jonli kameradan kelgan takror soni navbatdagi bajarilmagan setga yoziladi
  const saveLiveSet = (reps: number) => {
    const updated = [...exercises];
    const ex = updated[activeExIndex];
    const idx = ex.workingSets.findIndex((s) => !s.isDone);
    if (idx >= 0) {
      ex.workingSets[idx] = { ...ex.workingSets[idx], reps, isDone: true };
      setExercises(updated);
      startRestTimer(ex.rest || restSeconds);
      triggerNotificationFeedback('success');
    }
    setLiveOpen(false);
  };

  const openStrength = () => {
    api('/users/profile')
      .then((p) => { setEditDays(p.schedule ?? null); setEditStrength(p.strength ?? null); })
      .catch(() => setEditStrength(null));
  };

  // Kuch profili hali yo'q bo'lsa — vaznlar to'g'ri chiqishi uchun avval 2 ta savol
  if (loadState === 'ready' && (!strengthSet || editStrength !== undefined)) {
    return (
      <StrengthSetup
        initial={editStrength ?? null}
        initialDays={editDays}
        tier={tier}
        onSaved={() => {
          setEditStrength(undefined);
          setStrengthSet(true);
          setReloadKey((k) => k + 1);
        }}
      />
    );
  }

  if (loadState !== 'ready' || !currentExercise) {
    return (
      <div className="space-y-4">
        <ModeSelector selectedMode={mode} onSelect={changeMode} />
        {loadState === 'loading' ? (
          <p className="text-center text-sm text-slate-400 py-6">{t("Reja tayyorlanmoqda…")}</p>
        ) : loadState === 'ready' ? (
          <p className="text-center text-sm text-slate-400 py-6">
            {t("Bugun uchun mashq topilmadi. Botda /start orqali jihoz yoki jarohat sozlamasini o'zgartiring.")}
          </p>
        ) : (
          <>
            {loadState === 'paywall' && <PlanTeaser />}
            <ErrorCard error={loadError} onRetry={() => setReloadKey((k) => k + 1)} />
          </>
        )}
      </div>
    );
  }

  const exDone = (e: Exercise) => e.workingSets.length > 0 && e.workingSets.every((s) => s.isDone);
  const currentDone = exDone(currentExercise);
  const doneCount = exercises.filter(exDone).length;
  const step = weightStep(currentExercise);
  const note = currentExercise.loadNote ? LOAD_NOTES[currentExercise.loadNote.key] : null;
  const weightLabel = (w: number) => (currentExercise.bodyweight && w === 0 ? t("O'z vazn") : `${w} ${t('kg')}`);
  const goNext = () => {
    triggerHaptic('medium');
    setActiveExIndex((i) => Math.min(exercises.length - 1, i + 1));
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <div className="space-y-4">
      {/* 1. Sarlavha va dam taymeri */}
      <div className="flex items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-black text-white">{t("Bugungi mashg'ulot")}</h1>
          <p className="text-xs text-slate-400 mt-0.5">
            {program ? `${t(program.day)} · ` : ''}
            {t('{d} / {n} mashq bajarildi', { d: doneCount, n: exercises.length })}
          </p>
        </div>
        {timerSeconds !== null && (
          <button
            onClick={() => { setTimerSeconds(null); setIsTimerRunning(false); }}
            className="bg-lime-400 text-slate-950 px-3.5 py-2 rounded-2xl flex items-center gap-2 shadow-[0_6px_20px_rgba(163,230,53,0.3)]"
            aria-label={t('Dam taymerini to‘xtatish')}
          >
            <Clock className="w-4 h-4" />
            <span className="font-mono font-black">
              {Math.floor(timerSeconds / 60)}:{(timerSeconds % 60).toString().padStart(2, '0')}
            </span>
          </button>
        )}
      </div>

      {!quick && program?.note && (
        <p className="text-xs text-violet-100 bg-violet-500/15 border border-violet-400/30 rounded-xl px-3 py-2">🤖 {program.note}</p>
      )}
      {!quick && program && !program.ai && loadState === 'ready' && (
        <button
          onClick={async () => {
            if (aiBusy) return;
            triggerHaptic('medium');
            setAiBusy(true);
            try {
              await apiPost('/workouts/ai-program');
              triggerNotificationFeedback('success');
              setPickDay(null);
              setReloadKey((k) => k + 1);
            } catch (e) {
              triggerNotificationFeedback('error');
              // PRO emas — to'g'ridan-to'g'ri PRO oynasi; boshqa xato tugma ostida (pastda ko'rinmay qolardi)
              if (e instanceof ApiError && e.status === 402) window.location.assign('/profile?pro=1');
              else setAiErr((e as Error)?.message || t('Xatolik. Qayta urinib ko‘ring.'));
            } finally {
              setAiBusy(false);
            }
          }}
          disabled={aiBusy}
          className="w-full min-h-[48px] rounded-2xl bg-gradient-to-r from-violet-500 to-fuchsia-500 text-white font-black text-sm disabled:opacity-70"
        >
          {aiBusy ? t('AI dastur tuzmoqda… (10–30 soniya)') : t('🤖 Bu umumiy shablon — AI sizga moslab dastur tuzsinmi?')}
        </button>
      )}
      {aiErr && <p role="alert" className="text-xs text-rose-400">{aiErr}</p>}

      {!quick && program?.days && program.days.length > 1 && (
        <div className="space-y-1.5">
          <span className="text-xs text-slate-400">{t('Bugun qaysi kun?')}</span>
          <div className="flex gap-2 overflow-x-auto pb-1 scrollbar-none -mx-4 px-4">
            {program.days.map((d, i) => (
              <button
                key={d}
                onClick={async () => {
                  if (i === program.day_index) return;
                  if (doneCount > 0 && !(await askConfirm(t("Joriy mashg'ulot natijalari yo'qoladi. Kunni almashtiraymi?")))) return;
                  triggerHaptic('light');
                  setPickDay(i);
                }}
                aria-pressed={i === program.day_index}
                className={`shrink-0 min-h-[40px] px-3 rounded-xl text-xs font-bold border transition ${i === program.day_index ? 'bg-lime-400 text-slate-950 border-lime-300' : 'bg-white/[0.04] border-white/10 text-slate-300'}`}
              >
                {t(d)}
              </button>
            ))}
          </div>
        </div>
      )}

      {!quick && <ModeSelector selectedMode={mode} onSelect={changeMode} />}

      {/* Umumiy razminka: birinchi mashqdan oldin */}
      <WarmupCard />

      {/* 2. Mashqlar ro'yxati: to'liq nomlar bilan */}
      <div className="flex gap-2 overflow-x-auto pb-1 scrollbar-none -mx-4 px-4">
        {exercises.map((ex, idx) => {
          const active = activeExIndex === idx;
          return (
            <button
              key={ex.id}
              onClick={() => { triggerHaptic('light'); setActiveExIndex(idx); }}
              className={`shrink-0 w-36 min-h-[60px] text-left px-3 py-2 rounded-2xl border transition ${
                active ? 'bg-lime-400 text-slate-950 border-lime-300' : exDone(ex) ? 'bg-lime-400/10 border-lime-400/30 text-lime-200' : 'bg-white/[0.04] text-slate-300 border-white/10'
              }`}
            >
              <span className={`flex items-center gap-1 text-[11px] font-bold ${active ? 'text-slate-900/70' : 'text-slate-500'}`}>
                {exDone(ex) && <CheckCircle2 className="w-3.5 h-3.5" />} {idx + 1}-{t('mashq')}
              </span>
              <span className="block text-xs font-bold leading-tight line-clamp-2">{ex.name}</span>
            </button>
          );
        })}
      </div>

      {/* 3. Joriy mashq */}
      <div className="bg-white/[0.04] border border-white/5 rounded-3xl overflow-hidden">
        <div className="h-52 bg-slate-950 flex items-center justify-center relative overflow-hidden">
          <ExerciseMedia exerciseId={currentExercise.id} alt={currentExercise.name} />
          <span className="absolute bottom-2 left-2 z-10 text-[11px] text-lime-300 font-semibold bg-slate-900/85 px-2 py-1 rounded-lg">
            {t('Ishlaydigan mushak:')} {muscleLabel(currentExercise.muscle, t)}
          </span>
          {currentExercise.swaps.length > 0 && (
            <button
              onClick={swapEquipment}
              className="absolute top-3 right-3 z-10 bg-slate-900/90 border border-white/10 text-xs px-3 py-2 rounded-xl text-slate-200 flex items-center gap-1.5 active:scale-95"
            >
              <RefreshCw className="w-3.5 h-3.5 text-lime-400" /> {t('Trenajor band? Almashtirish')}
            </button>
          )}
        </div>

        <div className="p-4 space-y-4">
          <button
            onClick={() => {
              const url = `https://www.youtube.com/results?search_query=${encodeURIComponent(`${currentExercise.nameEn} proper form`)}`;
              const tg = getTelegramWebApp();
              if (tg?.openLink) tg.openLink(url);
              else window.open(url, '_blank');
            }}
            className="w-full min-h-[44px] rounded-2xl bg-red-500/15 border border-red-400/30 text-red-200 text-sm font-bold flex items-center justify-center gap-2 active:scale-[0.98]"
          >
            <Play className="w-4 h-4 fill-red-300" /> {t('Texnikani videoda ko‘rish (YouTube)')}
          </button>
          <div>
            <span className="text-xs font-bold text-slate-500">{t('{i} / {n} mashq', { i: activeExIndex + 1, n: exercises.length })}</span>
            <h2 className="text-xl font-black text-white leading-tight">{currentExercise.name}</h2>
          </div>

          {/* Vazifa: necha set, necha marta, qancha vazn, qancha dam */}
          <div className="grid grid-cols-3 gap-2 text-center">
            <div className="rounded-2xl bg-lime-400/10 border border-lime-400/25 p-2.5">
              <span className="block text-lg font-black text-white">{currentExercise.workingSets.length}</span>
              <span className="text-[11px] text-slate-400">{t('set (podxod)')}</span>
            </div>
            <div className="rounded-2xl bg-lime-400/10 border border-lime-400/25 p-2.5">
              <span className="block text-lg font-black text-white">{currentExercise.repsRange.replace('-', '–')}</span>
              <span className="text-[11px] text-slate-400">{t('marta har setda')}</span>
            </div>
            <div className="rounded-2xl bg-lime-400/10 border border-lime-400/25 p-2.5">
              <span className="block text-lg font-black text-white">{weightLabel(currentExercise.workingSets[0]?.weight ?? 0)}</span>
              <span className="text-[11px] text-slate-400">{t('vazn')}</span>
            </div>
          </div>
          {note && (
            <p className="text-xs text-slate-300 bg-white/[0.04] rounded-xl p-3 leading-relaxed">
              💡 {t(note, { v: currentExercise.loadNote?.value ?? '' })}
            </p>
          )}

          <div className="rounded-2xl bg-white/[0.03] border border-white/5 p-3 space-y-1 text-sm text-slate-300">
            <span className="text-xs font-bold text-amber-300 block mb-1">{t('Qanday bajariladi')}</span>
            {currentExercise.cues.map((c, i) => <p key={i}>{c}</p>)}
            <p className="text-xs text-slate-500 pt-1">
              {t('Setlar orasida {s} soniya dam oling — ✓ bosganingizda taymer o‘zi yoqiladi.', { s: currentExercise.rest })}
            </p>
          </div>

          {/* Qizdirish */}
          {currentExercise.warmups.length > 0 && (
            <div className="space-y-1.5">
              <span className="text-xs font-bold text-amber-300">{t('Qizdirish setlari (yengil, jarohatdan saqlaydi)')}</span>
              {currentExercise.warmups.map((w, idx) => (
                <button
                  key={w.id}
                  onClick={() => toggleSetDone(idx, true)}
                  className={`w-full flex items-center justify-between gap-2 p-3 rounded-2xl border text-left transition ${w.isDone ? 'bg-amber-400/10 border-amber-400/40' : 'bg-white/[0.03] border-white/10'}`}
                >
                  <span className="text-sm text-slate-200">
                    <strong className="text-white">{w.weight} {t('kg')} × {w.reps}</strong> {t('marta')}
                  </span>
                  <CheckCircle2 className={`w-6 h-6 shrink-0 ${w.isDone ? 'text-amber-300' : 'text-slate-600'}`} />
                </button>
              ))}
            </div>
          )}

          {/* Ishchi setlar */}
          <div className="space-y-2">
            <span className="text-xs font-bold text-lime-300">{t('Ishchi setlar — har birini bajargach ✓ bosing')}</span>
            {currentExercise.workingSets.map((s, idx) => (
              <div key={s.id} className={`p-3 rounded-2xl border transition ${s.isDone ? 'bg-lime-400/10 border-lime-400/50' : 'bg-white/[0.03] border-white/10'}`}>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-black text-white">{idx + 1}-{t('set')}</span>
                  <button
                    onClick={() => toggleSetDone(idx)}
                    className={`flex items-center gap-1.5 min-h-[40px] px-3 rounded-xl text-sm font-bold transition active:scale-95 ${s.isDone ? 'bg-lime-400 text-slate-950' : 'bg-white/10 text-slate-200'}`}
                  >
                    <CheckCircle2 className="w-5 h-5" /> {s.isDone ? t('Bajarildi') : t('Bajardim')}
                  </button>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div className="flex items-center justify-between bg-slate-950/50 rounded-xl p-1">
                    <button onClick={() => updateWeight(idx, -step)} aria-label={t('Vaznni kamaytirish')} className="w-10 h-10 rounded-lg bg-white/10 text-lg font-bold text-white active:scale-90">−</button>
                    <span className="text-sm font-black text-white text-center">{weightLabel(s.weight)}</span>
                    <button onClick={() => updateWeight(idx, step)} aria-label={t('Vaznni oshirish')} className="w-10 h-10 rounded-lg bg-white/10 text-lg font-bold text-white active:scale-90">+</button>
                  </div>
                  <div className="flex items-center justify-between bg-slate-950/50 rounded-xl p-1">
                    <button onClick={() => updateReps(idx, -1)} aria-label={t('Kamroq marta')} className="w-10 h-10 rounded-lg bg-white/10 text-lg font-bold text-white active:scale-90">−</button>
                    <span className="text-sm font-black text-white">{s.reps} {t('marta')}</span>
                    <button onClick={() => updateReps(idx, 1)} aria-label={t('Ko‘proq marta')} className="w-10 h-10 rounded-lg bg-white/10 text-lg font-bold text-white active:scale-90">+</button>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {currentDone && activeExIndex < exercises.length - 1 && (
            <button onClick={goNext} className="w-full min-h-[52px] rounded-2xl bg-lime-400 text-slate-950 font-black flex items-center justify-center gap-2 active:scale-[0.98]">
              {t('Keyingi mashq')}: {exercises[activeExIndex + 1].name} →
            </button>
          )}

          <button
            onClick={() => { triggerHaptic('medium'); unlockCoachAudio(); setLiveOpen(true); }}
            className="w-full min-h-[56px] rounded-2xl bg-gradient-to-r from-sky-500 to-indigo-500 text-white font-black flex items-center justify-center gap-2 active:scale-[0.98] shadow-[0_8px_24px_rgba(56,189,248,0.25)]"
          >
            <Camera className="w-5 h-5" /> {t('Jonli kamera: texnikani real vaqtda tekshirish')}
          </button>
          {liveOpen && (
            <LiveCoach
              exerciseId={currentExercise.id}
              exerciseName={currentExercise.name}
              targetReps={currentExercise.repsRange}
              onClose={() => setLiveOpen(false)}
              onSave={saveLiveSet}
            />
          )}
          <FormCheck exerciseId={currentExercise.id} />

          {program?.finisher && <p className="text-xs text-slate-400">🏁 {t('Oxirida:')} {t(program.finisher)}</p>}

          {finishedMsg ? (
            <div className="flex items-center gap-2 p-3 rounded-2xl bg-lime-400/10 border border-lime-400/50 text-lime-300 text-sm font-bold">
              <Trophy className="w-5 h-5" /> {finishedMsg}
            </div>
          ) : (
            <button
              onClick={() => finishWorkout()}
              disabled={!anySetDone || finishing}
              className={`w-full min-h-[54px] rounded-2xl font-black transition active:scale-[0.98] disabled:opacity-40 ${currentDone && activeExIndex < exercises.length - 1 ? 'bg-white/10 text-white' : 'bg-lime-400 text-slate-950'}`}
            >
              {t("Mashg'ulotni yakunlash")}
            </button>
          )}
          {completeError && <p className="text-xs text-rose-400 text-center">{completeError}</p>}
          {!finishedMsg && (
            <button
              onClick={finishAll}
              disabled={finishing}
              className="w-full min-h-[52px] rounded-2xl bg-white/[0.06] border border-lime-400/40 text-lime-300 font-black active:scale-[0.98] disabled:opacity-40"
            >
              {t('✅ Hammasini bajardim — bir bosishda yakunlash')}
            </button>
          )}
          {!finishedMsg && !anySetDone && <p className="text-xs text-slate-500 text-center">{t("Yoki har setni ✓ bilan belgilab, so'ng yakunlang")}</p>}
          <button onClick={openStrength} className="w-full text-xs text-slate-500 underline underline-offset-4 min-h-[36px]">
            {t('Vaznlar mos emasmi? Tajriba va rekordlarni o‘zgartirish')}
          </button>
        </div>
      </div>
    </div>
  );
}
