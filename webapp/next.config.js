/** @type {import('next').NextConfig} */
// Bitta domen (yoki bitta ngrok/tunnel) Mini App'ni ham, API'ni ham ochishi uchun /api so'rovlari backendga yo'naltiriladi.
// Prod'da Caddy buni o'zi qiladi; bu faqat lokal/tunnel rejimi uchun (BACKEND_URL standarti: http://127.0.0.1:8000).
const BACKEND_URL = process.env.BACKEND_URL || 'http://127.0.0.1:8000';

module.exports = {
  async rewrites() {
    return [{ source: '/api/v1/:path*', destination: `${BACKEND_URL}/api/v1/:path*` }];
  },
};
