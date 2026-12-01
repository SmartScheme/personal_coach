'use client';

// Telegram Mini App SDK yordamchi moduli
export const getTelegramWebApp = () => {
  if (typeof window !== 'undefined' && (window as any).Telegram?.WebApp) {
    return (window as any).Telegram.WebApp;
  }
  return null;
};

export const triggerHaptic = (style: 'light' | 'medium' | 'heavy' | 'rigid' | 'soft' = 'medium') => {
  const tg = getTelegramWebApp();
  if (tg?.HapticFeedback) {
    tg.HapticFeedback.impactOccurred(style);
  }
};

export const triggerNotificationFeedback = (type: 'error' | 'success' | 'warning') => {
  const tg = getTelegramWebApp();
  if (tg?.HapticFeedback) {
    tg.HapticFeedback.notificationOccurred(type);
  }
};

// Tasdiqlash: Telegram'ning o'z oynasi. window.confirm Telegram WebView'da bloklanadi yoki ilovani qotiradi (jonli testda topildi)
export const askConfirm = (message: string): Promise<boolean> => {
  const tg = getTelegramWebApp();
  if (tg?.showConfirm && tg.isVersionAtLeast?.('6.2')) {
    return new Promise((resolve) => {
      try {
        tg.showConfirm(message, (ok: boolean) => resolve(!!ok));
      } catch {
        resolve(window.confirm(message));
      }
    });
  }
  return Promise.resolve(window.confirm(message));
};

export const getTelegramUser = () => {
  const tg = getTelegramWebApp();
  return tg?.initDataUnsafe?.user || {
    id: 999999,
    first_name: 'Iron',
    last_name: 'Beast',
    username: 'iron_beast',
    language_code: 'uz'
  };
};

// Inline ulashish: chat tanlanadi va "@bot #<id>" — bot o'sha ovqat kartasini yuboradi. Eski Telegram'da — oddiy ulashish oynasi.
export const shareInline = (query: string, fallbackText: string) => {
  const tg = getTelegramWebApp();
  try {
    if (tg?.switchInlineQuery && tg.isVersionAtLeast?.('6.7')) {
      tg.switchInlineQuery(query, ['users', 'groups', 'channels']);
      return;
    }
  } catch {
    // inline o'chirilgan yoki qo'llanmaydi — pastdagi oddiy ulashish
  }
  const url = `https://t.me/share/url?url=${encodeURIComponent('https://t.me/ironform_ai_bot')}&text=${encodeURIComponent(fallbackText)}`;
  if (tg?.openTelegramLink) tg.openTelegramLink(url);
  else window.open(url, '_blank');
};
