'use client';

import React, { useEffect, useRef, useState } from 'react';
import { Send } from 'lucide-react';
import { api, apiPost } from '@/lib/api';
import { triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';
import { ProLink } from '@/components/ProLink';

interface Msg {
  role: 'user' | 'assistant';
  content: string;
}

export default function ChatPage() {
  const { t } = useI18n();
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [limit, setLimit] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api('/chat/history').then((d) => setMsgs(d.messages)).catch(() => {});
    const ask = new URLSearchParams(window.location.search).get('ask'); // profildan "Murabbiy bilan o'zgartirish"
    if (ask) setText(ask.slice(0, 1000));
  }, []);
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [msgs, busy]);

  const send = async (preset?: string) => {
    const q = (preset ?? text).trim();
    if (!q || busy) return;
    triggerHaptic('light');
    setText('');
    setErr('');
    setBusy(true);
    setMsgs((m) => [...m, { role: 'user', content: q }]);
    try {
      const r = await apiPost('/chat/send', { text: q });
      setMsgs((m) => [...m, { role: 'assistant', content: r.reply }]);
      if (r.plan_updated) triggerNotificationFeedback('success');
    } catch (e: any) {
      setErr(e?.message || t('Xatolik. Qayta urinib ko‘ring.'));
      setLimit(e?.status === 402);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-col h-[calc(100vh-8rem)]">
      <h1 className="text-lg font-extrabold text-white mb-2">{t('Murabbiy bilan suhbat')}</h1>
      <div className="flex-1 overflow-y-auto space-y-2 pr-1">
        {msgs.length === 0 && (
          <div className="pt-6 space-y-3">
            <p className="text-sm text-slate-400 text-center">
              {t('Savol bering yoki rejani o‘zgartirishni so‘rang: mashq, kunlar, maqsad, jihoz. Murabbiy profilingizni biladi va rejani o‘zi yangilaydi.')}
            </p>
            {['Bugun nima yesam bo‘ladi?', 'Rejamdan shtanga bilan tortishni olib tashla, boshqasiga almashtir', 'Endi uyda faqat gantel bilan shug‘ullanaman, rejani moslab ber', 'Belim og‘riyapti, qaysi mashqlarni qilmasligim kerak?'].map((q) => (
              <button
                key={q}
                onClick={() => send(t(q))}
                className="w-full text-left text-sm text-slate-200 p-3.5 rounded-2xl bg-white/[0.04] border border-white/10 active:scale-[0.98] transition"
              >
                {t(q)}
              </button>
            ))}
          </div>
        )}
        {msgs.map((m, i) => (
          <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[85%] rounded-2xl px-3 py-2 text-sm whitespace-pre-wrap ${m.role === 'user' ? 'bg-lime-500 text-slate-950' : 'bg-slate-800 text-slate-100'}`}>
              {m.content}
            </div>
          </div>
        ))}
        {busy && <p className="text-xs text-slate-500">{t('Murabbiy yozmoqda…')}</p>}
        {err && <p className="text-xs text-red-400">{err}</p>}
        {limit && <ProLink />}
        <div ref={endRef} />
      </div>
      <form
        onSubmit={(e) => { e.preventDefault(); send(); }}
        className="flex gap-2 pt-2"
      >
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          maxLength={1000}
          placeholder={t('Xabar yozing…')}
          className="flex-1 bg-white/[0.04] border border-white/5 rounded-xl px-3 py-2.5 text-sm text-white placeholder:text-slate-600 outline-none focus:border-lime-500"
        />
        <button type="submit" disabled={busy || !text.trim()} aria-label={t('Yuborish')} className="px-3.5 rounded-xl bg-lime-500 text-slate-950 disabled:opacity-40 active:scale-95">
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
}
