'use client';

import React, { useState } from 'react';
import { Trash2 } from 'lucide-react';
import { api } from '@/lib/api';
import { getTelegramWebApp, triggerNotificationFeedback } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

const WORD = "O'CHIRISH";

// Hisobni butunlay o'chirish: tasodifan bosilmasligi uchun so'zni yozish talab qilinadi
export function DeleteAccount() {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [err, setErr] = useState('');

  const remove = async () => {
    setBusy(true);
    setErr('');
    try {
      await api('/users/me?confirm=DELETE', { method: 'DELETE' });
      triggerNotificationFeedback('success');
      setDone(true);
      setTimeout(() => getTelegramWebApp()?.close?.(), 2500);
    } catch (e: any) {
      setErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
    } finally {
      setBusy(false);
    }
  };

  if (done) return <p className="text-sm text-lime-300 text-center p-4">{t('Hisobingiz va barcha ma’lumotlaringiz o‘chirildi.')}</p>;

  return (
    <div className="rounded-3xl border border-red-500/20 p-4 space-y-2">
      {!open ? (
        <button onClick={() => setOpen(true)} className="w-full min-h-[44px] text-sm font-bold text-red-300 flex items-center justify-center gap-2">
          <Trash2 className="w-4 h-4" /> {t('Hisobni o‘chirish')}
        </button>
      ) : (
        <>
          <p className="text-sm text-slate-200">{t('Barcha ma’lumotlar (profil, mashqlar, ovqatlar, rasmlar, suhbat) butunlay o‘chiriladi. Buni qaytarib bo‘lmaydi.')}</p>
          <p className="text-xs text-slate-400">{t('Tasdiqlash uchun {w} deb yozing:', { w: WORD })}</p>
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            className="w-full min-h-[44px] bg-slate-950 border border-red-500/30 rounded-xl px-3 text-white outline-none"
            autoCapitalize="characters"
          />
          {err && <p className="text-xs text-red-400">{err}</p>}
          <div className="grid grid-cols-2 gap-2">
            <button onClick={() => { setOpen(false); setText(''); }} className="min-h-[44px] rounded-xl bg-white/10 text-white text-sm font-bold">{t('Bekor qilish')}</button>
            <button
              onClick={remove}
              disabled={text.trim().toUpperCase().replace(/[‘’`]/g, "'") !== WORD || busy}
              className="min-h-[44px] rounded-xl bg-red-500 text-white text-sm font-black disabled:opacity-40"
            >
              {busy ? t('O‘chirilmoqda…') : t('Butunlay o‘chirish')}
            </button>
          </div>
        </>
      )}
    </div>
  );
}
