import type { Metadata } from 'next';
import './globals.css';
import Script from 'next/script';
import { Navigation } from '@/components/Navigation';

export const metadata: Metadata = {
  title: 'Peak AI Fitness Coach - Telegram Mini App',
  description: 'AI Personal Fitness Coach inside Telegram',
};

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
      <body className="min-h-screen bg-[#090d16] text-slate-100 flex flex-col justify-between max-w-md mx-auto">
        <main className="p-4 flex-1 pb-24">
          {children}
        </main>
        <Navigation />
      </body>
    </html>
  );
}
