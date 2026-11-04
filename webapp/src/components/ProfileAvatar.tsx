'use client';

import React, { useEffect, useRef, useState } from 'react';
import { Camera } from 'lucide-react';
import { api, apiBlobUrl } from '@/lib/api';
import { shrinkImage } from '@/lib/image';
import { triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

// Profil rasmi: bosilsa yangi rasm tanlanadi (serverda 320 px, metadata'siz saqlanadi)
export function ProfileAvatar({ hasAvatar }: { hasAvatar: boolean }) {
  const { t } = useI18n();
  const [src, setSrc] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const ref = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!hasAvatar) return;
    let url: string | null = null;
    apiBlobUrl('/users/avatar').then((u) => { url = u; setSrc(u); }).catch(() => {});
    return () => { if (url) URL.revokeObjectURL(url); };
  }, [hasAvatar]);

  const upload = async (file?: File) => {
    if (!file) return;
    triggerHaptic('medium');
    setBusy(true);
    try {
      const fd = new FormData();
      fd.append('file', await shrinkImage(file, 640), 'avatar.jpg');
      await api('/users/avatar', { method: 'POST', body: fd });
      const u = await apiBlobUrl('/users/avatar');
      setSrc((old) => { if (old) URL.revokeObjectURL(old); return u; });
      triggerNotificationFeedback('success');
    } catch {
      triggerNotificationFeedback('error');
    } finally {
      setBusy(false);
      if (ref.current) ref.current.value = '';
    }
  };

  return (
    <button onClick={() => ref.current?.click()} className="relative w-16 h-16 shrink-0 active:scale-95" aria-label={t('Profil rasmini o‘zgartirish')}>
      <input ref={ref} type="file" accept="image/*" hidden onChange={(e) => upload(e.target.files?.[0])} />
      {src ? (
        <img src={src} alt="" className="w-16 h-16 rounded-2xl object-cover border border-white/10" />
      ) : (
        <span className="w-16 h-16 rounded-2xl bg-gradient-to-tr from-lime-500 to-emerald-400 flex items-center justify-center text-2xl">⚡️</span>
      )}
      <span className={`absolute -bottom-1 -right-1 w-7 h-7 rounded-full bg-slate-900 border border-white/15 flex items-center justify-center ${busy ? 'animate-pulse' : ''}`}>
        <Camera className="w-3.5 h-3.5 text-lime-300" />
      </span>
    </button>
  );
}
