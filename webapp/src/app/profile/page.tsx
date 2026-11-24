'use client';

import React, { useEffect, useState } from 'react';
import { 
  User, Crown, Globe, Scale, Sparkles, CreditCard, 
  ChevronRight, CheckCircle2, ShieldCheck, Star
} from 'lucide-react';
import { getTelegramWebApp, triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { api, apiPost } from '@/lib/api';
import Link from 'next/link';
import { ErrorCard } from '@/components/ErrorCard';
import { PhysiquePicker } from '@/components/PhysiquePicker';
import { PhysiqueArt } from '@/components/PhysiqueArt';
import { ProfileAvatar } from '@/components/ProfileAvatar';
import { BodyStatsCard, BodyStats } from '@/components/BodyStatsCard';
import { ProgressPhotos } from '@/components/ProgressPhotos';
import { DeleteAccount } from '@/components/DeleteAccount';
import { SchedulePicker } from '@/components/SchedulePicker';
import { PlanCard, Plan } from '@/components/PlanCard';
import { CardCheckout } from '@/components/CardCheckout';
import { PlanTeaser } from '@/components/PlanTeaser';
import { InspirationCard } from '@/components/InspirationCard';
import { InviteCard } from '@/components/InviteCard';
import { TrainTimeCard } from '@/components/TrainTimeCard';
import { muscleLabel } from '@/lib/muscles';
import { useI18n } from '@/lib/i18n';

export default function ProfilePage() {
  const { t, setLang: setAppLang } = useI18n();
  const [unitSystem, setUnitSystem] = useState<'metric' | 'imperial'>('metric');
  const [lang, setLang] = useState('uz');
  const [selectedHero, setSelectedHero] = useState('');
  const [pickGoal, setPickGoal] = useState(false);
  const [body, setBody] = useState<BodyStats | null>(null);
  const [hasAvatar, setHasAvatar] = useState(false);
  const [kcal, setKcal] = useState<number | null>(null);
  const [schedule, setSchedule] = useState<number[]>([]);
  const [trainTime, setTrainTime] = useState<string | null>(null);
  const [plan, setPlan] = useState<Plan | null>(null);
  const [showPaywall, setShowPaywall] = useState(false);

  const [heroes, setHeroes] = useState<{ id: string; name: string; title: string }[]>([]);
  const [me, setMe] = useState<{ full_name: string; username: string | null; region: string; is_pro: boolean; is_coach?: boolean; athlete_tier: string } | null>(null);
  const [matchPct, setMatchPct] = useState<number | null>(0);
  const [scan, setScan] = useState<any>(null);
  const [loadError, setLoadError] = useState<unknown>(null);
  const [payme, setPayme] = useState<{ limits: Record<string, number>; enabled: boolean; card: boolean; launch: boolean; price: number; stars: number; headline: string; trial: boolean }>({ limits: {}, enabled: false, card: false, launch: false, price: 0, stars: 0, headline: '', trial: false });

  const save = (params: Record<string, string>) =>
    apiPost(`/users/update-settings?${new URLSearchParams(params)}`).catch((e) => console.error('save failed', e));

  useEffect(() => {
    Promise.all([api('/users/profile'), api('/users/archetypes'), api('/payments/config')])
      .then(([profile, arch, cfg]) => {
        setPayme({ limits: cfg.free_limits ?? {}, launch: !!cfg.launch_offer, card: !!cfg.card_enabled, trial: cfg.trial_available, enabled: cfg.payme_enabled && cfg.region === 'UZ', price: cfg.price_uzs, stars: cfg.pricing.stars_price, headline: cfg.pricing.amount_str });
        setMe(profile.user);
        setUnitSystem(profile.user.unit_system);
        setLang(profile.user.lang);
        if (profile.archetype.id) setSelectedHero(profile.archetype.id);
        setMatchPct(profile.archetype.match_pct);
        setScan(profile.last_scan);
        setBody(profile.body);
        setSchedule(profile.schedule ?? []);
        setTrainTime(profile.train_time ?? null);
        setPlan(profile.plan ?? null);
        setHasAvatar(!!profile.has_avatar);
        setKcal(profile.user.targets?.kcal ?? null);
        setHeroes(arch.archetypes);
      })
      .catch(setLoadError);
    if (new URLSearchParams(window.location.search).get('pro') === '1') setShowPaywall(true); // paywall tugmasidan kelgan
  }, []);

  const payWithPayme = async () => {
    triggerHaptic('heavy');
    try {
      const { checkout_url } = await apiPost('/payments/payme/checkout');
      const tg = getTelegramWebApp();
      if (tg?.openLink) tg.openLink(checkout_url);
      else window.open(checkout_url, '_blank');
    } catch (e) {
      triggerNotificationFeedback('error');
      console.error('payme checkout failed', e);
    }
  };

  const startTrial = async () => {
    triggerHaptic('heavy');
    try {
      await apiPost('/payments/trial');
      triggerNotificationFeedback('success');
      setMe((m) => (m ? { ...m, is_pro: true } : m));
      setPayme((p) => ({ ...p, trial: false }));
      setShowPaywall(false);
    } catch (e) {
      triggerNotificationFeedback('error');
      console.error('trial failed', e);
    }
  };

  const payWithStars = async () => {
    triggerHaptic('heavy');
    try {
      const { invoice_link } = await apiPost('/payments/stars/invoice');
      getTelegramWebApp()?.openInvoice(invoice_link, (status: string) => {
        if (status === 'paid') {
          triggerNotificationFeedback('success');
          setMe((m) => (m ? { ...m, is_pro: true } : m));
        }
        setShowPaywall(false);
      });
    } catch (e) {
      triggerNotificationFeedback('error');
      console.error('invoice failed', e);
    }
  };

  if (loadError) return <ErrorCard error={loadError} onRetry={() => location.reload()} />;

  return (
    <div className="space-y-4">
      {/* 1. Profil Asosiy Kartochkasi */}
      <div className="bg-white/[0.04] border border-white/5 p-4 rounded-2xl flex items-center justify-between">
        <div className="flex items-center gap-3">
          <ProfileAvatar hasAvatar={hasAvatar} />
          <div>
            <h2 className="font-extrabold text-base text-white">{me?.full_name || 'Athlete'}{me?.is_pro ? ' 👑' : ''}</h2>
            <p className="text-xs text-slate-400">{me?.username ? `@${me.username} • ` : ''}{me?.region ?? ''}</p>
            <span className="inline-block mt-1 text-[10px] px-2 py-0.5 rounded-full bg-lime-500/20 text-lime-300 font-bold border border-lime-500/30">
              <span className="capitalize">{me?.athlete_tier ?? '—'}</span> {t("darajasi")}
            </span>
          </div>
        </div>

        {/* PRO Badge */}
        <button
          onClick={() => {
            triggerHaptic('medium');
            setShowPaywall(true);
          }}
          className="bg-gradient-to-r from-amber-500 to-yellow-400 text-slate-950 p-2.5 rounded-xl font-extrabold text-xs flex flex-col items-center gap-0.5 shadow-lg shadow-amber-500/20 active:scale-95 transition"
        >
          <Crown className="w-4 h-4 fill-slate-950" />
          <span>{t("PRO")}</span>
        </button>
      </div>

      {me?.is_coach && (
        <Link href="/coach" className="block bg-slate-900 border border-lime-500/40 rounded-2xl p-3 text-center text-xs font-bold text-lime-300">
          👥 {t('Trener kabineti')}
        </Link>
      )}

      <InviteCard />

      {body && <BodyStatsCard initial={body} kcal={kcal} onSaved={setKcal} />}

      {plan && <PlanCard initial={plan} onTargets={(k) => k && setKcal(k)} />}

      <div className="bg-white/[0.04] border border-white/5 rounded-3xl p-4 space-y-3">
        <span className="text-xs font-bold text-lime-300">{t('Mashq jadvali')}</span>
        <SchedulePicker
          value={schedule}
          onChange={(d) => {
            setSchedule(d);
            if (d.length) apiPost('/users/schedule', { days: d }).catch(() => triggerNotificationFeedback('error'));
          }}
        />
      </div>

      <TrainTimeCard days={schedule} time={trainTime} withDays={false} onSaved={(tm) => setTrainTime(tm)} />

      <div id="photos" className="scroll-mt-4"><ProgressPhotos weightKg={body?.weight_kg ?? null} onTargets={setKcal} /></div>

      {/* 2. Maqsad tana turi: faqat tanlangani; o'zgartirish ataylab bosilgandagina ochiladi */}
      {(() => {
        const current = heroes.find((h) => h.id === selectedHero);
        return (
          <div className="bg-white/[0.04] border border-white/5 rounded-3xl p-4 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-lime-300">{t('Maqsad tana turi')}</span>
              <button
                onClick={() => { triggerHaptic('light'); setPickGoal((v) => !v); }}
                className="text-xs font-bold px-3 py-1.5 rounded-xl bg-white/10 text-slate-200 active:scale-95"
              >
                {pickGoal ? t('Yopish') : t('O‘zgartirish')}
              </button>
            </div>
            {current && !pickGoal && (
              <div className="flex items-center gap-3">
                <PhysiqueArt id={current.id} className="w-28 h-28 shrink-0" />
                <div className="min-w-0">
                  <p className="font-black text-white">{current.name}</p>
                  <p className="text-xs text-slate-400 mt-0.5">{current.title}</p>
                  {matchPct ? <p className="text-xs font-bold text-lime-300 mt-1">{matchPct}% {t('moslik')}</p> : null}
                </div>
              </div>
            )}
            {!current && !pickGoal && <p className="text-sm text-slate-400">{t('Maqsad hali tanlanmagan.')}</p>}
            {pickGoal && (
              <>
                <p className="text-xs text-amber-300 bg-amber-400/10 border border-amber-400/20 rounded-xl p-2.5">
                  ⚠ {t('Maqsad o‘zgarsa mashq dasturi, urg‘u mushaklari va ovqat rejasi ham o‘zgaradi.')}
                </p>
                <PhysiquePicker
                  items={heroes}
                  selected={selectedHero}
                  onSelect={(id) => {
                    triggerHaptic('light');
                    setSelectedHero(id);
                    save({ archetype_id: id });
                    setMatchPct(null); // foiz oldingi tanlov skaniga tegishli edi
                    setPickGoal(false);
                  }}
                />
                <InspirationCard onDone={(r) => { setSelectedHero(r.archetype_id); setMatchPct(null); }} />
              </>
            )}
          </div>
        );
      })()}

      {/* 3. Tana diagnostikasi (oxirgi haqiqiy Body Scan) */}
      <div className="bg-white/[0.04] border border-white/5 rounded-2xl p-4 space-y-2">
        <div className="flex justify-between items-center">
          <span className="text-[11px] font-bold text-sky-400 uppercase tracking-wider">{t("AI Body Scan")}</span>
          {scan && (
            <span className="text-[10px] text-slate-400">
              {Math.max(0, Math.floor((Date.now() - new Date(scan.created_at).getTime()) / 86400000))} {t("kun oldin")}
            </span>
          )}
        </div>
        {scan ? (
          <>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="bg-slate-800/50 p-2.5 rounded-xl border border-slate-700/50">
                <span className="text-[10px] text-slate-400 block">{t("Yog' foizi (BF%):")}</span>
                <span className="font-bold text-white text-sm">{scan.estimated_bf_min}% – {scan.estimated_bf_max}%</span>
              </div>
              <div className="bg-slate-800/50 p-2.5 rounded-xl border border-slate-700/50">
                <span className="text-[10px] text-slate-400 block">{t("Tana turi:")}</span>
                <span className="font-bold text-white text-sm">{scan.somatotype}</span>
              </div>
            </div>
            {scan.lagging_muscles.length > 0 && (
              <p className="text-[11px] text-slate-300">
                {t("Orqada qolgan:")} <strong className="text-amber-300">{scan.lagging_muscles.map((m: string) => muscleLabel(m, t)).join(', ')}</strong>
              </p>
            )}
            {scan.feedback && <p className="text-[11px] text-slate-400 italic">{scan.feedback}</p>}
          </>
        ) : (
          <div className="space-y-2">
            <p className="text-xs text-slate-400">{t('Hali skan yo‘q. To‘liq bo‘yingiz ko‘rinadigan rasm yuklang — AI yog‘ foizi va orqada qolgan mushaklarni aniqlaydi.')}</p>
            {/* Oldin/keyin rasm yuklash ayni paytda AI skan ham qiladi — o'sha joyga olib boradi (botga chiqish shart emas) */}
            <button
              onClick={() => document.getElementById('photos')?.scrollIntoView({ behavior: 'smooth', block: 'start' })}
              className="w-full min-h-[44px] rounded-xl bg-sky-500 text-white font-bold text-sm"
            >
              {t('📸 Rasm yuklab skan qilish')}
            </button>
          </div>
        )}
      </div>

      {/* 4. Sozlamalar: Birliklar & Til */}
      <div className="bg-white/[0.04] border border-white/5 rounded-2xl p-4 space-y-3">
        <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
          {t("Tizim Sozlamalari")}
        </span>

        {/* O'lchov birligi */}
        <div className="flex justify-between items-center text-xs">
          <span className="flex items-center gap-2 text-slate-300">
            <Scale className="w-4 h-4 text-lime-400" />
            <span>{t("O'lchov tizimi:")}</span>
          </span>
          <div className="flex gap-1 bg-slate-800 p-1 rounded-lg">
            <button
              onClick={() => { triggerHaptic('light'); setUnitSystem('metric'); save({ unit_system: 'metric' }); }}
              className={`px-2.5 py-1 rounded text-[10px] font-bold ${unitSystem === 'metric' ? 'bg-lime-500 text-slate-950' : 'text-slate-400'}`}
            >
              {t("kg / sm")}
            </button>
            <button
              onClick={() => { triggerHaptic('light'); setUnitSystem('imperial'); save({ unit_system: 'imperial' }); }}
              className={`px-2.5 py-1 rounded text-[10px] font-bold ${unitSystem === 'imperial' ? 'bg-lime-500 text-slate-950' : 'text-slate-400'}`}
            >
              {t("lbs / inch")}
            </button>
          </div>
        </div>

        {/* Til */}
        <div className="flex justify-between items-center text-xs pt-1 border-t border-slate-800">
          <span className="flex items-center gap-2 text-slate-300">
            <Globe className="w-4 h-4 text-lime-400" />
            <span>{t("Muloqot tili:")}</span>
          </span>
          <div className="flex gap-1 bg-slate-800 p-1 rounded-lg">
            {['uz', 'ru', 'en'].map((l) => (
              <button
                key={l}
                onClick={() => { triggerHaptic('light'); setLang(l); setAppLang(l as 'uz' | 'ru' | 'en'); save({ lang: l }); }}
                className={`px-2 py-1 rounded text-[10px] font-bold uppercase ${lang === l ? 'bg-lime-500 text-slate-950' : 'text-slate-400'}`}
              >
                {l}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Paywall / Obuna Modali */}
      {showPaywall && (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-md flex items-center justify-center p-4 z-[70]">
          <div className="bg-slate-900 border border-lime-500/40 p-5 rounded-3xl max-w-sm w-full space-y-4 shadow-2xl text-left max-h-[calc(100dvh-2rem)] overflow-y-auto overscroll-contain">
            <div className="flex justify-between items-start">
              <div>
                <span className="text-[10px] font-bold uppercase text-amber-400 tracking-wider">
                  {t("PREMIUM CHERTLANMA")}
                </span>
                <h3 className="text-xl font-black text-white">Iron Form AI PRO</h3>
              </div>
              <Crown className="w-6 h-6 text-amber-400" />
            </div>

            <div className="space-y-2 text-xs text-slate-300">
              {[
                [t('🤖 AI sizga moslab tuzgan shaxsiy dastur (170+ mashq)'), t('bepul: umumiy shablon')],
                [t('Har kunlik professional mashq rejasi va progressiv yuklama'), t('bepul: faqat 1-mashq')],
                [t('Jonli kamera murabbiy va texnika tekshiruvi'), t('bepul: faqat 1-mashqda')],
                [t('Cheksiz ovqat rasmi tahlili'), t('bepul: kuniga {n} ta', { n: payme.limits.food_photo ?? 3 })],
                [t('Cheksiz murabbiy chati'), t('bepul: kuniga {n} ta xabar', { n: payme.limits.chat ?? 5 })],
                [t('Tana skani va oldin/keyin taqqoslash'), t('bepul: oyiga {n} ta', { n: payme.limits.scan ?? 1 })],
              ].map(([title, free]) => (
                <div key={title} className="flex items-start gap-2">
                  <CheckCircle2 className="w-4 h-4 text-lime-400 shrink-0 mt-0.5" />
                  <span>{title} <span className="text-slate-500">({free})</span></span>
                </div>
              ))}
            </div>

            <PlanTeaser />

            {/* Narxlar */}
            {payme.launch && (
              <div className="bg-lime-400/10 border border-lime-400/30 rounded-xl px-3 py-2 text-xs text-lime-200">
                🎉 <strong>{t('Birinchi mijozlarimiz uchun maxsus narx')}</strong> — {t('keyinroq narx oshadi.')}
              </div>
            )}
            <div className="bg-slate-950 border border-slate-800 p-3 rounded-2xl flex justify-between items-center">
              <div>
                <span className="text-xs text-slate-400 block">{t("Oylik obuna narxi:")}</span>
                <span className="text-lg font-black text-white">{payme.headline}</span>
                {payme.price > 0 && payme.headline.includes("so'm") && (
                  <span className="block text-[11px] text-lime-300">{t('kuniga ~{n} so‘m', { n: String(Math.round(payme.price / 30 / 100) * 100).replace(/\B(?=(\d{3})+(?!\d))/g, ' ') })}</span>
                )}
              </div>
              <div className="text-right">
                <span className="text-xs text-amber-400 font-bold flex items-center gap-1 justify-end">
                  <Star className="w-3.5 h-3.5 fill-amber-400" /> {payme.stars} {t("Stars")}
                </span>
                <span className="text-[10px] text-slate-500">{t("Apple/Google Pay")}</span>
              </div>
            </div>

            {/* To'lov tugmalari */}
            <div className="space-y-2">
              {payme.trial && (
                <button
                  onClick={startTrial}
                  className="w-full py-3 bg-gradient-to-r from-amber-400 to-yellow-300 text-slate-950 font-extrabold rounded-xl text-xs active:scale-95 transition"
                >
                  🎁 {t('1 haftalik bepul PRO ni boshlash')}
                </button>
              )}
              {payme.card && (
                <CardCheckout
                  onPaid={() => {
                    setMe((m) => (m ? { ...m, is_pro: true } : m));
                    setPayme((p) => ({ ...p, trial: false }));
                    setShowPaywall(false);
                  }}
                />
              )}
              {payme.enabled && (
                <button
                  onClick={payWithPayme}
                  className="w-full py-3 bg-gradient-to-r from-lime-500 to-emerald-400 text-slate-950 font-extrabold rounded-xl text-xs active:scale-95 transition"
                >
                  {t("Payme bilan to'lash (")}{payme.price.toLocaleString()} {t("so'm)")}
                </button>
              )}
              <button
                onClick={payWithStars}
                className="w-full py-2.5 bg-slate-800 hover:bg-slate-700 text-amber-300 border border-amber-500/30 font-bold rounded-xl text-xs flex items-center justify-center gap-1.5 active:scale-95 transition"
              >
                <Star className="w-4 h-4 fill-amber-300" />
                <span>{t("Telegram Stars Bilan To'lash (")}{payme.stars} ⭐️)</span>
              </button>
              <button
                onClick={() => {
                  triggerHaptic('light');
                  setShowPaywall(false);
                }}
                className="w-full text-center text-xs text-slate-500 pt-1"
              >
                {t("Keyinroq")}
              </button>
            </div>
          </div>
        </div>
      )}
      <Link href="/legal" className="block text-center text-xs text-slate-400 underline underline-offset-4 min-h-[40px] pt-2">
        {t('Maxfiylik siyosati va foydalanish shartlari')}
      </Link>
      <DeleteAccount />
    </div>
  );
}
