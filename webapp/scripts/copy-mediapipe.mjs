// MediaPipe WASM fayllarini npm paketidan public/ ga nusxalaydi: jonli kamera tashqi CDN'siz, o'z domenimizdan ishlaydi
import { cpSync, existsSync } from 'node:fs';

const src = 'node_modules/@mediapipe/tasks-vision/wasm';
if (!existsSync(src)) {
  console.error(`[mediapipe] ${src} topilmadi — avval npm install qiling`);
  process.exit(1);
}
cpSync(src, 'public/mediapipe/wasm', { recursive: true });
console.log('[mediapipe] wasm -> public/mediapipe/wasm');
