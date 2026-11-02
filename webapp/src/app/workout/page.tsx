'use client';

import React, { useState, useEffect } from 'react';
import { 
  Play, CheckCircle2, RotateCcw, RefreshCw, ChevronDown, 
  ChevronUp, Zap, Clock, Dumbbell, AlertTriangle, Trophy
} from 'lucide-react';
import { triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { ModeSelector, DifficultyMode } from '@/components/ModeSelector';

interface WorkoutSet {
  id: number;
  weight: number;
  reps: number;
  rpe: number;
  isDone: boolean;
  isWarmup?: boolean;
  note?: string;
}

export default function WorkoutPage() {
  const [mode, setMode] = useState<DifficultyMode>('middle');
  const [activeExIndex, setActiveExIndex] = useState(0);
  const [timerSeconds, setTimerSeconds] = useState<number | null>(null);
  const [isTimerRunning, setIsTimerRunning] = useState(false);

  // Namuna mashqlar ro'yxati (Titan Middle = 7 ta mashq)
  const [exercises, setExercises] = useState([
    {
      id: 'incline_db_press',
      name: 'Gantel bilan qiya skameykada jim',
      muscle: 'Upper Chest (Yuqori Ko\'krak)',
      equipment: 'dumbbell',
      cues: [
        '1. Skameyka burchagi 30 gradus (yelkaga tushmasin).',
        '2. Kuraklarni skameykaga qisib, ko\'krakni baland tut.',
        '3. Tushirishda 2 soniya ushlab, to\'liq cho\'z.'
      ],
      warmups: [
        { id: 101, weight: 20, reps: 15, isDone: true, isWarmup: true, note: 'Bo\'sh grif' },
        { id: 102, weight: 45, reps: 8, isDone: false, isWarmup: true, note: '55% nazorat' },
        { id: 103, weight: 65, reps: 3, isDone: false, isWarmup: true, note: '80% asab tizimi' },
      ],
      workingSets: [
        { id: 1, weight: 80, reps: 10, rpe: 8.5, isDone: false },
        { id: 2, weight: 80, reps: 9, rpe: 8.5, isDone: false },
        { id: 3, weight: 82.5, reps: 8, rpe: 9.0, isDone: false },
        { id: 4, weight: 82.5, reps: 8, rpe: 9.5, isDone: false },
      ]
    },
    {
      id: 'weighted_pull_up',
      name: 'Turnikda og\'irlik bilan tortinish',
      muscle: 'Lats (Qanotlar)',
      equipment: 'bodyweight',
      cues: [
        '1. Iyak turnikdan to\'liq oshsin.',
        '2. Tirsaklarni belga tortgandek harakat qil.',
        '3. Pastda to\'liq dead-hang qilib qanotni cho\'z.'
      ],
      warmups: [
        { id: 201, weight: 0, reps: 8, isDone: false, isWarmup: true, note: 'O\'z vazning' }
      ],
      workingSets: [
        { id: 1, weight: 15, reps: 8, rpe: 8.5, isDone: false },
        { id: 2, weight: 15, reps: 8, rpe: 9.0, isDone: false },
        { id: 3, weight: 20, reps: 6, rpe: 9.5, isDone: false },
        { id: 4, weight: 20, reps: 6, rpe: 10.0, isDone: false },
      ]
    },
    {
      id: 'db_lateral_raise',
      name: 'Gantellarni yonga ko\'tarish (3D Yelka)',
      muscle: 'Side Delts (O\'rta yelka)',
      equipment: 'dumbbell',
      cues: [
        '1. Tirsaklarni bilakdan baland tut.',
        '2. Tepada 1 soniya to\'xtatib ushla.',
        '3. Kichikroq vazn, toza mushak kuchi.'
      ],
      warmups: [],
      workingSets: [
        { id: 1, weight: 12.5, reps: 15, rpe: 8.0, isDone: false },
        { id: 2, weight: 12.5, reps: 12, rpe: 8.5, isDone: false },
        { id: 3, weight: 15, reps: 10, rpe: 9.0, isDone: false },
        { id: 4, weight: 15, reps: 10, rpe: 10.0, isDone: false },
      ]
    }
  ]);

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
        startRestTimer(mode === 'survival' ? 45 : mode === 'hard' ? 120 : 90);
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

  return (
    <div className="space-y-4">
      {/* 1. Header & Rejim Tanlagich */}
      <div className="flex items-center justify-between">
        <div>
          <span className="text-xs uppercase tracking-wider font-bold text-emerald-400">
            Zal Sessiyasi • Jonli Rejim
          </span>
          <h1 className="text-xl font-extrabold text-white">Toji Protocol</h1>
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

      <ModeSelector selectedMode={mode} onSelect={(m) => setMode(m)} />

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

      {/* 3. Mashq Kartochkasi & Video Mock */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden shadow-xl">
        <div className="h-44 bg-slate-950 flex flex-col items-center justify-center relative p-4 text-center border-b border-slate-800/80">
          <Dumbbell className="w-12 h-12 text-emerald-500/40 mb-2 animate-bounce" />
          <span className="text-xs font-bold text-slate-400 uppercase tracking-widest">
            3D / WebM Anatomik Animatsiya
          </span>
          <span className="text-[11px] text-emerald-400 font-semibold mt-1">
            Fokus: {currentExercise.muscle}
          </span>

          {/* 1-Tap Equipment Swap */}
          <button
            onClick={() => {
              triggerHaptic('medium');
              alert("Trenajor band: Avtomatik Gantel bilan jimga (har qo'lga 32.5 kg) almashtirildi!");
            }}
            className="absolute top-3 right-3 bg-slate-800/90 hover:bg-slate-700 border border-slate-700 text-xs px-2.5 py-1.5 rounded-lg text-slate-300 flex items-center gap-1.5 shadow-md active:scale-95 transition"
          >
            <RefreshCw className="w-3.5 h-3.5 text-emerald-400" />
            <span>Trenajor Band</span>
          </button>
        </div>

        <div className="p-4 space-y-4">
          <div>
            <h2 className="text-base font-bold text-white">{currentExercise.name}</h2>
            <div className="bg-slate-800/50 rounded-xl p-2.5 mt-2 space-y-1 text-[11px] text-slate-300">
              <span className="text-amber-400 font-bold block mb-0.5">3 Ta Oltin Qoida:</span>
              {currentExercise.cues.map((c, i) => (
                <p key={i}>{c}</p>
              ))}
            </div>
          </div>

          {/* Razminka Setlari */}
          {currentExercise.warmups.length > 0 && (
            <div className="space-y-1.5">
              <span className="text-[11px] font-bold text-amber-400 uppercase tracking-wide">
                🔥 Razminka (Warm-up Sets)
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
                  <span className="text-xs font-semibold">W{idx + 1}: {w.weight} kg x {w.reps} ({w.note})</span>
                  <CheckCircle2 className={`w-5 h-5 ${w.isDone ? 'text-amber-400 fill-amber-400/20' : 'text-slate-600'}`} />
                </div>
              ))}
            </div>
          )}

          {/* Asosiy Ishchi Setlar */}
          <div className="space-y-2">
            <div className="flex justify-between items-center">
              <span className="text-[11px] font-bold text-emerald-400 uppercase tracking-wide">
                ⚔️ Ishchi Setlar (Working Sets)
              </span>
              <span className="text-[10px] text-slate-400">RPE 8.5–9.5</span>
            </div>

            {currentExercise.workingSets.map((s, idx) => (
              <div
                key={s.id}
                className={`p-3 rounded-xl border transition-all ${
                  s.isDone
                    ? 'bg-emerald-950/30 border-emerald-500/50 shadow-[0_0_15px_rgba(16,185,129,0.15)]'
                    : 'bg-slate-800/70 border-slate-700'
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <span className="w-6 h-6 rounded-full bg-slate-700 text-xs font-bold flex items-center justify-center text-slate-300">
                      {idx + 1}
                    </span>

                    {/* Vazn boshqaruvi */}
                    <div className="flex items-center gap-1.5">
                      <button
                        onClick={() => updateWeight(idx, -2.5)}
                        className="w-7 h-7 rounded-lg bg-slate-700 hover:bg-slate-600 text-sm font-bold text-slate-200 active:scale-95"
                      >
                        -
                      </button>
                      <span className="font-extrabold text-sm text-white w-14 text-center">
                        {s.weight} <span className="text-[10px] font-normal text-slate-400">kg</span>
                      </span>
                      <button
                        onClick={() => updateWeight(idx, 2.5)}
                        className="w-7 h-7 rounded-lg bg-slate-700 hover:bg-slate-600 text-sm font-bold text-slate-200 active:scale-95"
                      >
                        +
                      </button>
                    </div>

                    {/* Qaytarishlar (Reps) */}
                    <div className="flex items-center gap-1.5">
                      <button
                        onClick={() => updateReps(idx, -1)}
                        className="w-7 h-7 rounded-lg bg-slate-700 hover:bg-slate-600 text-sm font-bold text-slate-200 active:scale-95"
                      >
                        -
                      </button>
                      <span className="font-extrabold text-sm text-white w-10 text-center">
                        {s.reps} <span className="text-[10px] font-normal text-slate-400">rep</span>
                      </span>
                      <button
                        onClick={() => updateReps(idx, 1)}
                        className="w-7 h-7 rounded-lg bg-slate-700 hover:bg-slate-600 text-sm font-bold text-slate-200 active:scale-95"
                      >
                        +
                      </button>
                    </div>
                  </div>

                  {/* Set Bajarildi Checkbox */}
                  <button
                    onClick={() => toggleSetDone(idx)}
                    className={`p-2 rounded-xl transition active:scale-95 ${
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
              ⏱ 60s Dam
            </button>
            <button
              onClick={() => startRestTimer(90)}
              className="flex-1 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-300 border border-slate-700 transition"
            >
              ⏱ 90s Dam
            </button>
            <button
              onClick={() => startRestTimer(150)}
              className="flex-1 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-300 border border-slate-700 transition"
            >
              ⏱ 150s (Og'ir)
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
