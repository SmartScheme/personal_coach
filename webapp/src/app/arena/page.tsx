'use client';

import React, { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { Swords, ShieldAlert, Share2, Crown, Sparkles, CheckCircle2, Trophy, Dices, Users, Camera, Loader2 } from 'lucide-react';
import { api, apiPost, ApiError } from '@/lib/api';
import { getTelegramWebApp, triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { ErrorCard } from '@/components/ErrorCard';
import { useI18n } from '@/lib/i18n';

interface Battle { my_score: number; opponent_score: number; opponent_name: string; hours_left: number }
interface ArenaStatus {
  rank: { rank: string; xp: number; next_rank: string | null; next_rank_xp: number | null };
  current_streak: number;
  invite_link: string;
  battle: Battle | null;
  battle_waiting: boolean;
  boss_fight: { target: number; reward_xp: number; done: boolean };
  best_pr: { exercise: string; weight: number } | null;
}
interface Row { name: string; points: number; rank: number | null; me: boolean }
interface Board {
  ends_in_hours: number;
  top: Row[];
  friends: Row[];
  me: Row;
  total: number;
  rules: { meal: number; meals_per_day: number; workout: number; day: number };
  prizes: number[];
}

const shareLink = (url: string, text: string) => {
  const link = `https://t.me/share/url?url=${encodeURIComponent(url)}&text=${encodeURIComponent(text)}`;
  const tg = getTelegramWebApp();
  if (tg?.openTelegramLink) tg.openTelegramLink(link);
  else window.open(link, '_blank');
};

const MEDAL = ['🥇', '🥈', '🥉'];

export default function ArenaPage() {
  const { t } = useI18n();
  const [data, setData] = useState<ArenaStatus | null>(null);
  const [board, setBoard] = useState<Board | null>(null);
  const [tab, setTab] = useState<'all' | 'friends'>('all');
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    api<ArenaStatus>('/arena/status').then(setData).catch(setError);
    api<Board>('/arena/leaderboard').then(setBoard).catch(() => {});
  }, []);
  useEffect(load, [load]);

  const run = async (key: string, fn: () => Promise<void>) => {
    if (busy) return;
    triggerHaptic('medium');
    setBusy(key);
    setNotice(null);
    try {
      await fn();
      triggerNotificationFeedback('success');
    } catch (e) {
      triggerNotificationFeedback('error');
      setNotice(e instanceof ApiError && e.status === 404 ? t('Avval tana skanini qiling (Profil → Skan).') : t((e as Error)?.message || 'Xatolik. Qayta urinib ko‘ring.'));
    } finally {
      setBusy(null);
      window.scrollTo({ top: 0, behavior: 'smooth' }); // natija xabari tepada — pastdagi tugmani bosgan ham ko'rsin
    }
  };

  const randomBattle = () => run('random', async () => {
    const r = await apiPost('/arena/battle/random');
    setNotice(r.status === 'active' ? t('⚔️ Raqib topildi! Battle boshlandi.') : t('Raqib qidirilmoqda — topilishi bilan bot xabar beradi.'));
    load();
  });
  const cancelWait = () => run('cancel', async () => { await apiPost('/arena/battle/cancel'); load(); });
  const shareCard = (kind: 'week' | 'scan') => run(kind, async () => {
    await apiPost(`/arena/share?kind=${kind}`);
    setNotice(t('Bot chatga yubordi — u yerdan ulashing ✓'));
  });

  if (error) return <ErrorCard error={error} onRetry={load} />;
  if (!data) return <p className="text-center text-sm text-slate-400 pt-10">{t('Yuklanmoqda…')}</p>;

  const { rank, battle, boss_fight: boss, best_pr: pr } = data;
  const progress = rank.next_rank_xp ? Math.min(100, Math.round((rank.xp / rank.next_rank_xp) * 100)) : 100;
  const rows = board ? (tab === 'all' ? board.top : board.friends) : [];
  const meShown = rows.some((r) => r.me);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-2">
        <h1 className="text-2xl font-black text-white">{t('Arena')}</h1>
        <button
          onClick={() => shareCard('week')}
          disabled={!!busy}
          className="min-h-[40px] px-3 rounded-xl bg-lime-400 text-slate-950 text-xs font-black flex items-center gap-1.5 active:scale-95 disabled:opacity-60"
        >
          {busy === 'week' ? <Loader2 className="w-4 h-4 animate-spin" aria-hidden /> : <Share2 className="w-4 h-4" aria-hidden />} {t('Natijamni ulashish')}
        </button>
      </div>
      {notice && <p role="status" className="text-xs text-amber-300 bg-amber-400/10 border border-amber-400/20 rounded-xl px-3 py-2">{notice}</p>}

      {/* 1. Haftalik reyting */}
      <section className="rounded-3xl p-4 space-y-3 bg-gradient-to-br from-amber-500/15 to-slate-900 border border-amber-400/25">
        <div className="flex items-center justify-between gap-2">
          <h2 className="font-black text-white flex items-center gap-2"><Trophy className="w-5 h-5 text-amber-400" aria-hidden /> {t('Haftalik reyting')}</h2>
          {board && <span className="text-[11px] text-slate-400 text-right">{t('{h} soatdan keyin yakunlanadi', { h: board.ends_in_hours })}</span>}
        </div>
        {board && (
          <>
            <div className="grid grid-cols-2 gap-2 text-center">
              <div className="rounded-2xl bg-slate-950/50 border border-white/10 p-2.5">
                <span className="block text-2xl font-black text-amber-300">{board.me.rank ? `#${board.me.rank}` : '—'}</span>
                <span className="text-[11px] text-slate-400">{t('{n} kishidan', { n: board.total })}</span>
              </div>
              <div className="rounded-2xl bg-slate-950/50 border border-white/10 p-2.5">
                <span className="block text-2xl font-black text-white">{board.me.points}</span>
                <span className="text-[11px] text-slate-400">{t('ball shu hafta')}</span>
              </div>
            </div>
            <p className="text-[11px] text-slate-300 leading-relaxed">
              {t('Ball: 🍽 ovqat +{m} (kuniga {k} tagacha) • 💪 mashq +{w} • 📅 har faol kun +{d}', { m: board.rules.meal, k: board.rules.meals_per_day, w: board.rules.workout, d: board.rules.day })}
              <br />
              {t('🎁 Hafta TOP-3: +{a} / +{b} / +{c} kun PRO', { a: board.prizes[0], b: board.prizes[1], c: board.prizes[2] })}
            </p>
            <div className="flex gap-2" role="tablist">
              {(['all', 'friends'] as const).map((k) => (
                <button
                  key={k}
                  role="tab"
                  aria-selected={tab === k}
                  onClick={() => { triggerHaptic('light'); setTab(k); }}
                  className={`flex-1 min-h-[40px] rounded-xl text-xs font-bold border ${tab === k ? 'bg-amber-400 text-slate-950 border-amber-300' : 'bg-white/[0.04] text-slate-300 border-white/10'}`}
                >
                  {k === 'all' ? t('Hammasi') : t('Do‘stlar')}
                </button>
              ))}
            </div>
            {rows.length === 0 ? (
              <p className="text-xs text-slate-400 text-center py-3">
                {tab === 'friends' ? t('Hali do‘stlar yo‘q — do‘stingizni taklif qiling yoki battle oching.') : t('Bu hafta hali hech kim ball yig‘madi — birinchi bo‘ling!')}
              </p>
            ) : (
              <ol className="space-y-1.5">
                {rows.map((r, i) => (
                  <li key={`${r.name}-${i}`} className={`flex items-center gap-3 px-3 py-2 rounded-xl ${r.me ? 'bg-lime-400/15 border border-lime-400/40' : 'bg-slate-950/40'}`}>
                    <span className="w-7 text-center font-black text-slate-300">{r.rank && r.rank <= 3 ? MEDAL[r.rank - 1] : r.rank ?? '—'}</span>
                    <span className="flex-1 truncate text-sm font-bold text-white">{r.me ? `${r.name} (${t('siz')})` : r.name}</span>
                    <span className="text-sm font-black text-amber-300">{r.points}</span>
                  </li>
                ))}
                {!meShown && (
                  <li className="flex items-center gap-3 px-3 py-2 rounded-xl bg-lime-400/15 border border-lime-400/40">
                    <span className="w-7 text-center font-black text-slate-300">{board.me.rank ?? '—'}</span>
                    <span className="flex-1 truncate text-sm font-bold text-white">{t('Siz')}</span>
                    <span className="text-sm font-black text-amber-300">{board.me.points}</span>
                  </li>
                )}
              </ol>
            )}
          </>
        )}
      </section>

      {/* 2. Battle */}
      <section className="bg-white/[0.04] border border-white/5 rounded-3xl p-4 space-y-3">
        <div className="flex items-center justify-between gap-2">
          <h2 className="font-black text-white flex items-center gap-2"><Swords className="w-5 h-5 text-lime-400" aria-hidden /> {t('7 kunlik Battle')}</h2>
          {battle && <span className="text-[10px] text-amber-400 font-bold bg-amber-500/10 px-2 py-0.5 rounded-full border border-amber-500/20">{t('{h} soat qoldi', { h: battle.hours_left })}</span>}
        </div>
        <p className="text-[11px] text-slate-400 leading-relaxed">{t('1v1: 7 kun ichida kim ko‘p ball yig‘sa — yutadi. 🎁 G‘olibga +3 kun PRO, raqibga +1 kun.')}</p>

        {battle ? (
          <div className="bg-slate-950 border border-slate-800 rounded-2xl p-3 flex items-center justify-between">
            <div className="text-center flex-1">
              <span className="text-xs font-bold text-white block">{t('Siz')}</span>
              <span className="text-3xl font-black text-lime-400">{battle.my_score}</span>
            </div>
            <div className="font-extrabold text-sm text-slate-500 px-3">VS</div>
            <div className="text-center flex-1 min-w-0">
              <span className="text-xs font-bold text-slate-300 block truncate">{battle.opponent_name}</span>
              <span className="text-3xl font-black text-rose-400">{battle.opponent_score}</span>
            </div>
          </div>
        ) : data.battle_waiting ? (
          <div className="rounded-2xl bg-slate-950 border border-slate-800 p-3 space-y-2 text-center">
            <p className="text-sm text-white font-bold flex items-center justify-center gap-2"><Loader2 className="w-4 h-4 animate-spin" aria-hidden /> {t('Raqib qidirilmoqda…')}</p>
            <p className="text-[11px] text-slate-400">{t('Topilishi bilan bot xabar beradi. Kutish shart emas.')}</p>
            <button onClick={cancelWait} disabled={!!busy} className="text-xs text-slate-300 underline min-h-[36px]">{t('Bekor qilish')}</button>
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-2">
            <button
              onClick={() => { triggerHaptic('medium'); shareLink(data.invite_link, t('Men bilan 7 kunlik fitness battle’ga chiq! Kim ko‘p ball yig‘adi? ⚔️')); }}
              className="min-h-[52px] rounded-2xl bg-lime-400 text-slate-950 font-black text-sm flex items-center justify-center gap-1.5 active:scale-[0.98]"
            >
              <Users className="w-4 h-4" aria-hidden /> {t('Do‘st bilan')}
            </button>
            <button
              onClick={randomBattle}
              disabled={!!busy}
              className="min-h-[52px] rounded-2xl bg-violet-500 text-white font-black text-sm flex items-center justify-center gap-1.5 active:scale-[0.98] disabled:opacity-60"
            >
              {busy === 'random' ? <Loader2 className="w-4 h-4 animate-spin" aria-hidden /> : <Dices className="w-4 h-4" aria-hidden />} {t('Random raqib')}
            </button>
          </div>
        )}
      </section>

      {/* 3. Skan natijasi kartasi */}
      <button
        onClick={() => shareCard('scan')}
        disabled={!!busy}
        className="w-full flex items-center gap-3 p-4 rounded-3xl bg-gradient-to-r from-sky-500/15 to-slate-900 border border-sky-400/25 text-left active:scale-[0.99] disabled:opacity-60"
      >
        <span className="w-11 h-11 rounded-2xl bg-sky-500 text-white flex items-center justify-center shrink-0">
          {busy === 'scan' ? <Loader2 className="w-5 h-5 animate-spin" aria-hidden /> : <Camera className="w-5 h-5" aria-hidden />}
        </span>
        <span className="flex-1">
          <span className="block font-bold text-white">{t('Skan natijamni ulashish')}</span>
          <span className="block text-xs text-slate-400">{t('Chiroyli karta — storis yoki do‘stlarga. Havolangiz bilan kirgan do‘st = +3 kun PRO')}</span>
        </span>
      </button>

      {/* 4. Daraja */}
      <div className="bg-gradient-to-r from-amber-950/40 via-slate-900 to-slate-900 border border-amber-500/30 p-4 rounded-2xl space-y-3">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-amber-500/20 border border-amber-500/40 flex items-center justify-center text-amber-400">
            <Crown className="w-6 h-6" aria-hidden />
          </div>
          <div className="flex-1">
            <h2 className="font-extrabold text-white text-base uppercase">{rank.rank}</h2>
            <p className="text-xs text-slate-400">{rank.xp} {t('XP • 🔥')} {data.current_streak} {t('kunlik olov')}</p>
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

      {/* 5. Boss Fight */}
      <div className="bg-gradient-to-br from-purple-950/40 to-slate-900 border border-purple-500/30 rounded-2xl p-4 space-y-3">
        <div className="flex items-center gap-2 text-purple-400">
          <ShieldAlert className="w-5 h-5" aria-hidden />
          <h3 className="font-bold text-sm text-white">{t('Oylik Boss Fight')}</h3>
        </div>
        <p className="text-xs text-slate-300">{t("Survival rejimida {n} ta mashqni to'liq yakunlang (har mashqda kamida 1 set).", { n: boss.target })}</p>
        <div className="flex items-center justify-between text-xs">
          <span className="text-slate-400">
            {t('Mukofot:')} <strong className="text-amber-400">+{boss.reward_xp} {t('XP')}</strong>
          </span>
          {boss.done ? (
            <span className="flex items-center gap-1 text-lime-400 font-bold">
              <CheckCircle2 className="w-4 h-4" aria-hidden /> {t('Shu oy bajarildi')}
            </span>
          ) : (
            <Link href="/workout" className="px-3 py-1.5 bg-purple-600 text-white font-bold rounded-lg">{t("Zalga o'tish ⚡️")}</Link>
          )}
        </div>
      </div>

      {/* 6. PR */}
      <div className="bg-white/[0.04] border border-white/5 rounded-2xl p-4 space-y-2">
        <h3 className="font-bold text-sm text-white flex items-center gap-1.5">
          <Sparkles className="w-4 h-4 text-amber-400" aria-hidden /> {t('Shaxsiy rekord (PR)')}
        </h3>
        {pr ? (
          <div className="text-center py-1">
            <p className="text-xs text-slate-400">{pr.exercise}</p>
            <p className="text-4xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-amber-400 to-yellow-200">{pr.weight} {t('kg')}</p>
          </div>
        ) : (
          <p className="text-xs text-slate-400">
            {t("Hali rekord yo'q.")} <Link href="/workout" className="text-lime-400 font-bold">{t("Birinchi mashg'ulotni")}</Link> {t("yakunlang — eng og'ir vazningiz shu yerda chiqadi.")}
          </p>
        )}
      </div>
    </div>
  );
}
