'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Home, Dumbbell, UtensilsCrossed, MessageCircle, User } from 'lucide-react';
import { triggerHaptic } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

// 5 ta asosiy bo'lim: bir so'zli nom, katta bosish maydoni (kamida 56px balandlik)
const NAV_ITEMS = [
  { href: '/', label: 'Bugun', icon: Home },
  { href: '/workout', label: 'Mashq', icon: Dumbbell },
  { href: '/nutrition', label: 'Ovqat', icon: UtensilsCrossed },
  { href: '/chat', label: 'Murabbiy', icon: MessageCircle },
  { href: '/profile', label: 'Profil', icon: User },
];

export const Navigation: React.FC = () => {
  const pathname = usePathname();
  const { t } = useI18n();

  return (
    <nav
      aria-label={t('Asosiy menyu')}
      className="fixed bottom-0 left-0 right-0 max-w-md mx-auto z-50 bg-[#07090f]/95 backdrop-blur-xl border-t border-white/5 px-2 pt-1.5 pb-[max(env(safe-area-inset-bottom),0.5rem)]"
    >
      <ul className="flex items-stretch">
        {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
          const active = href === '/' ? pathname === '/' : pathname.startsWith(href);
          return (
            <li key={href} className="flex-1">
              <Link
                href={href}
                onClick={() => triggerHaptic('light')}
                aria-current={active ? 'page' : undefined}
                className="flex flex-col items-center justify-center gap-1 min-h-[56px] rounded-2xl active:scale-95 transition"
              >
                <span className={`flex items-center justify-center w-12 h-8 rounded-full transition ${active ? 'bg-lime-400 text-slate-950' : 'text-slate-400'}`}>
                  <Icon className="w-[22px] h-[22px]" strokeWidth={active ? 2.5 : 2} />
                </span>
                <span className={`text-[11px] leading-none ${active ? 'text-white font-bold' : 'text-slate-400 font-medium'}`}>{t(label)}</span>
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
};
