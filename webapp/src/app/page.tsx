'use client';

import React, { useState, useEffect } from 'react';
import { Flame, Dumbbell, Utensils, Award, Zap, RefreshCw } from 'lucide-react';
import { MuscleHeatmapCard } from '@/components/MuscleHeatmapSVG';
import { ModeSelector, DifficultyMode } from '@/components/ModeSelector';

export default function Dashboard() {
  const [mode, setMode] = useState<DifficultyMode>('middle');
  const [streak, setStreak] = useState(14);
  const [heroMatch, setHeroMatch] = useState(44);
  const [selectedMuscle, setSelectedMuscle] = useState<string | null>(null);

  // Namuna Heatmap ma'lumotlari
  const [heatmapData, setHeatmapData] = useState<Record<string, any>>({
    upper_chest: { recovery_pct: 100, status_color: 'green', hours_until_fresh: 0 },
    chest: { recovery_pct: 40, status_color: 'red', hours_until_fresh: 18 },
    lats: { recovery_pct: 95, status_color: 'green', hours_until_fresh: 0 },
    side_delts: { recovery_pct: 65, status_color: 'yellow', hours_until_fresh: 8 },
    biceps: { recovery_pct: 100, status_color: 'green', hours_until_fresh: 0 },
    triceps: { recovery_pct: 45, status_color: 'yellow', hours_until_fresh: 12 },
    abs: { recovery_pct: 100, status_color: 'green', hours_until_fresh: 0 },
    quads: { recovery_pct: 100, status_color: 'green', hours_until_fresh: 0 },
    lower_back: { recovery_pct: 85, status_color: 'green', hours_until_fresh: 0 }
  });

  // Haptic Feedback Telegram WebApp
  const triggerHaptic = () => {
    if (typeof window !== 'undefined' && (window as any).Telegram?.WebApp?.HapticFeedback) {
      (window as any).Telegram.WebApp.HapticFeedback.impactOccurred('medium');
    }
  };

  const handleModeChange = (newMode: DifficultyMode) => {
    triggerHaptic();
    setMode(newMode);
  };

  return (
    <div className="space-y-4">
      {/* 1. Header & Hero Bar */}
      <div className="flex items-center justify-between bg-slate-900/90 border border-slate-800 p-3.5 rounded-2xl backdrop-blur-md">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-400 p-0.5 flex items-center justify-center font-black text-lg text-white shadow-lg shadow-emerald-500/20">
            TOJI
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <h2 className="font-bold text-sm text-white">Toji Fushiguro</h2>
              <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400 font-semibold border border-emerald-500/30">
                {heroMatch}% Match
              </span>
            </div>
            <p className="text-xs text-slate-400">Titan Standarti • V-Taper</p>
          </div>
        </div>

        {/* Duolingo Daily Streak */}
        <div className="flex items-center gap-1.5 bg-amber-500/10 border border-amber-500/30 px-3 py-1.5 rounded-xl text-amber-400">
          <Flame className="w-5 h-5 fill-amber-500 animate-pulse" />
          <span className="font-extrabold text-sm">{streak} kun</span>
        </div>
      </div>

      {/* 2. Kunlik KBJU Halqasi (Macro Rings) */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-2xl">
        <div className="flex justify-between items-center mb-3">
          <span className="text-xs font-semibold uppercase text-slate-400 tracking-wider">Bugungi Kaloriya & Oqsil</span>
          <span className="text-xs font-bold text-emerald-400">1,850 / 2,400 kkal</span>
        </div>

        {/* Progress Bar */}
        <div className="w-full bg-slate-800 h-2.5 rounded-full overflow-hidden mb-3">
          <div className="bg-gradient-to-r from-emerald-500 to-teal-400 h-full rounded-full transition-all duration-500" style={{ width: '77%' }}></div>
        </div>

        <div className="grid grid-cols-3 gap-2 text-center text-xs">
          <div className="bg-slate-800/60 p-2 rounded-xl border border-slate-700/50">
            <span className="text-[10px] text-slate-400 block mb-0.5">🥩 Oqsil (Protein)</span>
            <span className="font-bold text-emerald-300">145g / 170g</span>
          </div>
          <div className="bg-slate-800/60 p-2 rounded-xl border border-slate-700/50">
            <span className="text-[10px] text-slate-400 block mb-0.5">🍞 Uglevod (Carbs)</span>
            <span className="font-bold text-sky-300">190g / 230g</span>
          </div>
          <div className="bg-slate-800/60 p-2 rounded-xl border border-slate-700/50">
            <span className="text-[10px] text-slate-400 block mb-0.5">🥑 Yog' (Fats)</span>
            <span className="font-bold text-yellow-300">55g / 70g</span>
          </div>
        </div>
      </div>

      {/* 3. 2-Tier Difficulty Mode Selector (Easy 6 -> Survival 10) */}
      <ModeSelector selectedMode={mode} onSelect={handleModeChange} />

      {/* 4. Mushaklar Tiklanish Xaritasi (Heatmap) */}
      <MuscleHeatmapCard
        heatmapData={heatmapData}
        onSelectMuscle={(m) => setSelectedMuscle(m)}
      />

      {/* 5. Bugungi Bosh Baza Mashqi Kartochkasi */}
      <div className="bg-gradient-to-b from-slate-900 to-slate-950 border border-slate-800 p-4 rounded-2xl relative overflow-hidden">
        <div className="flex justify-between items-start mb-2">
          <div>
            <span className="text-[10px] uppercase font-bold text-emerald-400 tracking-wider block">
              1-Asosiy Mashq (Baza)
            </span>
            <h3 className="font-bold text-base text-white">Gantel bilan qiya skameykada jim</h3>
          </div>
          <button
            onClick={() => triggerHaptic()}
            className="flex items-center gap-1 text-[10px] bg-slate-800 hover:bg-slate-700 text-slate-300 px-2 py-1 rounded-lg border border-slate-700 transition"
          >
            <RefreshCw className="w-3 h-3 text-emerald-400" />
            <span>1-Tap Band</span>
          </button>
        </div>

        {/* Razminka Setlari */}
        <div className="bg-slate-800/40 border border-slate-700/40 rounded-xl p-2.5 my-2.5 space-y-1">
          <span className="text-[10px] font-bold text-amber-400 uppercase tracking-wide block">
            🔥 Razminka (Warm-up Sets):
          </span>
          <div className="text-[11px] text-slate-300 flex justify-between">
            <span>• W1: Bo'sh grif (20 kg)</span>
            <span className="text-slate-400">15 rep (Bo'g'im qizdirish)</span>
          </div>
          <div className="text-[11px] text-slate-300 flex justify-between">
            <span>• W2: 45 kg (55% vazn)</span>
            <span className="text-slate-400">8 rep (Nazorat)</span>
          </div>
          <div className="text-[11px] text-slate-300 flex justify-between">
            <span>• W3: 65 kg (80% vazn)</span>
            <span className="text-slate-400">3 rep (Asab tayyorlash)</span>
          </div>
        </div>

        {/* Ishchi Set Maqsadi */}
        <div className="flex items-center justify-between text-xs pt-1">
          <span className="text-slate-400">🎯 Ishchi Setlar: <strong className="text-white">4 x 8-12</strong></span>
          <span className="text-slate-400">⏱ Dam: <strong className="text-emerald-400">90 sek</strong></span>
          <span className="text-slate-400">RPE: <strong className="text-yellow-400">8.5</strong></span>
        </div>

        {/* Boshlash Tugmasi */}
        <button
          onClick={() => triggerHaptic()}
          className="w-full mt-3.5 py-3 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-600 hover:to-teal-600 text-slate-950 font-bold text-sm tracking-wide shadow-lg shadow-emerald-500/25 active:scale-[0.98] transition flex items-center justify-center gap-2"
        >
          <Zap className="w-4 h-4 fill-slate-950" />
          <span>Mashg'ulotni Boshlash ({mode === 'easy' ? '6 ta' : mode === 'middle' ? '7 ta' : mode === 'hard' ? '8 ta' : '10 ta'} mashq)</span>
        </button>
      </div>

      {/* 6. Pastki Bottom Navigation Bar */}
      <nav className="fixed bottom-0 left-0 right-0 max-w-md mx-auto bg-slate-950/95 border-t border-slate-800 p-2.5 backdrop-blur-lg flex justify-around items-center z-50">
        <button className="flex flex-col items-center gap-1 text-emerald-400">
          <Dumbbell className="w-5 h-5" />
          <span className="text-[10px] font-semibold">Zal Rejimi</span>
        </button>
        <button className="flex flex-col items-center gap-1 text-slate-400 hover:text-slate-200">
          <Utensils className="w-5 h-5" />
          <span className="text-[10px] font-semibold">Oshxona</span>
        </button>
        <button className="flex flex-col items-center gap-1 text-slate-400 hover:text-slate-200">
          <Award className="w-5 h-5" />
          <span className="text-[10px] font-semibold">Arena (1v1)</span>
        </button>
      </nav>
    </div>
  );
}
