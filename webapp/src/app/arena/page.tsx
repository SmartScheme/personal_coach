'use client';

import React, { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { Swords, Share2, Sparkles, Trophy, Dices, Users, Camera, Loader2, Copy, Check, Send } from 'lucide-react';
import { api, apiPost, ApiError } from '@/lib/api';
import { getTelegramWebApp, triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { ErrorCard } from '@/components/ErrorCard';
import { useI18n } from '@/lib/i18n';

interface Battle { my_score: number; opponent_score: number; opponent_name: string; hours_left: number }
interface Invite { id: number; name: string }
interface ArenaStatus {
  invite_link: string;
  battle_id: number;
  battle: Battle | null;
  battle_waiting: boolean;
  invites: { incoming: Invite[]; outgoing: Invite[] };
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

// Arena = reyting + battle bitta joyda: tepada o'rningiz va battle, ostida haftalik ro'yxat
export default function ArenaPage() {
  const { t } = useI18n();
  const [data, setData] = useState<ArenaStatus | null>(null);
  const [board, setBoard] = useState<Board | null>(null);
  const [tab, setTab] = useState<'all' | 'friends'>('all');
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [code, setCode] = useState('');
  const [copied, setCopied] = useState(false);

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
      setNotice(e instanceof ApiError && e.status === 404 && key === 'scan' ? t('Avval tana skanini qiling (Profil → Skan).') : t((e as Error)?.message || 'Xatolik. Qayta urinib ko‘ring.'));
    } finally {
      setBusy(null);
      window.scrollTo({ top: 0, behavior: 'smooth' }); // natija xabari tepada — pastdagi tugmani bosgan ham ko'rsin
    }
  };

  const randomBattle = () => run('random', async () => {
    const r = await apiPost('/arena/battle/random');
    setNotice(r.status === 'invited' ? t('🎲 Raqib topildi: {name}. U qabul qilishi bilan battle boshlanadi.', { name: r.name }) : t('Raqib qidirilmoqda — topilishi bilan bot xabar beradi.'));
    load();
  });
  const inviteById = () => run('code', async () => {
    const r = await apiPost(`/arena/battle/invite?code=${encodeURIComponent(code.trim())}`);
    setNotice(t('✅ Taklif yuborildi: {name}. Qabul qilishi bilan battle boshlanadi.', { name: r.name }));
    setCode('');
    load();
  });
  const respond = (id: number, accept: boolean) => run(`resp${id}`, async () => {
    await apiPost(`/arena/battle/${id}/respond?accept=${accept}`);
    setNotice(accept ? t('⚔️ Battle boshlandi! 7 kun — omad!') : t('Taklif rad etildi.'));
    load();
  });
  const cancelWait = () => run('cancel', async () => { await apiPost('/arena/battle/cancel'); load(); });
  const shareCard = (kind: 'week' | 'scan') => run(kind, async () => {
    await apiPost(`/arena/share?kind=${kind}`);
    setNotice(t('Bot chatga yubordi — u yerdan ulashing ✓'));
  });
  const copyId = async () => {
    try {
      await navigator.clipboard.writeText(String(data?.battle_id ?? ''));
      setCopied(true);
      triggerHaptic('light');
      setTimeout(() => setCopied(false), 1500);
    } catch {}
  };

  if (error) return <ErrorCard error={error} onRetry={load} />;
  if (!data) return <p className="text-center text-sm text-slate-400 pt-10">{t('Yuklanmoqda…')}</p>;

  const { battle, best_pr: pr, invites } = data;
  const rows = board ? (tab === 'all' ? board.top : board.friends) : [];
  const meShown = rows.some((r) => r.me);
  const outgoing = invites.outgoing[0];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-2">
        <h1 className="text-2xl font-black text-white">{t('Reyting va Battle')}</h1>
        <button
          onClick={() => shareCard('week')}
          disabled={!!busy}
          className="min-h-[40px] px-3 rounded-xl bg-lime-400 text-slate-950 text-xs font-black flex items-center gap-1.5 active:scale-95 disabled:opacity-60"
        >
          {busy === 'week' ? <Loader2 className="w-4 h-4 animate-spin" aria-hidden /> : <Share2 className="w-4 h-4" aria-hidden />} {t('Ulashish')}
        </button>
      </div>
      {notice && <p role="status" className="text-xs text-amber-300 bg-amber-400/10 border border-amber-400/20 rounded-xl px-3 py-2">{notice}</p>}

      {/* 1. Sizga kelgan battle takliflari — eng muhim harakat, eng tepada */}
      {invites.incoming.map((inv) => (
        <section key={inv.id} className="rounded-3xl p-4 space-y-3 bg-gradient-to-br from-violet-500/25 to-slate-900 border border-violet-400/40">
          <p className="font-black text-white flex items-center gap-2"><Swords className="w-5 h-5 text-violet-300" aria-hidden /> {t('{name} sizni battle’ga chaqiryapti!', { name: inv.name })}</p>
          <p className="text-[11px] text-slate-300">{t('7 kun ichida kim ko‘p ball yig‘sa — yutadi. 🎁 G‘olibga +3 kun PRO, raqibga +1 kun.')}</p>
          <div className="grid grid-cols-2 gap-2">
            <button onClick={() => respond(inv.id, true)} disabled={!!busy} className="min-h-[48px] rounded-xl bg-lime-400 text-slate-950 font-black text-sm disabled:opacity-60">{t('✅ Qabul qilaman')}</button>
            <button onClick={() => respond(inv.id, false)} disabled={!!busy} className="min-h-[48px] rounded-xl bg-white/[0.06] border border-white/10 text-slate-200 font-bold text-sm disabled:opacity-60">{t('❌ Rad etish')}</button>
          </div>
        </section>
      ))}

      {/* 2. O'rningiz + battle (bitta kartada) */}
      <section className="rounded-3xl p-4 space-y-3 bg-gradient-to-br from-amber-500/15 to-slate-900 border border-amber-400/25">
        {board && (
          <div className="grid grid-cols-2 gap-2 text-center">
            <div className="rounded-2xl bg-slate-950/50 border border-white/10 p-2.5">
              <span className="block text-2xl font-black text-amber-300">{board.me.rank ? `#${board.me.rank}` : '—'}</span>
              <span className="text-[11px] text-slate-400">{t('reytingda ({n} kishi)', { n: board.total })}</span>
            </div>
            <div className="rounded-2xl bg-slate-950/50 border border-white/10 p-2.5">
              <span className="block text-2xl font-black text-white">{board.me.points}</span>
              <span className="text-[11px] text-slate-400">{t('ball shu hafta')}</span>
            </div>
          </div>
        )}

        <h2 className="font-black text-white flex items-center gap-2 pt-1"><Swords className="w-5 h-5 text-lime-400" aria-hidden /> {t('7 kunlik Battle (1v1)')}</h2>

        {battle ? (
          <>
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
            <p className="text-[11px] text-slate-400 text-center">{t('{h} soat qoldi • ball reyting bilan bir xil hisoblanadi', { h: battle.hours_left })}</p>
          </>
        ) : (
          <>
            <p className="text-[11px] text-slate-300 leading-relaxed">{t('Do‘stingizni yoki random raqibni chaqiring — u qabul qilgach 7 kunlik battle boshlanadi. 🎁 G‘olibga +3 kun PRO, raqibga +1 kun.')}</p>
            {outgoing && (
              <p className="text-xs text-violet-200 bg-violet-500/10 border border-violet-400/20 rounded-xl px-3 py-2">{t('⏳ {name} javobini kutyapmiz…', { name: outgoing.name })}</p>
            )}
            {data.battle_waiting ? (
              <div className="rounded-2xl bg-slate-950 border border-slate-800 p-3 space-y-1 text-center">
                <p className="text-sm text-white font-bold flex items-center justify-center gap-2"><Loader2 className="w-4 h-4 animate-spin" aria-hidden /> {t('Random raqib qidirilmoqda…')}</p>
                <p className="text-[11px] text-slate-400">{t('Topilishi bilan bot xabar beradi. Kutish shart emas.')}</p>
                <button onClick={cancelWait} disabled={!!busy} className="text-xs text-slate-300 underline min-h-[36px]">{t('Bekor qilish')}</button>
              </div>
            ) : (
              <div className="grid grid-cols-2 gap-2">
                <button
                  onClick={() => { triggerHaptic('medium'); shareLink(data.invite_link, t('Men bilan 7 kunlik fitness battle’ga chiq! Kim ko‘p ball yig‘adi? ⚔️')); }}
                  className="min-h-[52px] rounded-2xl bg-lime-400 text-slate-950 font-black text-sm flex items-center justify-center gap-1.5 active:scale-[0.98]"
                >
                  <Users className="w-4 h-4" aria-hidden /> {t('Do‘stga havola')}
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
            {/* Do'st bilan ID orqali: bir-birining ID sini yozadi */}
            <div className="rounded-2xl bg-slate-950/60 border border-white/10 p-3 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs text-slate-400">{t('Sizning battle ID:')} <b className="text-white text-sm">{data.battle_id}</b></span>
                <button onClick={copyId} className="min-h-[36px] px-2 text-xs text-slate-300 flex items-center gap-1" aria-label={t('ID ni nusxalash')}>
                  {copied ? <Check className="w-4 h-4 text-lime-400" aria-hidden /> : <Copy className="w-4 h-4" aria-hidden />} {copied ? t('Nusxalandi') : t('Nusxalash')}
                </button>
              </div>
              <div className="flex gap-2">
                <input
                  value={code}
                  onChange={(e) => setCode(e.target.value.slice(0, 64))}
                  inputMode="text"
                  placeholder={t('Do‘stning ID si yoki @username')}
                  aria-label={t('Do‘stning ID si yoki @username')}
                  className="flex-1 min-w-0 min-h-[44px] bg-slate-950 border border-slate-700 rounded-xl px-3 text-sm text-white outline-none focus:border-lime-500"
                />
                <button
                  onClick={inviteById}
                  disabled={!!busy || code.trim().length < 1}
                  className="min-h-[44px] px-3 rounded-xl bg-lime-400 text-slate-950 font-black text-xs flex items-center gap-1 disabled:opacity-40"
                >
                  {busy === 'code' ? <Loader2 className="w-4 h-4 animate-spin" aria-hidden /> : <Send className="w-4 h-4" aria-hidden />} {t('Chaqirish')}
                </button>
              </div>
            </div>
          </>
        )}
      </section>

      {/* 3. Haftalik reyting */}
      <section className="rounded-3xl p-4 space-y-3 bg-white/[0.04] border border-white/5">
        <div className="flex items-center justify-between gap-2">
          <h2 className="font-black text-white flex items-center gap-2"><Trophy className="w-5 h-5 text-amber-400" aria-hidden /> {t('Haftalik reyting')}</h2>
          {board && <span className="text-[11px] text-slate-400 text-right">{t('{h} soatdan keyin yakunlanadi', { h: board.ends_in_hours })}</span>}
        </div>
        {board && (
          <>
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

      {/* 4. Skan natijasi kartasi */}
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

      {/* 5. Shaxsiy rekord */}
      {pr ? (
        <div className="bg-white/[0.04] border border-white/5 rounded-2xl p-4 flex items-center gap-3">
          <Sparkles className="w-5 h-5 text-amber-400 shrink-0" aria-hidden />
          <span className="flex-1 text-xs text-slate-300">{t('Shaxsiy rekord (PR)')}: <b className="text-white">{pr.exercise}</b></span>
          <span className="text-xl font-black text-amber-300">{pr.weight} {t('kg')}</span>
        </div>
      ) : (
        <p className="text-xs text-slate-500 text-center">
          {t("Hali rekord yo'q.")} <Link href="/workout" className="text-lime-400 font-bold">{t("Birinchi mashg'ulotni")}</Link> {t("yakunlang — eng og'ir vazningiz shu yerda chiqadi.")}
        </p>
      )}
    </div>
  );
}
