'use client';

import React, { useEffect, useState } from 'react';
import { Gift, Copy, Check, Send } from 'lucide-react';
import { api } from '@/lib/api';
import { getTelegramWebApp, triggerHaptic } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

interface Referral { link: string; share_url: string; friends: number; progress: number; need: number; rewards: number; reward_days: number; maxed: boolean }

// "3 do'st = 7 kun PRO": progress, Telegram'ning "kimga yuborish" oynasi va havolani nusxalash
export function InviteCard() {
  const { t } = useI18n();
  const [r, setR] = useState<Referral | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    api('/users/referral').then(setR).catch(() => {});
  }, []);

  if (!r || r.maxed) return null;

  const share = () => {
    triggerHaptic('medium');
    const tg = getTelegramWebApp();
    if (tg?.openTelegramLink) tg.openTelegramLink(r.share_url);
    else window.open(r.share_url, '_blank');
  };

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(r.link);
      setCopied(true);
      triggerHaptic('light');
      setTimeout(() => setCopied(false), 1500);
    } catch {}
  };

  const left = r.need - r.progress;
  return (
    <section id="invite" className="rounded-3xl p-4 space-y-3 bg-gradient-to-br from-amber-400/15 to-lime-400/10 border border-amber-400/30">
      <div className="flex items-start gap-3">
        <div className="w-10 h-10 rounded-2xl bg-amber-400 flex items-center justify-center shrink-0">
          <Gift className="w-5 h-5 text-slate-950" aria-hidden />
        </div>
        <div className="min-w-0">
          <p className="font-black text-white">{t('3 ta do‘st = 7 kun PRO bepul')}</p>
          <p className="text-xs text-slate-300 mt-0.5">{t('Do‘stingiz havola orqali kirib, sozlashni tugatsa — hisoblanadi.')}</p>
        </div>
      </div>

      <div>
        <div className="flex justify-between text-[11px] font-bold text-slate-300 mb-1">
          <span>{r.progress}/{r.need} {t('do‘st')}</span>
          <span className="text-amber-300">{left > 0 ? `${t('yana')} ${left}` : '🎁'}</span>
        </div>
        <div className="flex gap-1.5" role="progressbar" aria-valuemin={0} aria-valuemax={r.need} aria-valuenow={r.progress}>
          {Array.from({ length: r.need }).map((_, i) => (
            <div key={i} className={`h-2 flex-1 rounded-full ${i < r.progress ? 'bg-amber-400' : 'bg-white/10'}`} />
          ))}
        </div>
        {r.rewards > 0 && <p className="text-[11px] text-lime-300 mt-1.5">✅ {t('Olingan sovg‘a:')} {r.rewards * r.reward_days} {t('kun PRO')}</p>}
      </div>

      <button onClick={share} className="w-full min-h-[48px] rounded-xl bg-amber-400 text-slate-950 font-black text-sm flex items-center justify-center gap-2 active:scale-[0.98] transition">
        <Send className="w-4 h-4" aria-hidden /> {t('Do‘stga yuborish')}
      </button>
      <button onClick={copy} className="w-full min-h-[44px] rounded-xl bg-slate-950/60 border border-white/10 text-xs text-slate-300 flex items-center justify-center gap-2">
        {copied ? <Check className="w-4 h-4 text-lime-400" aria-hidden /> : <Copy className="w-4 h-4" aria-hidden />}
        <span className="truncate">{copied ? t('Nusxalandi') : r.link.replace('https://', '')}</span>
      </button>
    </section>
  );
}
