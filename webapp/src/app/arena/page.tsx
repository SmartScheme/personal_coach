'use client';

import React, { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { Swords, ShieldAlert, Share2, UserPlus, Crown, Sparkles, CheckCircle2 } from 'lucide-react';
import { api, apiPost } from '@/lib/api';
import { getTelegramWebApp, triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { ErrorCard } from '@/components/ErrorCard';
import { useI18n } from '@/lib/i18n';

interface ArenaStatus {
  rank: { rank: string; xp: number; next_rank: string | null; next_rank_xp: number | null };
  current_streak: number;
  invite_link: string;
  active_duel: { my_score: number; opponent_score: number; opponent_name: string; days_left: number } | null;
  boss_fight: { target: number; reward_xp: number; done: boolean };
  best_pr: { exercise: string; weight: number } | null;
}

const shareLink = (url: string, text: string) => {
  const link = `https://t.me/share/url?url=${encodeURIComponent(url)}&text=${encodeURIComponent(text)}`;
  const tg = getTelegramWebApp();
  if (tg?.openTelegramLink) tg.openTelegramLink(link);
  else window.open(link, '_blank');
};

export default function ArenaPage() {
  const { t } = useI18n();
  const [data, setData] = useState<ArenaStatus | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [opponent, setOpponent] = useState('');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    api<ArenaStatus>('/arena/status').then(setData).catch(setError);
  }, []);
  useEffect(load, [load]);

  const createDuel = async () => {
    triggerHaptic('medium');
    setBusy(true);
    setNotice(null);
    try {
      const res = await apiPost(`/arena/duel/create?opponent_username=${encodeURIComponent(opponent.trim())}`);
      if (res.status === 'active') {
        triggerNotificationFeedback('success');
        setOpponent('');
        load();
      } else {
        setNotice(t("Bu foydalanuvchi hali botga kirmagan. Quyidagi havolani unga yuboring — kirgach duel o'zi boshlanadi."));
      }
    } catch (e: any) {
      triggerNotificationFeedback('error');
      setNotice(t(e.message ?? 'Duel ochilmadi'));
    } finally {
      setBusy(false);
    }
  };

  if (error) return <ErrorCard error={error} onRetry={load} />;
  if (!data) return <p className="text-center text-sm text-slate-400 pt-10">{t("Yuklanmoqda…")}</p>;

  const { rank, active_duel: duel, boss_fight: boss, best_pr: pr } = data;
  const progress = rank.next_rank_xp ? Math.min(100, Math.round((rank.xp / rank.next_rank_xp) * 100)) : 100;
  const inviteText = t("Men bilan 30 kunlik gym duelga chiq! Kim ko'proq faol bo'ladi? 🥊");

  return (
    <div className="space-y-4">
      {/* 1. Daraja */}
      <div className="bg-gradient-to-r from-amber-950/40 via-slate-900 to-slate-900 border border-amber-500/30 p-4 rounded-2xl space-y-3">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-amber-500/20 border border-amber-500/40 flex items-center justify-center text-amber-400">
            <Crown className="w-6 h-6" />
          </div>
          <div className="flex-1">
            <h2 className="font-extrabold text-white text-base uppercase">{rank.rank}</h2>
            <p className="text-xs text-slate-400">
              {rank.xp} {t("XP • 🔥")} {data.current_streak} {t("kunlik olov")}
            </p>
          </div>
        </div>
        {rank.next_rank && (
          <div>
            <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
              <div className="h-full bg-amber-400" style={{ width: `${progress}%` }} />
            </div>
            <p className="text-[11px] text-slate-400 mt-1">
              {t("{xp} XP. {next} darajasigacha yana {left} XP. Har mashg'ulot +50 XP.", { xp: rank.xp, next: rank.next_rank, left: rank.next_rank_xp! - rank.xp })}
            </p>
          </div>
        )}
      </div>

      {/* 2. Duel */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Swords className="w-5 h-5 text-emerald-400" />
            <h3 className="font-bold text-sm text-white">{t("1v1 Gym Bro Duel")}</h3>
          </div>
          {duel && (
            <span className="text-[10px] text-amber-400 font-bold bg-amber-500/10 px-2 py-0.5 rounded-full border border-amber-500/20">
              {duel.days_left} {t("kun qoldi")}
            </span>
          )}
        </div>

        <p className="text-[11px] text-slate-400 leading-relaxed">
          {t("Qoida: har kuni mashq yoki ovqat kiritsangiz +1 ball. Kim 30 kunda ko'p ball yig'sa — yutadi.")}
        </p>

        {duel ? (
          <div className="bg-slate-950 border border-slate-800 rounded-xl p-3 flex items-center justify-between">
            <div className="text-center flex-1">
              <span className="text-xs font-bold text-white block">{t("Siz")}</span>
              <span className="text-2xl font-black text-emerald-400">{duel.my_score}</span>
            </div>
            <div className="font-extrabold text-sm text-slate-500 px-3">{t("VS")}</div>
            <div className="text-center flex-1">
              <span className="text-xs font-bold text-slate-300 block">{duel.opponent_name}</span>
              <span className="text-2xl font-black text-rose-400">{duel.opponent_score}</span>
            </div>
          </div>
        ) : (
          <div className="space-y-2">
            <div className="flex gap-2">
              <input
                value={opponent}
                onChange={(e) => setOpponent(e.target.value)}
                placeholder={t("Do'stingiz @username")}
                className="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white outline-none focus:border-emerald-500"
              />
              <button
                onClick={createDuel}
                disabled={busy || opponent.trim().length < 3}
                className="px-3 py-2 bg-emerald-500 text-slate-950 font-bold rounded-xl text-xs disabled:opacity-40 flex items-center gap-1"
              >
                <UserPlus className="w-4 h-4" /> {t("Chaqirish")}
              </button>
            </div>
            {notice && <p className="text-[11px] text-amber-300">{notice}</p>}
            <button
              onClick={() => shareLink(data.invite_link, inviteText)}
              className="w-full py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-xl text-xs font-bold flex items-center justify-center gap-2 active:scale-95 transition"
            >
              <Share2 className="w-4 h-4 text-emerald-400" />
              {t("Havolani do'stga yuborish")}
            </button>
          </div>
        )}
      </div>

      {/* 3. Boss Fight */}
      <div className="bg-gradient-to-br from-purple-950/40 to-slate-900 border border-purple-500/30 rounded-2xl p-4 space-y-3">
        <div className="flex items-center gap-2 text-purple-400">
          <ShieldAlert className="w-5 h-5" />
          <h3 className="font-bold text-sm text-white">{t("Oylik Boss Fight")}</h3>
        </div>
        <p className="text-xs text-slate-300">{t("Survival rejimida {n} ta mashqni to'liq yakunlang (har mashqda kamida 1 set).", { n: boss.target })}</p>
        <div className="flex items-center justify-between text-xs">
          <span className="text-slate-400">
            {t("Mukofot:")} <strong className="text-amber-400">+{boss.reward_xp} {t("XP")}</strong>
          </span>
          {boss.done ? (
            <span className="flex items-center gap-1 text-emerald-400 font-bold">
              <CheckCircle2 className="w-4 h-4" /> {t("Shu oy bajarildi")}
            </span>
          ) : (
            <Link href="/workout" className="px-3 py-1.5 bg-purple-600 hover:bg-purple-500 text-white font-bold rounded-lg">
              {t("Zalga o'tish ⚡️")}
            </Link>
          )}
        </div>
      </div>

      {/* 4. PR */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 space-y-3">
        <h3 className="font-bold text-sm text-white flex items-center gap-1.5">
          <Sparkles className="w-4 h-4 text-amber-400" /> {t("Shaxsiy rekord (PR)")}
        </h3>
        {pr ? (
          <>
            <div className="text-center py-2">
              <p className="text-xs text-slate-400">{pr.exercise}</p>
              <p className="text-4xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-amber-400 to-yellow-200">
                {pr.weight} {t("kg")}
              </p>
            </div>
            <button
              onClick={() => {
                triggerHaptic('heavy');
                shareLink(`https://t.me/${process.env.NEXT_PUBLIC_BOT_USERNAME ?? 'telegram'}`, t('🔥 Yangi rekord: {ex} — {kg} kg!', { ex: pr.exercise, kg: pr.weight }));
              }}
              className="w-full py-2.5 bg-gradient-to-r from-amber-500 to-yellow-500 text-slate-950 font-extrabold rounded-xl text-xs active:scale-95 transition flex items-center justify-center gap-1.5"
            >
              <Share2 className="w-4 h-4" /> {t("Ulashish")}
            </button>
          </>
        ) : (
          <p className="text-xs text-slate-400">
            {t("Hali rekord yo'q.")} <Link href="/workout" className="text-emerald-400 font-bold">{t("Birinchi mashg'ulotni")}</Link> {t("yakunlang — eng og'ir vazningiz shu yerda chiqadi.")}
          </p>
        )}
      </div>
    </div>
  );
}
