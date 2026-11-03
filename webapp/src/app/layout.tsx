import type { Metadata, Viewport } from 'next';
import './globals.css';
import Script from 'next/script';
import { Navigation } from '@/components/Navigation';
import { I18nProvider } from '@/lib/i18n';

export const metadata: Metadata = {
  title: 'Peak AI Fitness Coach - Telegram Mini App',
  description: 'AI Personal Fitness Coach inside Telegram',
};

// viewportFit=cover: iPhone pastki chizig'i ostida menyu tugmalari qolib ketmasin (safe-area)
export const viewport: Viewport = { width: 'device-width', initialScale: 1, viewportFit: 'cover', themeColor: '#07090f' };

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="uz" className="dark">
      <head>
        <Script src="https://telegram.org/js/telegram-web-app.js" strategy="beforeInteractive" />
      </head>
      <body className="min-h-screen text-slate-100 flex flex-col justify-between max-w-md mx-auto">
        <I18nProvider>
        <main className="px-4 pt-4 flex-1 pb-[calc(6.5rem+env(safe-area-inset-bottom))]">
          {children}
        </main>
        <Navigation />
        </I18nProvider>
      </body>
    </html>
  );
}
