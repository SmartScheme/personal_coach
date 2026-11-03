'use client';

import React, { useRef, useState } from 'react';
import { Camera, Sparkles, X } from 'lucide-react';
import { api } from '@/lib/api';
import { triggerHaptic } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';
import { muscleLabel } from '@/lib/muscles';

export interface InspirationResult {
  archetype_id: string;
  focus_muscles: string[];
  summary: string;
}

// Katta rasmni yuklashdan oldin kichraytiramiz (tez yuklanadi, 5 MB limitga tushmaydi)
async function shrink(file: File): Promise<Blob> {
  const bmp = await createImageBitmap(file);
  const scale = Math.min(1, 1024 / Math.max(bmp.width, bmp.height));
  const c = document.createElement('canvas');
  c.width = Math.round(bmp.width * scale);
  c.height = Math.round(bmp.height * scale);
  c.getContext('2d')!.drawImage(bmp, 0, 0, c.width, c.height);
  return new Promise((res, rej) => c.toBlob((b) => (b ? res(b) : rej(new Error('image'))), 'image/jpeg', 0.85));
}

// "Kimga o'xshamoqchisiz?" — personaj/sportchi nomi yoki namuna rasm -> AI maqsadni belgilaydi
export function InspirationCard({ onDone }: { onDone: (r: InspirationResult) => void }) {
  const { t } = useI18n();
  const [text, setText] = useState('');
  const [photo, setPhoto] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [result, setResult] = useState<InspirationResult | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const submit = async () => {
    if (busy || (!text.trim() && !photo)) return;
    triggerHaptic('medium');
    setBusy(true);
    setErr('');
    try {
      const fd = new FormData();
      if (text.trim()) fd.append('text', text.trim());
      if (photo) fd.append('file', await shrink(photo), 'ref.jpg');
      const r: InspirationResult = await api('/users/inspiration', { method: 'POST', body: fd });
      setResult(r);
      onDone(r);
    } catch (e: any) {
      setErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 space-y-3">
      <div>
        <span className="text-[11px] font-bold text-emerald-400 uppercase tracking-wider flex items-center gap-1">
          <Sparkles className="w-3.5 h-3.5" /> {t('Ilhomdan maqsad qo‘yish')}
        </span>
        <p className="text-xs text-slate-400 mt-1">
          {t('Kimga o‘xshamoqchisiz? Personaj, aktyor yoki sportchi nomini yozing, yoki xohlagan ko‘rinishdagi rasmni yuklang.')}
        </p>
      </div>
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        maxLength={500}
        rows={2}
        placeholder={t('Masalan: Baki Hanma, Brad Pitt (Fight Club), Chris Bumstead…')}
        className="w-full bg-slate-950 border border-slate-800 rounded-xl p-2.5 text-sm text-white placeholder:text-slate-600 outline-none focus:border-emerald-500"
      />
      <div className="flex items-center gap-2">
        <input ref={fileRef} type="file" accept="image/*" hidden onChange={(e) => setPhoto(e.target.files?.[0] ?? null)} />
        <button onClick={() => fileRef.current?.click()} className="flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-700 text-xs text-slate-200 active:scale-95">
          <Camera className="w-4 h-4" /> {photo ? t('Rasm tanlandi') : t('Namuna rasm')}
        </button>
        {photo && (
          <button onClick={() => { setPhoto(null); if (fileRef.current) fileRef.current.value = ''; }} aria-label="remove" className="p-1.5 rounded-lg text-slate-400">
            <X className="w-4 h-4" />
          </button>
        )}
        <button
          onClick={submit}
          disabled={busy || (!text.trim() && !photo)}
          className="ml-auto px-4 py-2 rounded-xl bg-emerald-500 text-slate-950 text-xs font-black disabled:opacity-40 active:scale-95"
        >
          {busy ? t('Tahlil qilinmoqda…') : t('Maqsadni aniqlash')}
        </button>
      </div>
      <p className="text-[10px] text-slate-500">{t('Rasm saqlanmaydi: faqat tahlil uchun vaqtincha ishlatiladi.')}</p>
      {err && <p className="text-xs text-red-400">{err}</p>}
      {result && (
        <div className="rounded-xl bg-emerald-950/30 border border-emerald-500/30 p-3 text-xs text-slate-200 space-y-1">
          <p>{result.summary}</p>
          {result.focus_muscles.length > 0 && (
            <p className="text-emerald-400 font-semibold">
              {t('Urg‘u:')} {result.focus_muscles.map((m) => muscleLabel(m, t)).join(', ')}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
