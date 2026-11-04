'use client';

import React, { useEffect, useRef, useState } from 'react';
import { X, SwitchCamera, CheckCircle2 } from 'lucide-react';
import { CUE_TEXT, Cue, RepTracker, type Pt } from '@/lib/pose';
import { triggerHaptic } from '@/lib/telegram';
import { apiBlobUrl } from '@/lib/api';

import { getCoachAudio } from '@/lib/coachAudio';
import { useI18n } from '@/lib/i18n';

// Model va WASM o'z domenimizdan (tashqi CDN mobil internetda ishonchsiz): scripts/copy-mediapipe.mjs
const WASM_URL = '/mediapipe/wasm';
const MODEL_URL = '/mediapipe/pose_landmarker_lite.task';
const BONES: [number, number][] = [[11, 13], [13, 15], [12, 14], [14, 16], [11, 12], [11, 23], [12, 24], [23, 24], [23, 25], [25, 27], [24, 26], [26, 28]];

// Qisqa ovozli signal: takror sanaldi (baland) yoki xato (past) — telefonga qaramasdan ham bilinadi
function beep(ctx: AudioContext | null, good: boolean) {
  if (!ctx) return;
  const o = ctx.createOscillator();
  const g = ctx.createGain();
  o.frequency.value = good ? 880 : 220;
  g.gain.setValueAtTime(0.15, ctx.currentTime);
  g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.18);
  o.connect(g).connect(ctx.destination);
  o.start();
  o.stop(ctx.currentTime + 0.2);
}

interface Props {
  exerciseId: string;
  exerciseName: string;
  targetReps: string;
  onClose: () => void;
  onSave: (reps: number) => void;
}

// Jonli texnika murabbiyi: kamera telefonning o'zida tahlil qilinadi, video hech qayerga yuborilmaydi
export function LiveCoach({ exerciseId, exerciseName, targetReps, onClose, onSave }: Props) {
  const { t, lang } = useI18n();
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const trackerRef = useRef(new RepTracker(exerciseId));
  // Ovoz konteksti tugma bosilgan paytda ochiladi (iPhone shunisiz ovoz chiqarmaydi) — getCoachAudio()
  const audioRef = useRef<AudioContext | null>(getCoachAudio());
  const [facing, setFacing] = useState<'user' | 'environment'>('user');
  const [status, setStatus] = useState<'loading' | 'countdown' | 'live' | 'error' | 'done'>('loading');
  const [error, setError] = useState('');
  const [count, setCount] = useState(3);
  const [view, setView] = useState({ reps: 0, good: 0, cue: null as Cue | null, progress: 0, visible: false, flash: null as null | boolean });

  useEffect(() => {
    let stream: MediaStream | null = null;
    let landmarker: any = null;
    let raf = 0;
    let cancelled = false;
    let lastSpoken = 0;
    let lastCue: Cue | null = null;

    const buffers = new Map<string, Promise<AudioBuffer | null>>();
    const loadCue = (text: string) => {
      if (!buffers.has(text)) {
        buffers.set(
          text,
          (async () => {
            const ctx = audioRef.current;
            const url = await apiBlobUrl(`/chat/tts?text=${encodeURIComponent(text)}`);
            if (!ctx || !url) return null;
            const buf = await (await fetch(url)).arrayBuffer();
            URL.revokeObjectURL(url);
            return ctx.decodeAudioData(buf);
          })().catch(() => null),
        );
      }
      return buffers.get(text)!;
    };
    const speak = async (text: string) => {
      const ctx = audioRef.current;
      const buf = await loadCue(text);
      if (!ctx || !buf || cancelled) return;
      const src = ctx.createBufferSource();
      src.buffer = buf;
      src.connect(ctx.destination);
      src.start();
    };

    const start = async () => {
      try {
        if (!navigator.mediaDevices?.getUserMedia) throw new Error('no-camera');
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: facing, width: { ideal: 640 }, height: { ideal: 480 } }, audio: false });
        if (cancelled) return;
        const video = videoRef.current!;
        video.srcObject = stream;
        await video.play();
        const { FilesetResolver, PoseLandmarker } = await import('@mediapipe/tasks-vision');
        const files = await FilesetResolver.forVisionTasks(WASM_URL);
        const make = (delegate: 'GPU' | 'CPU') =>
          PoseLandmarker.createFromOptions(files, { baseOptions: { modelAssetPath: MODEL_URL, delegate }, runningMode: 'VIDEO', numPoses: 1 });
        landmarker = await make('GPU').catch(() => make('CPU')); // ba'zi telefonlarda GPU yo'q
        if (cancelled) return;
        setStatus('countdown');
        for (let i = 3; i > 0; i--) {
          setCount(i);
          await new Promise((r) => setTimeout(r, 1000));
          if (cancelled) return;
        }
        setStatus('live');
        // Ko'rsatmalarni oldindan yuklab qo'yamiz — xato paytida ovoz kechikmasin
        (Object.keys(CUE_TEXT) as Cue[]).forEach((c) => loadCue(t(CUE_TEXT[c])));

        let lastTs = -1;
        const loop = () => {
          if (cancelled) return;
          const v = videoRef.current;
          const c = canvasRef.current;
          if (v && c && v.readyState >= 2) {
            const ts = performance.now();
            if (ts > lastTs) {
              lastTs = ts;
              const res = landmarker.detectForVideo(v, ts);
              const lm: Pt[] | undefined = res.landmarks?.[0];
              const r = trackerRef.current.update(lm, ts);
              // skelet: yashil — to'g'ri, qizil — xato, sariq — ko'rinmayapti
              c.width = v.videoWidth;
              c.height = v.videoHeight;
              const ctx = c.getContext('2d')!;
              ctx.clearRect(0, 0, c.width, c.height);
              if (lm) {
                const color = !r.visible ? '#facc15' : r.cue ? '#ef4444' : '#a3e635';
                ctx.lineWidth = 5;
                ctx.strokeStyle = color;
                ctx.fillStyle = color;
                for (const [a, b] of BONES) {
                  ctx.beginPath();
                  ctx.moveTo(lm[a].x * c.width, lm[a].y * c.height);
                  ctx.lineTo(lm[b].x * c.width, lm[b].y * c.height);
                  ctx.stroke();
                }
                for (const i of [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]) {
                  ctx.beginPath();
                  ctx.arc(lm[i].x * c.width, lm[i].y * c.height, 6, 0, Math.PI * 2);
                  ctx.fill();
                }
              }
              if (r.lastRep) {
                beep(audioRef.current, r.lastRep.good);
                triggerHaptic(r.lastRep.good ? 'light' : 'heavy');
              }
              // Ovozli ko'rsatma: Azure neyron ovozi (o'zbekcha ham), 3 soniyada ko'pi bilan bir marta
              if (r.cue && r.cue !== 'not_visible' && r.cue !== lastCue && ts - lastSpoken > 3000) {
                speak(t(CUE_TEXT[r.cue]));
                lastSpoken = ts;
              }
              lastCue = r.cue;
              setView({ reps: r.reps, good: r.goodReps, cue: r.cue, progress: r.progress, visible: r.visible, flash: r.lastRep ? r.lastRep.good : null });
            }
          }
          raf = requestAnimationFrame(loop);
        };
        loop();
      } catch (e: any) {
        if (cancelled) return;
        setStatus('error');
        setError(
          e?.name === 'NotAllowedError'
            ? t('Kameraga ruxsat berilmadi. Telegram sozlamalarida kameraga ruxsat bering yoki «videoga oling» usulidan foydalaning.')
            : e?.message === 'no-camera'
              ? t('Bu qurilmada jonli kamera ishlamaydi. «Videoga oling» usulidan foydalaning.')
              : t('Kamera yoki model yuklanmadi. Internetni tekshirib, qayta urinib ko‘ring.'),
        );
      }
    };
    start();
    return () => {
      cancelled = true;
      cancelAnimationFrame(raf);
      stream?.getTracks().forEach((tr) => tr.stop());
      try {
        landmarker?.close();
      } catch {}

    };
  }, [facing]); // eslint-disable-line react-hooks/exhaustive-deps

  const tracker = trackerRef.current;
  const issues = Object.entries(tracker.issueCounts).sort((a, b) => (b[1] ?? 0) - (a[1] ?? 0)) as [Cue, number][];
  const mirror = facing === 'user' ? 'scale-x-[-1]' : '';

  return (
    <div className="fixed inset-0 z-[70] bg-black flex flex-col max-w-md mx-auto">
      {/* kamera + skelet */}
      <div className="relative flex-1 overflow-hidden">
        <video ref={videoRef} playsInline muted className={`absolute inset-0 w-full h-full object-cover ${mirror}`} />
        <canvas ref={canvasRef} className={`absolute inset-0 w-full h-full object-cover ${mirror}`} />

        <div className="absolute top-0 inset-x-0 p-3 flex items-start justify-between bg-gradient-to-b from-black/70 to-transparent">
          <div className="min-w-0">
            <p className="text-xs text-slate-300">{t('Jonli texnika')}</p>
            <p className="text-sm font-black text-white truncate">{exerciseName}</p>
            <p className="text-[11px] text-slate-400">{t('Maqsad: {r} marta', { r: targetReps.replace('-', '–') })}</p>
          </div>
          <div className="flex gap-2">
            <button onClick={() => setFacing((f) => (f === 'user' ? 'environment' : 'user'))} aria-label={t('Kamerani almashtirish')} className="w-11 h-11 rounded-full bg-black/50 text-white flex items-center justify-center">
              <SwitchCamera className="w-5 h-5" />
            </button>
            <button onClick={onClose} aria-label={t('Yopish')} className="w-11 h-11 rounded-full bg-black/50 text-white flex items-center justify-center">
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {status === 'live' && (
          <>
            {/* takror sanagich */}
            <div className={`absolute top-20 right-3 rounded-3xl px-4 py-2 text-center transition ${view.flash === true ? 'bg-lime-400 text-slate-950' : view.flash === false ? 'bg-red-500 text-white' : 'bg-black/60 text-white'}`}>
              <span className="block text-5xl font-black leading-none">{view.reps}</span>
              <span className="text-[11px] font-bold">{t('to‘g‘ri: {g}', { g: view.good })}</span>
            </div>
            {/* chuqurlik indikatori */}
            <div className="absolute left-3 top-24 bottom-28 w-3 rounded-full bg-white/15 overflow-hidden flex flex-col justify-end">
              <div className="w-full bg-lime-400 transition-all duration-150" style={{ height: `${Math.round(view.progress * 100)}%` }} />
            </div>
          </>
        )}

        {(status === 'loading' || status === 'countdown') && (
          <div className="absolute inset-0 flex flex-col items-center justify-center text-center p-6 bg-black/50">
            {status === 'loading' ? (
              <>
                <div className="w-10 h-10 rounded-full border-4 border-lime-400 border-t-transparent animate-spin" />
                <p className="text-white font-bold mt-4">{t('Kamera va model yuklanmoqda…')}</p>
                <p className="text-xs text-slate-400 mt-1">{t('Birinchi marta ~5 MB yuklanadi. Video telefoningizdan chiqmaydi.')}</p>
              </>
            ) : (
              <>
                <span className="text-8xl font-black text-lime-400">{count}</span>
                <p className="text-white font-bold mt-2">{t('Telefonni yon tomonga qo‘ying va joyingizga turing')}</p>
              </>
            )}
          </div>
        )}

        {status === 'error' && (
          <div className="absolute inset-0 flex flex-col items-center justify-center text-center p-6 bg-black/80 space-y-4">
            <p className="text-white">{error}</p>
            <button onClick={onClose} className="min-h-[48px] px-6 rounded-2xl bg-white/10 text-white font-bold">{t('Yopish')}</button>
          </div>
        )}

        {status === 'live' && view.cue && (
          <div className={`absolute bottom-3 inset-x-3 rounded-2xl p-3 text-center font-bold ${view.cue === 'not_visible' ? 'bg-amber-400 text-slate-950' : 'bg-red-500 text-white'}`}>
            {t(CUE_TEXT[view.cue])}
          </div>
        )}
        {status === 'live' && !view.cue && view.visible && (
          <div className="absolute bottom-3 inset-x-3 rounded-2xl p-3 text-center font-bold bg-lime-400/90 text-slate-950">{t('Zo‘r, texnika to‘g‘ri — davom eting!')}</div>
        )}
      </div>

      {/* pastki panel */}
      <div className="p-3 pb-[max(env(safe-area-inset-bottom),0.75rem)] bg-[#07090f] border-t border-white/10">
        {status !== 'done' ? (
          <button
            onClick={() => setStatus('done')}
            disabled={status !== 'live'}
            className="w-full min-h-[54px] rounded-2xl bg-lime-400 text-slate-950 font-black disabled:opacity-40 active:scale-[0.98]"
          >
            {t('Setni tugatdim')}
          </button>
        ) : (
          <div className="space-y-3">
            <p className="text-white font-black text-lg">
              {t('{n} marta bajarildi, {g} tasi to‘g‘ri', { n: tracker.reps, g: tracker.goodReps })}
            </p>
            {issues.length > 0 ? (
              <ul className="space-y-1.5">
                {issues.slice(0, 3).map(([cue, n]) => (
                  <li key={cue} className="text-xs text-slate-200 bg-white/[0.06] rounded-xl p-2">
                    ⚠ {t(CUE_TEXT[cue])} <span className="text-slate-500">({n}×)</span>
                  </li>
                ))}
              </ul>
            ) : tracker.reps > 0 ? (
              <p className="text-sm text-lime-300 flex items-center gap-1.5"><CheckCircle2 className="w-4 h-4" /> {t('Hamma takrorlar to‘g‘ri bajarildi!')}</p>
            ) : null}
            <div className="grid grid-cols-2 gap-2">
              <button onClick={onClose} className="min-h-[50px] rounded-2xl bg-white/10 text-white font-bold">{t('Yopish')}</button>
              <button
                onClick={() => onSave(tracker.reps)}
                disabled={tracker.reps === 0}
                className="min-h-[50px] rounded-2xl bg-lime-400 text-slate-950 font-black disabled:opacity-40"
              >
                {t('Setga yozish ({n})', { n: tracker.reps })}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
