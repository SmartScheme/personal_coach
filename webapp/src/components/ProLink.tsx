'use client';

import React from 'react';
import Link from 'next/link';
import { Crown } from 'lucide-react';
import { useI18n } from '@/lib/i18n';

// Bepul limit tugaganda (402) xato matni ostida: PRO oynasini to'g'ridan-to'g'ri ochadi
export function ProLink() {
  const { t } = useI18n();
  return (
    <Link href="/profile?pro=1" className="mt-1 inline-flex items-center gap-1.5 px-4 min-h-[40px] rounded-xl bg-amber-400 text-slate-950 font-extrabold text-xs">
      <Crown className="w-4 h-4" /> {t('PRO ni ochish')}
    </Link>
  );
}
