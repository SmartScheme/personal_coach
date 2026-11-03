'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { Share2, Users } from 'lucide-react';
import { api } from '@/lib/api';
import { getTelegramWebApp, triggerHaptic } from '@/lib/telegram';
import { ErrorCard } from '@/components/ErrorCard';
import { useI18n } from '@/lib/i18n';

interface Student {
  name: string;
  username: string | null;
  streak: number;
  days_since_active: number | null;
  is_pro: boolean;
  tier: string;
}

export default function CoachPage() {
  const { t } = useI18n();
  const [data, setData] = useState<{ invite_link: string; max_students: number; students: Student[] } | null>(null);
  const [error, setError] = useState<unknown>(null);

  const load = useCallback(() => {
    setError(null);
    api('/coach/students').then(setData).catch(setError);
  }, []);
  useEffect(load, [load]);

  const share = () => {
    if (!data) return;
    triggerHaptic('medium');
    const link = `https://t.me/share/url?url=${encodeURIComponent(data.invite_link)}&text=${encodeURIComponent(t("Men bilan mashq qil: trenerim kabinetiga qo'shil 💪"))}`;
    const tg = getTelegramWebApp();
    if (tg?.openTelegramLink) tg.openTelegramLink(link);
    else window.open(link, '_blank');
  };

  if (error) return <ErrorCard error={error} onRetry={load} />;
  if (!data) return <p className="text-center text-sm text-slate-400 pt-10">{t('Yuklanmoqda…')}</p>;

  const dot = (d: number | null) => (d === null ? 'bg-slate-600' : d <= 1 ? 'bg-emerald-500' : d <= 3 ? 'bg-amber-400' : 'bg-rose-500');

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <span className="text-xs uppercase tracking-wider font-bold text-emerald-400">{t('Trener kabineti')}</span>
          <h1 className="text-xl font-extrabold text-white">
            {t('Shogirdlar')} {data.students.length}/{data.max_students}
          </h1>
        </div>
        <Users className="w-6 h-6 text-emerald-400" />
      </div>

      <button
        onClick={share}
        className="w-full py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-xl text-xs font-bold flex items-center justify-center gap-2 active:scale-95 transition"
      >
        <Share2 className="w-4 h-4 text-emerald-400" />
        {t('Shogirdlar uchun havolani yuborish')}
      </button>

      {data.students.length === 0 ? (
        <p className="text-xs text-slate-400">{t("Hali shogird yo'q. Havolani yuboring — qo'shilganlar shu yerda ko'rinadi.")}</p>
      ) : (
        <div className="space-y-2">
          {data.students.map((s, i) => (
            <div key={i} className="bg-slate-900 border border-slate-800 rounded-xl p-3 flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <span className={`w-2.5 h-2.5 rounded-full ${dot(s.days_since_active)}`} />
                <div>
                  <p className="text-sm font-bold text-white">{s.name}</p>
                  <p className="text-[10px] text-slate-400 capitalize">
                    {s.tier} {s.is_pro ? '• PRO' : ''}
                  </p>
                </div>
              </div>
              <span className="text-xs font-bold text-amber-400">🔥 {s.streak}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
