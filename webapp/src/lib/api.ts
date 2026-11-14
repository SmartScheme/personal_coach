import { getTelegramWebApp } from '@/lib/telegram';

// Prod'da Caddy /api ni backendga yo'naltiradi (bir domen); lokalda NEXT_PUBLIC_API_URL=http://localhost:8000
const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? '';
// Faqat lokal development uchun (backend ENVIRONMENT=development): Telegram tashqarisida ochilganda
const DEV_TG_ID = process.env.NEXT_PUBLIC_DEV_TG_ID;

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

function authed(path: string, init: RequestInit = {}): Promise<Response> {
  const initData = getTelegramWebApp()?.initData as string | undefined;
  const headers = new Headers(init.headers);
  if (initData) headers.set('X-Telegram-Init-Data', initData);
  // Telefon vaqt zonasi (masalan Asia/Kuala_Lumpur): eslatmalar va "bugun" foydalanuvchining mahalliy vaqtida
  try {
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
    if (tz) headers.set('X-Timezone', tz);
  } catch {}
  headers.set('ngrok-skip-browser-warning', '1'); // faqat ngrok sinov tunnelida ahamiyatli, boshqa joyda e'tiborsiz

  let url = `${API_BASE}/api/v1${path}`;
  if (!initData && DEV_TG_ID) url += `${url.includes('?') ? '&' : '?'}tg_id=${encodeURIComponent(DEV_TG_ID)}`;

  return fetch(url, { ...init, headers });
}

export async function api<T = any>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await authed(path, init);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const d = body.detail;
    const message = typeof d === 'string' ? d : Array.isArray(d) ? d.map((x: any) => x.msg).join('; ') : res.statusText;
    throw new ApiError(res.status, message);
  }
  return res.json();
}

export const apiPost = <T = any>(path: string, body?: unknown) =>
  api<T>(path, {
    method: 'POST',
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });

// Himoyalangan rasm (profil/progress): <img> sarlavha yubora olmaydi, shuning uchun blob URL qaytaramiz
export async function apiBlobUrl(path: string): Promise<string | null> {
  const res = await authed(path);
  return res.ok ? URL.createObjectURL(await res.blob()) : null;
}
