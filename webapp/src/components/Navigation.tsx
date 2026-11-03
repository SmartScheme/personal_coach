'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { LayoutDashboard, Dumbbell, UtensilsCrossed, Swords, User, MessageCircle } from 'lucide-react';
import { triggerHaptic } from '@/lib/telegram';
import { useI18n } from '@/lib/i18n';

export const Navigation: React.FC = () => {
  const pathname = usePathname();
  const { t } = useI18n();

  const navItems = [
    { href: '/', label: 'Bosh sahifa', icon: LayoutDashboard },
    { href: '/workout', label: 'Zal Rejimi', icon: Dumbbell },
    { href: '/nutrition', label: 'Oshxona', icon: UtensilsCrossed },
    { href: '/arena', label: 'Arena 1v1', icon: Swords },
    { href: '/chat', label: 'Murabbiy', icon: MessageCircle },
    { href: '/profile', label: 'Profil', icon: User },
  ];

  return (
    <nav className="fixed bottom-0 left-0 right-0 max-w-md mx-auto bg-[#090d16]/95 border-t border-slate-800/80 p-2 backdrop-blur-xl flex justify-around items-center z-50">
      {navItems.map((item) => {
        const isActive = pathname === item.href;
        const Icon = item.icon;

        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={() => triggerHaptic('light')}
            className={`flex flex-col items-center gap-1 py-1 px-2.5 rounded-xl transition-all ${
              isActive
                ? 'text-emerald-400 font-bold scale-105'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Icon className={`w-5 h-5 ${isActive ? 'stroke-[2.5px]' : 'stroke-2'}`} />
            <span className="text-[10px] tracking-tight">{t(item.label)}</span>
          </Link>
        );
      })}
    </nav>
  );
};
