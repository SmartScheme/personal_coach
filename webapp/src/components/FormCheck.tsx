'use client';

import React, { useRef, useState } from 'react';
import { Video, ShieldAlert, CheckCircle2, AlertTriangle, HelpCircle } from 'lucide-react';
import { api } from '@/lib/api';
import { triggerHaptic } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

interface Result {
  verdict: 'good' | 'fix' | 'unsafe' | 'unclear';
  score: number;
  good_points: string[];
  issues: string[];
  fixes: string[];
  summary: string;
}

const FRAMES = 6;

// Videodan teng oraliqda kadrlar olamiz (brauzerda): video serverga yuborilmaydi, faqat kichik kadrlar
async function extractFrames(file: File): Promise<Blob[]> {
  const url = URL.createObjectURL(file);
  try {
    const video = document.createElement('video');
    video.muted = true;
    video.playsInline = true;
    video.src = url;
    await new Promise<void>((res, rej) => {
      video.onloadedmetadata = () => res();
      video.onerror = () => rej(new Error('video'));
    });
    const duration = Math.min(video.duration || 0, 60);
    if (!duration) throw new Error('video');
    const scale = Math.min(1, 640 / Math.max(video.videoWidth, video.videoHeight));
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(video.videoWidth * scale);
    canvas.height = Math.round(video.videoHeight * scale);
    const ctx = canvas.getContext('2d')!;
    const out: Blob[] = [];
    for (let i = 0; i < FRAMES; i++) {
      video.currentTime = (duration * (i + 0.5)) / FRAMES;
      await new Promise<void>((res) => (video.onseeked = () => res()));
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
      out.push(await new Promise<Blob>((res, rej) => canvas.toBlob((b) => (b ? res(b) : rej(new Error('frame'))), 'image/jpeg', 0.8)));
    }
    return out;
  } finally {
    URL.revokeObjectURL(url);
  }
}

const VERDICT = {
  good: { icon: CheckCircle2, color: 'text-lime-300 border-lime-400/40 bg-lime-400/10', title: 'Texnika yaxshi' },
  fix: { icon: AlertTriangle, color: 'text-amber-300 border-amber-400/40 bg-amber-400/10', title: 'Kichik tuzatishlar kerak' },
  unsafe: { icon: ShieldAlert, color: 'text-red-300 border-red-400/40 bg-red-500/10', title: 'Xavfli: vaznni kamaytiring' },
  unclear: { icon: HelpCircle, color: 'text-slate-300 border-white/15 bg-white/[0.04]', title: 'Videoda mashq aniq ko‘rinmadi' },
};

export function FormCheck({ exerciseId }: { exerciseId: string }) {
  const { t } = useI18n();
  const ref = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [result, setResult] = useState<Result | null>(null);

  const onFile = async (file: File | undefined) => {
    if (!file) return;
    triggerHaptic('medium');
    setBusy(true);
    setErr('');
    setResult(null);
    try {
      const frames = await extractFrames(file);
      const fd = new FormData();
      fd.append('exercise_id', exerciseId);
      frames.forEach((b, i) => fd.append('frames', b, `f${i}.jpg`));
      const r = await api('/workouts/form-check', { method: 'POST', body: fd });
      setResult(r.result);
    } catch (e: any) {
      setErr(e?.message === 'video' ? t('Videoni o‘qib bo‘lmadi. Boshqa video yoki qisqaroq (10–30 s) yozib ko‘ring.') : e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
    } finally {
      setBusy(false);
      if (ref.current) ref.current.value = '';
    }
  };

  const v = result ? VERDICT[result.verdict] : null;

  return (
    <div className="space-y-2">
      <input ref={ref} type="file" accept="video/*" capture="environment" hidden onChange={(e) => onFile(e.target.files?.[0])} />
      <button
        onClick={() => ref.current?.click()}
        disabled={busy}
        className="w-full min-h-[48px] rounded-2xl border border-sky-400/30 bg-sky-400/10 text-sky-200 text-sm font-bold flex items-center justify-center gap-2 active:scale-[0.98] disabled:opacity-50"
      >
        <Video className="w-4 h-4" /> {busy ? t('Video tahlil qilinmoqda…') : t('Texnikani tekshirish (1 setni videoga oling)')}
      </button>
      {!result && !busy && <p className="text-[11px] text-slate-500 text-center">{t('Telefonni yon tomondan, butun tanangiz ko‘rinadigan qilib qo‘ying. Video saqlanmaydi.')}</p>}
      {err && <p className="text-xs text-red-400 text-center">{err}</p>}
      {result && v && (
        <div className={`rounded-2xl border p-3 space-y-2 ${v.color}`}>
          <div className="flex items-center gap-2 font-black">
            <v.icon className="w-5 h-5" /> {t(v.title)}
            {result.verdict !== 'unclear' && <span className="ml-auto text-sm">{result.score}/10</span>}
          </div>
          <p className="text-sm text-slate-200">{result.summary}</p>
          {result.good_points.length > 0 && (
            <ul className="text-xs text-slate-300 space-y-1">
              {result.good_points.map((g) => <li key={g}>✓ {g}</li>)}
            </ul>
          )}
          {result.issues.map((issue, i) => (
            <div key={issue} className="text-xs bg-slate-950/40 rounded-xl p-2">
              <p className="text-white font-semibold">⚠ {issue}</p>
              {result.fixes[i] && <p className="text-slate-300 mt-0.5">→ {result.fixes[i]}</p>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
