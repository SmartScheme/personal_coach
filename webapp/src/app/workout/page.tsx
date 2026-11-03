'use client';

import React, { useState, useEffect } from 'react';
import { 
  Play, CheckCircle2, RotateCcw, RefreshCw, ChevronDown, 
  ChevronUp, Zap, Clock, Dumbbell, AlertTriangle, Trophy
} from 'lucide-react';
import { triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import Link from 'next/link';
import { ModeSelector, DifficultyMode } from '@/components/ModeSelector';
import { api, apiPost, ApiError } from '@/lib/api';
import { ErrorCard } from '@/components/ErrorCard';
import { muscleLabel } from '@/lib/muscles';
import { ExerciseMedia } from '@/components/ExerciseMedia';
import { useI18n } from '@/lib/i18n';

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
});

export default function WorkoutPage() {
  const { t, lang } = useI18n();
  const [mode, setMode] = useState<DifficultyMode>('middle');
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
  const [program, setProgram] = useState<{ style: string; day: string; finisher: string | null; daily_steps: number | null } | null>(null);

  // Bugungi reja backenddan; rejim o'zgarsa qayta yuklanadi
  useEffect(() => {
    let cancelled = false;
    setLoadState('loading');
    setActiveExIndex(0);
    setFinishedMsg(null);
    setCompleteError(null);
    api(`/workouts/today?mode=${mode}`)
      .then((data) => {
        if (cancelled) return;
        setExercises(data.exercises.map(toExercise));
        setRestSeconds(data.rest_seconds);
        setTargetRpe(data.target_rpe);
        setProgram(data.program ?? null);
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
  }, [mode, reloadKey]);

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
        startRestTimer(restSeconds);
      }
    }
    setExercises(updated);
  };

  const updateWeight = (setIndex: number, delta: number) => {
    triggerHaptic('light');
    const updated = [...exercises];
    const currentSet = updated[activeExIndex].workingSets[setIndex];
    currentSet.weight = Math.max(0, currentSet.weight + delta);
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

  const changeMode = (m: DifficultyMode) => {
    if (m === mode) return;
    if (anySetDone && !finishedMsg && !window.confirm(t("Joriy mashg'ulot natijalari yo'qoladi. Rejimni almashtiraymi?"))) return;
    setMode(m);
  };

  const finishWorkout = async () => {
    if (finishing) return; // ikki marta bosishdan himoya
    setFinishing(true);
    setCompleteError(null);
    triggerHaptic('heavy');
    try {
      const res = await apiPost('/workouts/complete', {
        mode,
        exercises: exercises.map((e) => ({
          exercise_id: e.id,
          warmup_sets: e.warmups.filter((w) => w.isDone).map(({ weight, reps }) => ({ weight, reps })),
          working_sets: e.workingSets.map((s) => ({ weight: s.weight, reps: s.reps, rpe: s.rpe, done: s.isDone })),
        })),
      });
      triggerNotificationFeedback('success');
      setFinishedMsg(t('+{xp} XP • 🔥 {days}-kunlik olov', { xp: res.xp_gained, days: res.streak_info.streak }));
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
          <ErrorCard error={loadError} onRetry={() => setReloadKey((k) => k + 1)} />
        )}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* 1. Header & Rejim Tanlagich */}
      <div className="flex items-center justify-between">
        <div>
          <span className="text-xs uppercase tracking-wider font-bold text-emerald-400">
            {t("Zal Sessiyasi • Jonli Rejim")}
          </span>
          <h1 className="text-xl font-extrabold text-white">{t("Bugungi mashg'ulot")}</h1>
        </div>

        {/* Taymer Pill */}
        {timerSeconds !== null && (
          <div className="bg-emerald-950/80 border border-emerald-500/50 px-3.5 py-1.5 rounded-full flex items-center gap-2 animate-pulse">
            <Clock className="w-4 h-4 text-emerald-400" />
            <span className="font-mono font-bold text-sm text-emerald-300">
              {Math.floor(timerSeconds / 60)}:{(timerSeconds % 60).toString().padStart(2, '0')}
            </span>
          </div>
        )}
      </div>

      <ModeSelector selectedMode={mode} onSelect={changeMode} />

      {program && (
        <div className="bg-slate-900 border border-emerald-500/30 rounded-2xl p-3 space-y-1 text-xs">
          <span className="text-[10px] uppercase font-bold text-emerald-400 tracking-wider block">{t(program.style)}</span>
          <p className="text-white font-bold">
            {t('Bugungi kun:')} {t(program.day)}
          </p>
          {program.finisher && <p className="text-slate-400">🏁 {t(program.finisher)}</p>}
          {program.daily_steps && (
            <p className="text-slate-400">
              👟 {program.daily_steps.toLocaleString()} {t('qadam')}
            </p>
          )}
        </div>
      )}

      {/* 2. Mashqlar Tabs (1 dan N gacha) */}
      <div className="flex gap-2 overflow-x-auto pb-2 scrollbar-none">
        {exercises.map((ex, idx) => (
          <button
            key={ex.id}
            onClick={() => {
              triggerHaptic('light');
              setActiveExIndex(idx);
            }}
            className={`px-3.5 py-2 rounded-xl text-xs font-bold whitespace-nowrap border transition ${
              activeExIndex === idx
                ? 'bg-emerald-500 text-slate-950 border-emerald-400 shadow-md shadow-emerald-500/20'
                : 'bg-slate-900 text-slate-400 border-slate-800 hover:border-slate-700'
            }`}
          >
            #{idx + 1} {ex.name.split(' ')[0]}
          </button>
        ))}
      </div>

      {/* 3. Mashq kartochkasi: harakat kadrlari */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden shadow-xl">
        <div className="h-52 bg-slate-950 flex flex-col items-center justify-center relative p-4 text-center border-b border-slate-800/80 overflow-hidden">
          <ExerciseMedia exerciseId={currentExercise.id} alt={currentExercise.name} />
          <span className="absolute bottom-2 left-2 z-10 text-[11px] text-emerald-300 font-semibold bg-slate-900/85 px-2 py-1 rounded-lg">
            {t("Fokus:")} {muscleLabel(currentExercise.muscle, t)}
          </span>

          {/* 1-Tap Equipment Swap */}
          <button
            onClick={swapEquipment}
            className="absolute top-3 right-3 z-10 bg-slate-800/90 hover:bg-slate-700 border border-slate-700 text-xs px-2.5 py-1.5 rounded-lg text-slate-300 flex items-center gap-1.5 shadow-md active:scale-95 transition"
          >
            <RefreshCw className="w-3.5 h-3.5 text-emerald-400" />
            <span>{t("Trenajor Band")}</span>
          </button>
        </div>

        <div className="p-4 space-y-4">
          <div>
            <h2 className="text-base font-bold text-white">{currentExercise.name}</h2>
            <div className="bg-slate-800/50 rounded-xl p-2.5 mt-2 space-y-1 text-[11px] text-slate-300">
              <span className="text-amber-400 font-bold block mb-0.5">{t("3 Ta Oltin Qoida:")}</span>
              {currentExercise.cues.map((c, i) => (
                <p key={i}>{c}</p>
              ))}
            </div>
          </div>

          {/* Razminka Setlari */}
          {currentExercise.warmups.length > 0 && (
            <div className="space-y-1.5">
              <span className="text-[11px] font-bold text-amber-400 uppercase tracking-wide">
                {t("🔥 Razminka (Warm-up Sets)")}
              </span>
              {currentExercise.warmups.map((w, idx) => (
                <div
                  key={w.id}
                  onClick={() => toggleSetDone(idx, true)}
                  className={`flex items-center justify-between p-2.5 rounded-xl border cursor-pointer transition ${
                    w.isDone
                      ? 'bg-amber-950/20 border-amber-500/40 text-amber-300'
                      : 'bg-slate-800/40 border-slate-700/50 text-slate-300'
                  }`}
                >
                  <span className="text-xs font-semibold">{t("W")}{idx + 1}: {w.weight} {t("kg x")} {w.reps} ({w.notes?.[lang] ?? w.note})</span>
                  <CheckCircle2 className={`w-5 h-5 ${w.isDone ? 'text-amber-400 fill-amber-400/20' : 'text-slate-600'}`} />
                </div>
              ))}
            </div>
          )}

          {/* Asosiy Ishchi Setlar */}
          <div className="space-y-2">
            <div className="flex justify-between items-center">
              <span className="text-[11px] font-bold text-emerald-400 uppercase tracking-wide">
                {t("⚔️ Ishchi Setlar (Working Sets)")}
              </span>
              <span className="text-[10px] text-slate-400">{t("RPE")} {targetRpe}</span>
            </div>

            {currentExercise.workingSets.map((s, idx) => (
              <div
                key={s.id}
                className={`p-2 rounded-xl border transition-all ${
                  s.isDone
                    ? 'bg-emerald-950/30 border-emerald-500/50 shadow-[0_0_15px_rgba(16,185,129,0.15)]'
                    : 'bg-slate-800/70 border-slate-700'
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-1.5">
                    <span className="w-5 h-5 shrink-0 rounded-full bg-slate-700 text-xs font-bold flex items-center justify-center text-slate-300">
                      {idx + 1}
                    </span>

                    {/* Vazn boshqaruvi */}
                    <div className="flex items-center gap-1.5">
                      <button
                        onClick={() => updateWeight(idx, -2.5)}
                        className="w-6 h-6 rounded-lg bg-slate-700 hover:bg-slate-600 text-sm font-bold text-slate-200 active:scale-95"
                      >
                        -
                      </button>
                      <span className="font-extrabold text-sm text-white w-12 text-center">
                        {s.weight} <span className="text-[10px] font-normal text-slate-400">{t("kg")}</span>
                      </span>
                      <button
                        onClick={() => updateWeight(idx, 2.5)}
                        className="w-6 h-6 rounded-lg bg-slate-700 hover:bg-slate-600 text-sm font-bold text-slate-200 active:scale-95"
                      >
                        +
                      </button>
                    </div>

                    {/* Qaytarishlar (Reps) */}
                    <div className="flex items-center gap-1.5">
                      <button
                        onClick={() => updateReps(idx, -1)}
                        className="w-6 h-6 rounded-lg bg-slate-700 hover:bg-slate-600 text-sm font-bold text-slate-200 active:scale-95"
                      >
                        -
                      </button>
                      <span className="font-extrabold text-sm text-white w-9 text-center">
                        {s.reps} <span className="text-[10px] font-normal text-slate-400">{t("rep")}</span>
                      </span>
                      <button
                        onClick={() => updateReps(idx, 1)}
                        className="w-6 h-6 rounded-lg bg-slate-700 hover:bg-slate-600 text-sm font-bold text-slate-200 active:scale-95"
                      >
                        +
                      </button>
                    </div>
                  </div>

                  {/* Set Bajarildi Checkbox */}
                  <button
                    onClick={() => toggleSetDone(idx)}
                    className={`p-1.5 shrink-0 rounded-xl transition active:scale-95 ${
                      s.isDone
                        ? 'bg-emerald-500 text-slate-950 font-bold'
                        : 'bg-slate-700 text-slate-400 hover:text-white'
                    }`}
                  >
                    <CheckCircle2 className="w-5 h-5" />
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* Dam Olish Taymeri Tugmasi */}
          <div className="flex gap-2 pt-2">
            <button
              onClick={() => startRestTimer(60)}
              className="flex-1 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-300 border border-slate-700 transition"
            >
              {t("⏱ 60s Dam")}
            </button>
            <button
              onClick={() => startRestTimer(90)}
              className="flex-1 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-300 border border-slate-700 transition"
            >
              {t("⏱ 90s Dam")}
            </button>
            <button
              onClick={() => startRestTimer(150)}
              className="flex-1 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-300 border border-slate-700 transition"
            >
              {t("⏱ 150s (Og'ir)")}
            </button>
          </div>

          {finishedMsg ? (
            <div className="flex items-center gap-2 p-3 rounded-xl bg-emerald-950/40 border border-emerald-500/50 text-emerald-300 text-sm font-bold">
              <Trophy className="w-5 h-5" /> {finishedMsg}
            </div>
          ) : (
            <button
              onClick={finishWorkout}
              disabled={!anySetDone || finishing}
              className="w-full py-3 rounded-xl bg-emerald-500 text-slate-950 font-extrabold text-sm disabled:opacity-40 active:scale-95 transition"
            >
              {t("Mashg'ulotni yakunlash")}
            </button>
          )}
          {completeError && <p className="text-xs text-rose-400 text-center">{completeError}</p>}
          {!finishedMsg && !anySetDone && (
            <p className="text-[10px] text-slate-500 text-center">{t("Avval kamida bitta setni ✓ bilan belgilang")}</p>
          )}
        </div>
      </div>
    </div>
  );
}
