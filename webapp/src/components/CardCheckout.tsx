'use client';

import React, { useEffect, useRef, useState } from 'react';
import { Copy, CreditCard, Check } from 'lucide-react';
import { api, apiPost } from '@/lib/api';
import { shrinkImage } from '@/lib/image';
import { triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

interface Order { order_id: number; amount_uzs: number; days?: number; state: string; card_number: string; card_holder: string | null; expires_at: string }

const fmt = (n: number) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');

// Humo kartaga o'tkazma: o'ziga xos summa (bank xabari shu summadan buyurtmani topadi) → "To'ladim" → PRO yoqilguncha kutish
export function CardCheckout({ onPaid }: { onPaid: () => void }) {
  const { t } = useI18n();
  const [order, setOrder] = useState<Order | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [copied, setCopied] = useState('');
  const fileRef = useRef<HTMLInputElement>(null);
  const [receipt, setReceipt] = useState<File | null>(null);
  // Arzon kirish: 7 kunlik reja — birinchi to'lov to'sig'i past bo'lsin; oylik narx chegirmaga qarab serverdan
  const [plan, setPlan] = useState<'week' | 'month'>('week');
  const [prices, setPrices] = useState<{ week: number; month: number } | null>(null);
  useEffect(() => {
    api('/payments/config').then((c) => setPrices({ week: c.week_price_uzs, month: c.price_uzs })).catch(() => {});
  }, []);

  const open = async () => {
    triggerHaptic('medium');
    setBusy(true);
    setErr('');
    try {
      setOrder(await apiPost(`/payments/card/order?plan=${plan}`));
    } catch (e: any) {
      setErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
    } finally {
      setBusy(false);
    }
  };

  // "To'ladim"dan keyin har 5 soniyada holat: bank xabari yoki admin tasdiqlashi bilan PRO yoqiladi
  const orderId = order?.order_id;
  const waiting = order?.state === 'claimed';
  useEffect(() => {
    if (!waiting || !orderId) return;
    const id = setInterval(async () => {
      try {
        const s = await api(`/payments/card/${orderId}`);
        if (s.state === 'paid' || s.is_pro) {
          clearInterval(id);
          triggerNotificationFeedback('success');
          onPaid();
        } else if (s.state === 'cancelled') {
          clearInterval(id);
          setOrder(s);
        }
      } catch {}
    }, 5000);
    return () => clearInterval(id);
  }, [waiting, orderId, onPaid]);

  const copy = async (label: string, value: string) => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(label);
      triggerHaptic('light');
      setTimeout(() => setCopied(''), 1500);
    } catch {}
  };

  const paid = async () => {
    if (!order) return;
    setBusy(true);
    setErr('');
    try {
      const fd = new FormData();
      if (receipt) fd.append('file', await shrinkImage(receipt, 1600, 0.88).catch(() => receipt), 'chek.jpg');
      setOrder(await api(`/payments/card/${order.order_id}/paid`, { method: 'POST', body: fd }));
      triggerNotificationFeedback('success');
    } catch (e: any) {
      setErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
    } finally {
      setBusy(false);
    }
  };

  if (!order)
    return (
      <>
        {prices && (
          <div className="grid grid-cols-2 gap-2" role="radiogroup" aria-label={t('Reja')}>
            {([['week', 7, prices.week], ['month', 30, prices.month]] as const).map(([k, d, sum]) => (
              <button
                key={k}
                role="radio"
                aria-checked={plan === k}
                onClick={() => { triggerHaptic('light'); setPlan(k); }}
                className={`rounded-xl border p-2.5 text-left min-h-[64px] ${plan === k ? 'border-lime-400 bg-lime-400/10' : 'border-white/10 bg-white/[0.03]'}`}
              >
                <span className="block text-[11px] text-slate-400">{t('{d} kun', { d })}{k === 'week' ? ` · ${t('sinab ko‘rish')}` : ''}</span>
                <span className="block font-black text-white">{fmt(sum)} {t('so‘m')}</span>
              </button>
            ))}
          </div>
        )}
        <button onClick={open} disabled={busy} className="w-full py-3 bg-gradient-to-r from-lime-500 to-emerald-400 text-slate-950 font-extrabold rounded-xl text-xs flex items-center justify-center gap-1.5 active:scale-95 transition disabled:opacity-50">
          <CreditCard className="w-4 h-4" /> {busy ? t('Yuklanmoqda…') : t('Humo karta bilan to‘lash')}
        </button>
        {err && <p className="text-xs text-red-400">{err}</p>}
      </>
    );

  const row = (label: string, value: string, copyValue: string) => (
    <button key={label} onClick={() => copy(label, copyValue)} className="w-full flex items-center justify-between bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-left min-h-[48px]">
      <span>
        <span className="block text-[10px] text-slate-400">{t(label)}</span>
        <span className="font-black text-white text-base tracking-wide">{value}</span>
      </span>
      {copied === label ? <Check className="w-4 h-4 text-lime-400" /> : <Copy className="w-4 h-4 text-slate-400" aria-label={t('Nusxalash')} />}
    </button>
  );

  return (
    <div className="space-y-2.5 bg-slate-950/60 border border-lime-500/30 rounded-2xl p-3">
      {order.state === 'cancelled' ? (
        <>
          <p className="text-xs text-amber-300">{t('To‘lov tasdiqlanmadi. Pul yechilgan bo‘lsa, yangi buyurtma oching va chek rasmini yuklang.')}</p>
          <button onClick={open} className="w-full py-2.5 rounded-xl bg-slate-800 text-white text-xs font-bold min-h-[44px]">{t('Yangi buyurtma')}</button>
        </>
      ) : waiting ? (
        <div className="text-center space-y-2 py-2">
          <div className="w-8 h-8 mx-auto rounded-full border-2 border-lime-400 border-t-transparent animate-spin" />
          <p className="text-sm font-bold text-white">{t('To‘lov tekshirilmoqda…')}</p>
          <p className="text-xs text-slate-400">{t('Admin to‘lovni qo‘lda tekshiradi — odatda tez, ko‘pi bilan 24 soat ichida. PRO yoqilishi bilan botdan xabar keladi, bu oynani yopsangiz ham bo‘ladi.')}</p>
        </div>
      ) : (
        <>
          <p className="text-xs text-slate-300">{t('1. Shu kartaga aynan shu summani o‘tkazing (Click, Payme, Uzum yoki bank ilovasi orqali):')}</p>
          {row('Summa (aynan shuncha)', `${fmt(order.amount_uzs)} ${t("so'm")}`, String(order.amount_uzs))}
          {row('Humo karta', order.card_number.replace(/\s/g, '').replace(/(\d{4})(?=\d)/g, '$1 '), order.card_number.replace(/\s/g, ''))}
          {order.card_holder && <p className="text-[11px] text-slate-400">{t('Karta egasi:')} {order.card_holder}</p>}
          <p className="text-[11px] text-amber-300">⚠ {t('Summani yaxlitlamang: oxirgi raqamlar to‘lovingizni avtomatik topish uchun kerak.')}</p>
          <p className="text-xs text-slate-300 pt-1">{t('2. O‘tkazgandan keyin “To‘ladim” ni bosing va chek rasmini qo‘shing — admin ko‘pi bilan 24 soat ichida tekshirib, PRO ni yoqadi.')}</p>
          <input ref={fileRef} type="file" accept="image/*" className="hidden" onChange={(e) => setReceipt(e.target.files?.[0] ?? null)} />
          <button onClick={() => fileRef.current?.click()} className="w-full py-2 rounded-xl border border-dashed border-slate-700 text-xs text-slate-300 min-h-[44px]">
            {receipt ? `📎 ${receipt.name}` : `📷 ${t('Chek rasmini qo‘shish (ixtiyoriy)')}`}
          </button>
          <button onClick={paid} disabled={busy} className="w-full py-3 bg-lime-400 text-slate-950 font-black rounded-xl text-sm disabled:opacity-50 min-h-[48px]">
            {busy ? t('Yuborilmoqda…') : t('To‘ladim')}
          </button>
        </>
      )}
      {err && <p className="text-xs text-red-400">{err}</p>}
    </div>
  );
}
