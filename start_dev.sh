#!/bin/bash
echo "⚡️ PEAK FITNESS AI COACH - ISHGA TUSHIRISH SKRIPTI"
echo "=================================================="

# 1. Redis tekshirish
if ! redis-cli ping > /dev/null 2>&1; then
    echo "📦 Redis ishga tushirilmoqda..."
    brew services start redis || redis-server --daemonize yes
fi

# 2. Virtual muhit va Backend
echo "🚀 Backend (FastAPI + Aiogram 3) ishga tushirilmoqda..."
source .venv/bin/activate
cd backend
ENVIRONMENT=development python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
cd ..

# 3. WebApp (Next.js Mini App)
echo "📱 Telegram Mini App (Next.js) ishga tushirilmoqda..."
cd webapp
NEXT_PUBLIC_BOT_USERNAME="${BOT_USERNAME:-}" NEXT_PUBLIC_API_URL=http://localhost:8000 NEXT_PUBLIC_DEV_TG_ID="${DEV_TG_ID:-}" npm run dev -- -p 3000 &
WEBAPP_PID=$!
cd ..

echo "=================================================="
echo "✅ Barcha tizimlar muvaffaqiyatli ishga tushdi!"
echo "📡 Backend API:   http://localhost:8000"
echo "📖 Swagger Docs:  http://localhost:8000/docs"
echo "📱 Mini App TMA:  http://localhost:3000"
echo "=================================================="
echo "To'xtatish uchun: Ctrl + C bosing."

trap "kill $BACKEND_PID $WEBAPP_PID; exit" INT
wait
