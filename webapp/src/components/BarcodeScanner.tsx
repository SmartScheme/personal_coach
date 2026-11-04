'use client';

import React, { useEffect, useRef, useState } from 'react';
import { ScanBarcode, X } from 'lucide-react';
import { api, apiPost } from '@/lib/api';
import { triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

interface Product { code: string; name: string; brand: string; per100: { kcal: number; protein_g: number; carbs_g: number; fats_g: number } }

// Do'kondagi mahsulot: kamera bilan shtrix-kod (qurilma qo'llasa) yoki raqamni qo'lda kiritish
export function BarcodeScanner({ onAdded }: { onAdded: (meal: any) => void }) {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const [code, setCode] = useState('');
  const [product, setProduct] = useState<Product | null>(null);
  const [grams, setGrams] = useState('100');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [scanning, setScanning] = useState(false);
  const videoRef = useRef<HTMLVideoElement>(null);
  const canScan = typeof window !== 'undefined' && 'BarcodeDetector' in window;

  const lookup = async (c: string) => {
    setBusy(true);
    setErr('');
    setProduct(null);
    try {
      const r = await api(`/nutrition/barcode/${c}`);
      setProduct(r.product);
      triggerNotificationFeedback('success');
    } catch (e: any) {
      setErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
    } finally {
      setBusy(false);
    }
  };

  // Kamera bilan skanerlash (Android Chrome'da BarcodeDetector bor; iPhone'da raqam qo'lda kiritiladi)
  useEffect(() => {
    if (!scanning) return;
    let stream: MediaStream | null = null;
    let raf = 0;
    let stopped = false;
    (async () => {
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' }, audio: false });
        const v = videoRef.current!;
        v.srcObject = stream;
        await v.play();
        const det = new (window as any).BarcodeDetector({ formats: ['ean_13', 'ean_8', 'upc_a', 'upc_e'] });
        const tick = async () => {
          if (stopped) return;
          try {
            const found = await det.detect(v);
            if (found[0]?.rawValue) {
              triggerHaptic('heavy');
              setCode(found[0].rawValue);
              setScanning(false);
              lookup(found[0].rawValue);
              return;
            }
          } catch {}
          raf = requestAnimationFrame(tick);
        };
        tick();
      } catch {
        setScanning(false);
        setErr(t('Kamera ochilmadi. Shtrix-kod raqamini qo‘lda kiriting.'));
      }
    })();
    return () => {
      stopped = true;
      cancelAnimationFrame(raf);
      stream?.getTracks().forEach((tr) => tr.stop());
    };
  }, [scanning]); // eslint-disable-line react-hooks/exhaustive-deps

  const add = async () => {
    if (!product) return;
    setBusy(true);
    try {
      const r = await apiPost('/nutrition/log-product', { code: product.code, grams: parseFloat(grams.replace(',', '.')) || 100 });
      onAdded(r.meal);
      triggerNotificationFeedback('success');
      setOpen(false);
      setProduct(null);
      setCode('');
    } catch (e: any) {
      setErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
    } finally {
      setBusy(false);
    }
  };

  if (!open)
    return (
      <button onClick={() => setOpen(true)} className="w-full min-h-[48px] rounded-2xl border border-white/10 bg-white/[0.03] text-sm font-bold text-slate-200 flex items-center justify-center gap-2 active:scale-[0.98]">
        <ScanBarcode className="w-5 h-5" /> {t('Do‘kon mahsuloti (shtrix-kod)')}
      </button>
    );

  const g = parseFloat(grams.replace(',', '.')) || 0;
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-3 space-y-3">
      <div className="flex items-center justify-between">
        <span className="text-sm font-bold text-white flex items-center gap-1.5"><ScanBarcode className="w-4 h-4" /> {t('Shtrix-kod')}</span>
        <button onClick={() => { setOpen(false); setScanning(false); }} aria-label={t('Yopish')} className="w-9 h-9 flex items-center justify-center text-slate-400"><X className="w-4 h-4" /></button>
      </div>
      {scanning && <video ref={videoRef} playsInline muted className="w-full h-44 object-cover rounded-xl bg-black" />}
      <div className="flex gap-2">
        <input
          inputMode="numeric"
          value={code}
          onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 14))}
          placeholder={t('Shtrix-kod raqami')}
          className="flex-1 min-h-[44px] bg-slate-950 border border-white/10 rounded-xl px-3 text-white outline-none focus:border-lime-400"
        />
        <button onClick={() => lookup(code)} disabled={code.length < 8 || busy} className="min-h-[44px] px-3 rounded-xl bg-lime-400 text-slate-950 text-sm font-black disabled:opacity-40">{t('Topish')}</button>
      </div>
      {canScan && !scanning && (
        <button onClick={() => { setErr(''); setScanning(true); }} className="w-full min-h-[44px] rounded-xl bg-white/[0.06] text-white text-sm font-bold">📷 {t('Kamera bilan skanerlash')}</button>
      )}
      {err && <p className="text-xs text-amber-300">{err}</p>}
      {product && (
        <div className="rounded-xl bg-lime-400/10 border border-lime-400/30 p-3 space-y-2">
          <p className="text-sm font-bold text-white">{product.name}{product.brand ? <span className="text-slate-400 font-normal"> · {product.brand}</span> : null}</p>
          <p className="text-xs text-slate-400">{t('100 g da:')} {product.per100.kcal} {t('kkal')} · {product.per100.protein_g} g {t('oqsil')}</p>
          <div className="flex items-center gap-2">
            <input inputMode="decimal" value={grams} onChange={(e) => setGrams(e.target.value.replace(/[^0-9.,]/g, '').slice(0, 5))} className="w-20 min-h-[44px] bg-slate-950 border border-white/10 rounded-xl text-center text-white font-bold outline-none" />
            <span className="text-sm text-slate-300">g = <strong className="text-white">{Math.round(product.per100.kcal * g / 100)} {t('kkal')}</strong></span>
            <button onClick={add} disabled={busy || !g} className="ml-auto min-h-[44px] px-4 rounded-xl bg-lime-400 text-slate-950 text-sm font-black disabled:opacity-40">{t('Qo‘shish')}</button>
          </div>
        </div>
      )}
    </div>
  );
}
