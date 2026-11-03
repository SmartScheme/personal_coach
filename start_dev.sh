#!/bin/bash
# Lokal ishga tushirish.
#   ./start_dev.sh            — brauzerda sinash (DEV_TG_ID kerak)
#   TUNNEL=1 ./start_dev.sh   — Telegram ichida sinash: ngrok orqali ochiq HTTPS manzil olinadi va botga ulanadi
set -u
cd "$(dirname "$0")"
[ -f .env ] && { set -a; . ./.env; set +a; }
BACKEND_PORT="${BACKEND_PORT:-8000}"
NGROK_PID=""

echo "⚡️ PEAK AI COACH — ishga tushirish"
redis-cli ping > /dev/null 2>&1 || { echo "📦 Redis..."; brew services start redis || redis-server --daemonize yes; }

if [ "${TUNNEL:-0}" = "1" ]; then
    command -v ngrok > /dev/null || { echo "ngrok topilmadi: brew install ngrok va 'ngrok config add-authtoken <token>'"; exit 1; }
    ngrok http 3000 --log=stdout > /tmp/peak_ngrok.log 2>&1 &
    NGROK_PID=$!
    for i in $(seq 1 20); do
        WEBAPP_URL=$(curl -s http://127.0.0.1:4040/api/tunnels | python3 -c "import sys,json; print(next((t['public_url'] for t in json.load(sys.stdin).get('tunnels',[]) if t['public_url'].startswith('https')), ''))" 2>/dev/null)
        [ -n "$WEBAPP_URL" ] && break; sleep 1
    done
    [ -z "$WEBAPP_URL" ] && { echo "ngrok manzili olinmadi (/tmp/peak_ngrok.log ga qarang)"; kill $NGROK_PID; exit 1; }
    export WEBAPP_URL
    export DEV_AUTH_BYPASS=false   # ochiq manzilda ?tg_id= bilan kirishni o'chiramiz: faqat Telegram imzosi
    API_URL=""                      # bitta domen: Next /api ni backendga yo'naltiradi
    echo "🌐 Mini App manzili: $WEBAPP_URL"
else
    API_URL="http://localhost:$BACKEND_PORT"
fi

source .venv/bin/activate 2>/dev/null || true
(cd backend && ENVIRONMENT=development python3 -m uvicorn app.main:app --host 127.0.0.1 --port "$BACKEND_PORT" --reload) &
BACKEND_PID=$!
(cd webapp && BACKEND_URL="http://127.0.0.1:$BACKEND_PORT" NEXT_PUBLIC_BOT_USERNAME="${BOT_USERNAME:-}" NEXT_PUBLIC_API_URL="$API_URL" NEXT_PUBLIC_DEV_TG_ID="${DEV_TG_ID:-}" npm run dev -- -p 3000) &
WEBAPP_PID=$!

echo "=================================================="
echo "📡 Backend:  http://localhost:$BACKEND_PORT"
echo "📱 Mini App: http://localhost:3000${WEBAPP_URL:+  →  $WEBAPP_URL}"
[ -n "$WEBAPP_URL" ] && echo "👉 Telegram'da botga /start yozing va 'Mini App' tugmasini bosing"
echo "To'xtatish: Ctrl + C"
trap "kill $BACKEND_PID $WEBAPP_PID $NGROK_PID 2>/dev/null; exit" INT
wait
