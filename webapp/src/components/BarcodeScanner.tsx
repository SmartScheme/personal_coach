'use client';

import React, { useEffect, useRef, useState } from 'react';
import { ScanBarcode, X } from 'lucide-react';
import { api, apiPost, ApiError } from '@/lib/api';
import { shrinkImage } from '@/lib/image';
import { triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';
import { ProLink } from '@/components/ProLink';

interface Product { code: string; name: string; brand: string; per100: { kcal: number; protein_g: number; carbs_g: number; fats_g: number } }

// Do'kondagi mahsulot: kamera bilan shtrix-kod (qurilma qo'llasa) yoki raqamni qo'lda kiritish
// Har qanday koddan mahsulot raqami (GTIN): oddiy shtrix-kod, "Asl belgisi" DataMatrix/QR (GS1: 01 + 14 raqam),
// GS1 Digital Link havolasi (.../01/<gtin>/...). Mahsulot kodi bo'lmasa — null.
export function extractGtin(raw: string): string | null {
  const s = raw.trim().replace(/^\][A-Za-z]\d/, '');
  if (/^\d{8,14}$/.test(s)) return s.length === 14 && s.startsWith('0') ? s.slice(1) : s;
  const link = s.match(/\/01\/(\d{14}|\d{13}|\d{12}|\d{8})(?:\/|\?|$)/);
  const gs1 = s.match(/^\x1d?01(\d{14})/) || s.match(/\(01\)(\d{14})/);
  const g = (link?.[1] ?? gs1?.[1]) || null;
  return g && g.length === 14 && g.startsWith('0') ? g.slice(1) : g;
}

export function BarcodeScanner({ onAdded }: { onAdded: (meal: any) => void }) {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const [code, setCode] = useState('');
  const [product, setProduct] = useState<Product | null>(null);
  const [grams, setGrams] = useState('100');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [scanning, setScanning] = useState(false);
  const [notFound, setNotFound] = useState(false);
  const [limit, setLimit] = useState(false);
  const labelRef = useRef<HTMLInputElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const canScan = typeof navigator !== 'undefined' && !!navigator.mediaDevices?.getUserMedia;

  const lookup = async (c: string) => {
    setBusy(true);
    setErr('');
    setNotFound(false);
    setProduct(null);
    try {
      const r = await api(`/nutrition/barcode/${c}`);
      setProduct(r.product);
      triggerNotificationFeedback('success');
    } catch (e: any) {
      if (e instanceof ApiError && e.status === 404) setNotFound(true);
      setErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
    } finally {
      setBusy(false);
    }
  };

  // Kamera bilan skanerlash: Android'da o'rnatilgan BarcodeDetector (tez), iPhone va qolganlarida zxing (faqat kerak bo'lganda yuklanadi)
  useEffect(() => {
    if (!scanning) return;
    let cancelled = false;
    let stop = () => {};
    const found = (raw: string) => {
      if (cancelled) return;
      const value = extractGtin(raw);
      if (!value) return; // mahsulot kodi bo'lmagan QR (sayt havolasi va h.k.) — skanerlashda davom etamiz
      cancelled = true;
      stop();
      triggerHaptic('heavy');
      setCode(value);
      setScanning(false);
      lookup(value);
    };
    (async () => {
      try {
        const v = videoRef.current!;
        const Native = (window as any).BarcodeDetector;
        const nativeOk = Native && (await Native.getSupportedFormats?.().catch(() => []))?.includes('ean_13');
        if (nativeOk) {
          const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false });
          stop = () => stream.getTracks().forEach((tr) => tr.stop());
          if (cancelled) return stop();
          v.srcObject = stream;
          await v.play();
          const supported: string[] = (await Native.getSupportedFormats?.().catch(() => [])) ?? [];
          const det = new Native({ formats: ['ean_13', 'ean_8', 'upc_a', 'upc_e', 'qr_code', 'data_matrix', 'itf'].filter((f) => supported.includes(f)) });
          let raf = 0;
          const prevStop = stop;
          stop = () => { cancelAnimationFrame(raf); prevStop(); };
          const tick = async () => {
            if (cancelled) return;
            try {
              const r = await det.detect(v);
              if (r[0]?.rawValue) return found(r[0].rawValue);
            } catch {}
            raf = requestAnimationFrame(tick);
          };
          tick();
        } else {
          const [{ BrowserMultiFormatReader }, { BarcodeFormat, DecodeHintType }] = await Promise.all([import('@zxing/browser'), import('@zxing/library')]);
          const hints = new Map<any, any>([[DecodeHintType.POSSIBLE_FORMATS, [BarcodeFormat.EAN_13, BarcodeFormat.EAN_8, BarcodeFormat.UPC_A, BarcodeFormat.UPC_E, BarcodeFormat.QR_CODE, BarcodeFormat.DATA_MATRIX, BarcodeFormat.ITF]], [DecodeHintType.TRY_HARDER, true]]);
          const reader = new BrowserMultiFormatReader(hints);
          const controls = await reader.decodeFromConstraints({ video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false }, v, (res) => {
            if (res) found(res.getText());
          });
          stop = () => controls.stop();
          if (cancelled) stop();
        }
      } catch {
        if (cancelled) return;
        setScanning(false);
        setErr(t('Kamera ochilmadi. Shtrix-kod raqamini qo‘lda kiriting.'));
      }
    })();
    return () => {
      cancelled = true;
      stop();
    };
  }, [scanning]); // eslint-disable-line react-hooks/exhaustive-deps

  // Bazada yo'q mahsulot: qadoqdagi tarkib jadvalini AI o'qiydi (har qanday tilda)
  const readLabel = async (f: File) => {
    setBusy(true);
    setErr('');
    try {
      const fd = new FormData();
      fd.append('file', await shrinkImage(f, 1600, 0.9), 'label.jpg');
      const r = await api(`/nutrition/barcode/${code}/label`, { method: 'POST', body: fd });
      setProduct(r.product);
      setNotFound(false);
      triggerNotificationFeedback('success');
    } catch (e: any) {
      setErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
      setLimit(e?.status === 402);
    } finally {
      setBusy(false);
    }
  };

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
      {scanning && (
        <div className="relative">
          <video ref={videoRef} playsInline muted className="w-full h-48 object-cover rounded-xl bg-black" />
          <div className="absolute inset-x-6 top-1/2 h-0.5 bg-red-500/80 shadow-[0_0_8px_rgba(239,68,68,0.8)]" aria-hidden />
          <p className="absolute bottom-2 inset-x-0 text-center text-xs text-white/90">{t('Shtrix-kodni qizil chiziq ustiga to‘g‘rilang')}</p>
        </div>
      )}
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
      {limit && <ProLink />}
      {notFound && !product && (
        <>
          <input ref={labelRef} type="file" accept="image/*" capture="environment" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) readLabel(f); }} />
          <button onClick={() => labelRef.current?.click()} disabled={busy} className="w-full min-h-[48px] rounded-xl bg-lime-400 text-slate-950 text-sm font-black disabled:opacity-40">
            {busy ? t('O‘qilmoqda…') : `📸 ${t('Tarkib yorlig‘ini suratga olish')}`}
          </button>
          <p className="text-[11px] text-slate-500">{t('Qadoqdagi “Пищевая ценность / Nutrition Facts” jadvali. AI 100 g uchun KBJU ni o‘qiydi.')}</p>
        </>
      )}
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
