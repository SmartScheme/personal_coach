'use client';

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { api } from '@/lib/api';
import { getTelegramWebApp } from '@/lib/telegram';
import { TRANSLATIONS } from '@/lib/translations';

export type Lang = 'uz' | 'ru' | 'en';
const LANGS: Lang[] = ['uz', 'ru', 'en'];
const STORAGE_KEY = 'peak_lang';

const fromTelegram = (): Lang => {
  const code = getTelegramWebApp()?.initDataUnsafe?.user?.language_code as string | undefined;
  if (code && ['ru', 'be', 'kk'].includes(code)) return 'ru';
  if (code === 'en') return 'en';
  return 'uz';
};

interface Ctx {
  lang: Lang;
  setLang: (l: Lang) => void;
  // Kalit — o'zbekcha matn; boshqa tilda lug'atdan olinadi, topilmasa o'zbekcha qoladi
  t: (uz: string, vars?: Record<string, string | number>) => string;
}

const I18nContext = createContext<Ctx>({ lang: 'uz', setLang: () => {}, t: (s) => s });

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>('uz');
  const userChose = React.useRef(false); // foydalanuvchi tilni qo'lda almashtirgan bo'lsa, kech kelgan profil javobi uni bosib ketmasin

  const setLang = useCallback((l: Lang) => {
    userChose.current = true;
    setLangState(l);
    try {
      localStorage.setItem(STORAGE_KEY, l);
    } catch {}
    document.documentElement.lang = l;
  }, []);

  useEffect(() => {
    let stored: string | null = null;
    try {
      stored = localStorage.getItem(STORAGE_KEY);
    } catch {}
    setLangState(LANGS.includes(stored as Lang) ? (stored as Lang) : fromTelegram());
    // Saqlangan til (profil) ustuvor: bot va Mini App bir xil tilda bo'lsin
    api('/users/profile')
      .then((p) => {
        if (!userChose.current && LANGS.includes(p.user.lang)) setLangState(p.user.lang);
        try {
          if (!userChose.current) localStorage.setItem(STORAGE_KEY, p.user.lang);
        } catch {}
      })
      .catch(() => {});
  }, [setLang]);

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  const t = useCallback(
    (uz: string, vars?: Record<string, string | number>) => {
      let s = lang === 'uz' ? uz : TRANSLATIONS[lang]?.[uz] ?? uz;
      if (vars) for (const [k, v] of Object.entries(vars)) s = s.split(`{${k}}`).join(String(v));
      return s;
    },
    [lang],
  );

  const value = useMemo(() => ({ lang, setLang, t }), [lang, setLang, t]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export const useI18n = () => useContext(I18nContext);
