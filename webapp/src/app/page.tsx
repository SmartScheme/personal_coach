'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { Flame, Dumbbell, Utensils, Award, Zap, RefreshCw } from 'lucide-react';
import { MuscleHeatmapCard } from '@/components/MuscleHeatmapSVG';
import { ModeSelector, DifficultyMode } from '@/components/ModeSelector';
import { api, apiPost } from '@/lib/api';
import { ErrorCard } from '@/components/ErrorCard';
import { PhysiquePicker, PhysiqueOption } from '@/components/PhysiquePicker';
import { InspirationCard } from '@/components/InspirationCard';
import { AvatarCard, AvatarState } from '@/components/AvatarCard';
import { useI18n } from '@/lib/i18n';

export default function Dashboard() {
  const { t, lang } = useI18n();
  const [mode, setMode] = useState<DifficultyMode>('middle');
  const [streak, setStreak] = useState(0);
  const [heroMatch, setHeroMatch] = useState(0);
  const [heroName, setHeroName] = useState('Peak Coach');
  const [scan, setScan] = useState<any>(null);
  const [avatar, setAvatar] = useState<AvatarState | null>(null);
  const [change, setChange] = useState<any>(null);
  const [tier, setTier] = useState('');
  const [pickOptions, setPickOptions] = useState<PhysiqueOption[] | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [nut, setNut] = useState<any>(null);
  const [plan, setPlan] = useState<any>(null);
  const [planError, setPlanError] = useState<unknown>(null);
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

  // Haqiqiy profil va heatmap (backend); xato bo'lsa neytral boshlang'ich qiymatlar qoladi
  useEffect(() => {
    Promise.all([api('/users/profile'), api('/workouts/heatmap')])
      .then(([profile, hm]) => {
        setStreak(profile.user.streak_days);
        setHeroMatch(profile.archetype.match_pct);
        if (profile.archetype.name) setHeroName(profile.archetype.name);
        if (!profile.archetype.id) api('/users/archetypes').then((a) => setPickOptions(a.archetypes)).catch(() => {});
        setHeatmapData(hm.heatmap);
        setScan(profile.last_scan);
        setAvatar(profile.avatar);
        setChange(profile.transformation);
        setTier(profile.user.athlete_tier);
      })
      .catch(setError);
  }, []);

  useEffect(() => {
    api('/nutrition/today').then(setNut).catch(() => {});
  }, []);

  // Tanlangan rejim bo'yicha bugungi birinchi (baza) mashq
  useEffect(() => {
    let cancelled = false;
    setPlan(null);
    setPlanError(null);
    api(`/workouts/today?mode=${mode}`)
      .then((d) => !cancelled && setPlan(d))
      .catch((e) => !cancelled && setPlanError(e));
    return () => {
      cancelled = true;
    };
  }, [mode]);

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

  if (error) return <ErrorCard error={error} onRetry={() => location.reload()} />;

  const pickPhysique = async (id: string) => {
    triggerHaptic();
    try {
      await apiPost(`/users/update-settings?archetype_id=${id}`);
      const chosen = pickOptions?.find((o) => o.id === id);
      if (chosen) setHeroName(chosen.name);
      setPickOptions(null);
      setHeroMatch(0);
    } catch (e) {
      console.error('pick failed', e);
    }
  };

  return (
    <div className="space-y-4">
      {pickOptions && (
        <div className="bg-slate-900 border border-emerald-500/40 rounded-2xl p-4 space-y-3">
          <div>
            <h2 className="font-extrabold text-white text-base">{t('Maqsad tana turini tanlang')}</h2>
            <p className="text-xs text-slate-400">{t("Mashg'ulot va ovqat rejasi shunga moslashadi. Keyin profilda o'zgartirish mumkin.")}</p>
          </div>
          <PhysiquePicker items={pickOptions} selected={null} onSelect={pickPhysique} />
          <InspirationCard onDone={(r) => { const c = pickOptions?.find((o) => o.id === r.archetype_id); if (c) setHeroName(c.name); setPickOptions(null); setHeroMatch(0); }} />
        </div>
      )}
      {/* 1. Header & Hero Bar */}
      <div className="flex items-center justify-between bg-slate-900/90 border border-slate-800 p-3.5 rounded-2xl backdrop-blur-md">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-400 p-0.5 flex items-center justify-center font-black text-lg text-white shadow-lg shadow-emerald-500/20">
            {heroName.slice(0, 4).toUpperCase()}
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <h2 className="font-bold text-sm text-white">{heroName}</h2>
              <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400 font-semibold border border-emerald-500/30">
                {heroMatch}{t("% Match")}
              </span>
            </div>
            <p className="text-xs text-slate-400 capitalize">{tier || '—'} {t("darajasi")}</p>
          </div>
        </div>

        {/* Duolingo Daily Streak */}
        <div className="flex items-center gap-1.5 bg-amber-500/10 border border-amber-500/30 px-3 py-1.5 rounded-xl text-amber-400">
          <Flame className="w-5 h-5 fill-amber-500 animate-pulse" />
          <span className="font-extrabold text-sm">{streak} {t("kun")}</span>
        </div>
      </div>

      {avatar && <AvatarCard avatar={avatar} />}

      {change && (
        <div className="bg-slate-900 border border-emerald-500/30 rounded-2xl p-4 text-xs text-slate-300 space-y-1">
          <span className="text-[10px] uppercase font-bold text-emerald-400 tracking-wider block">{change.days} {t("kunlik o'zgarish")}</span>
          <p>{t("Yog' (BF%):")} <strong className="text-white">{change.bf_first} → {change.bf_last}</strong> ({change.bf_change > 0 ? '+' : ''}{change.bf_change})</p>
          <p>{t("Maqsad tanaga moslik:")} <strong className="text-white">{change.match_first}% → {change.match_last}%</strong> ({change.match_change > 0 ? '+' : ''}{change.match_change})</p>
        </div>
      )}

      {/* 2. Kunlik KBJU Halqasi (Macro Rings) */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-2xl">
        <div className="flex justify-between items-center mb-3">
          <span className="text-xs font-semibold uppercase text-slate-400 tracking-wider">{t("Bugungi Kaloriya & Oqsil")}</span>
          <span className="text-xs font-bold text-emerald-400">{nut ? `${nut.totals.kcal} / ${nut.targets.kcal}` : '—'} {t("kkal")}</span>
        </div>

        {/* Progress Bar */}
        <div className="w-full bg-slate-800 h-2.5 rounded-full overflow-hidden mb-3">
          <div className="bg-gradient-to-r from-emerald-500 to-teal-400 h-full rounded-full transition-all duration-500" style={{ width: `${nut ? Math.min(100, Math.round((nut.totals.kcal / nut.targets.kcal) * 100)) : 0}%` }}></div>
        </div>

        <div className="grid grid-cols-3 gap-2 text-center text-xs">
          <div className="bg-slate-800/60 p-2 rounded-xl border border-slate-700/50">
            <span className="text-[10px] text-slate-400 block mb-0.5">{t("🥩 Oqsil (Protein)")}</span>
            <span className="font-bold text-emerald-300">{nut?.totals.protein_g ?? 0}{t("g /")} {nut?.targets.protein_g ?? 0}{t("g")}</span>
          </div>
          <div className="bg-slate-800/60 p-2 rounded-xl border border-slate-700/50">
            <span className="text-[10px] text-slate-400 block mb-0.5">{t("🍞 Uglevod (Carbs)")}</span>
            <span className="font-bold text-sky-300">{nut?.totals.carbs_g ?? 0}{t("g /")} {nut?.targets.carbs_g ?? 0}{t("g")}</span>
          </div>
          <div className="bg-slate-800/60 p-2 rounded-xl border border-slate-700/50">
            <span className="text-[10px] text-slate-400 block mb-0.5">{t("🥑 Yog' (Fats)")}</span>
            <span className="font-bold text-yellow-300">{nut?.totals.fats_g ?? 0}{t("g /")} {nut?.targets.fats_g ?? 0}{t("g")}</span>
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

      {/* 5. Tana skaneri (oxirgi Body Scan) */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-2xl space-y-2">
        <span className="text-[10px] uppercase font-bold text-emerald-400 tracking-wider block">{t("AI Body Scan")}</span>
        {scan ? (
          <div className="text-xs text-slate-300 space-y-1">
            <p>
              {t("Yog':")} <strong className="text-white">{scan.estimated_bf_min}–{scan.estimated_bf_max}%</strong> • {scan.somatotype}
            </p>
            {scan.lagging_muscles.length > 0 && <p>{t("Orqada qolgan mushaklar:")} <strong className="text-amber-300">{scan.lagging_muscles.join(', ')}</strong></p>}
            {scan.posture_issues.length > 0 && <p>{t("Qomat:")} {scan.posture_issues.join(', ')}</p>}
          </div>
        ) : (
          <p className="text-xs text-slate-400">
            {t("Hali skan yo'q. Botga oyna oldidagi bitta rasmingizni yuboring — AI yog' foizi, orqada qolgan mushaklar va qahramonga moslikni aytadi. Rasm serverda saqlanmaydi.")}
          </p>
        )}
      </div>

      {/* 6. Bugungi baza mashq (haqiqiy reja) */}
      {planError ? (
        <ErrorCard error={planError} />
      ) : !plan ? (
        <p className="text-center text-xs text-slate-500 py-4">{t("Reja tayyorlanmoqda…")}</p>
      ) : (
        <div className="bg-gradient-to-b from-slate-900 to-slate-950 border border-slate-800 p-4 rounded-2xl">
          <span className="text-[10px] uppercase font-bold text-emerald-400 tracking-wider block">{t("1-Asosiy Mashq (Baza)")}</span>
          <h3 className="font-bold text-base text-white">{plan.exercises[0]?.exercise_name}</h3>

          {plan.exercises[0]?.warmup_sets.length > 0 && (
            <div className="bg-slate-800/40 border border-slate-700/40 rounded-xl p-2.5 my-2.5 space-y-1">
              <span className="text-[10px] font-bold text-amber-400 uppercase tracking-wide block">{t("🔥 Razminka:")}</span>
              {plan.exercises[0].warmup_sets.map((w: any) => (
                <div key={w.set_num} className="text-[11px] text-slate-300 flex justify-between">
                  <span>• {w.set_num}: {w.weight} {t("kg x")} {w.reps}</span>
                  <span className="text-slate-400">{(w[`note_${lang}`] ?? w.note_uz).split(' — ')[0]}</span>
                </div>
              ))}
            </div>
          )}

          <div className="flex items-center justify-between text-xs pt-1">
            <span className="text-slate-400">🎯 <strong className="text-white">{plan.exercises[0]?.working_sets_count} {t("x")} {plan.exercises[0]?.reps_range}</strong></span>
            <span className="text-slate-400">⏱ <strong className="text-emerald-400">{plan.rest_seconds} {t("sek")}</strong></span>
            <span className="text-slate-400">{t("RPE")} <strong className="text-yellow-400">{plan.target_rpe}</strong></span>
          </div>

          <Link
            href="/workout"
            onClick={() => triggerHaptic()}
            className="w-full mt-3.5 py-3 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 text-slate-950 font-bold text-sm tracking-wide shadow-lg shadow-emerald-500/25 active:scale-[0.98] transition flex items-center justify-center gap-2"
          >
            <Zap className="w-4 h-4 fill-slate-950" />
            <span>{t("Mashg'ulotni Boshlash (")}{plan.total_exercises} {t("ta mashq)")}</span>
          </Link>
        </div>
      )}
    </div>
  );
}
