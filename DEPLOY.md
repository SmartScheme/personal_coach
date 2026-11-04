# Serverga chiqarish (production) — qadamma-qadam

Bu qo'llanma tekshirilgan stekka asoslangan: `docker-compose.prod.yml` (Postgres + Redis + backend + webapp + Caddy/SSL).
Stek soxta token bilan qurilib sinalgan (migratsiyalar, seed, HTTPS, auth, webhook himoyasi, to'liq API oqimi).

## 0. Nima kerak
- Linux server (2 vCPU / 2+ GB RAM yetadi), Docker + Docker Compose plugin.
- Domen, A-yozuvi server IP'siga qaragan (masalan `coach.example.uz`). 80 va 443 portlar ochiq.
- Telegram bot tokeni (BotFather), AI kaliti (OpenAI-mos yoki Azure OpenAI), ixtiyoriy Azure Speech / Groq.

## 1. Botni BotFather'da sozlash
1. `/newbot` → nom va `...bot` bilan tugaydigan username. Tokenni **faqat** serverdagi `.env` ga yozing (chatga/gitga emas).
2. `/setcommands` →
   ```
   app - Mini App
   pro - PRO (Stars)
   scan - Body Scan
   coach - Coach cabinet
   help - Help
   start - Start / setup
   ```
3. `/setdomain` (yoki `/mybots → Bot Settings → Domain`) → `coach.example.uz`.
   Menu tugmasi va buyruqlar backend ishga tushganda avtomat o'rnatiladi.
4. `/setdescription` va `/setabouttext` — qisqa tavsif; `/setuserpic` — rasm.

## 2. Serverda
```bash
git clone <repo> peak && cd peak
cp .env.example .env
```
`.env` da **majburiy**:
```
ENVIRONMENT=production
DOMAIN=coach.example.uz
WEBAPP_URL=https://coach.example.uz
POSTGRES_PASSWORD=<uzun tasodifiy parol>
TELEGRAM_BOT_TOKEN=<BotFather tokeni>
BOT_USERNAME=<username, @siz>
NEXT_PUBLIC_BOT_USERNAME=<xuddi shu>
WEBHOOK_SECRET=<openssl rand -hex 24>
```
AI (bittasini tanlang, tafsilot `.env.example` da):
```
AI_BASE_URL=https://<resurs>.openai.azure.com/openai/v1/
AI_API_KEY=<kalit>
AI_CHAT_MODEL=<deployment nomi>
AI_VISION_MODEL=<xuddi shu>
```
Ovoz: `AZURE_SPEECH_API_KEY` + `AZURE_SPEECH_REGION` yoki `GROQ_API_KEY`. Payme: `PAYME_MERCHANT_ID`, `PAYME_SECRET_KEY`.
`chmod 600 .env` qiling. `ENVIRONMENT` ni `development` qoldirmang (auth chetlab o'tilishi yoqiladi).

## 3. Ishga tushirish
```bash
docker compose -f docker-compose.prod.yml --env-file .env up -d --build
docker compose -f docker-compose.prod.yml logs -f backend   # "Running upgrade ... 0003", "Application startup complete"
```
Backend har startda `alembic upgrade head` qiladi va 80 mashq + 5 qahramonni yuklaydi. Webhook (`/webhook/telegram`) avtomat o'rnatiladi.

## 4. Tekshiruv ro'yxati
```bash
curl -s https://coach.example.uz/health                      # {"status":"ok",...}
curl -s -o /dev/null -w "%{http_code}\n" https://coach.example.uz/api/v1/users/profile   # 401
curl -s -o /dev/null -w "%{http_code}\n" -X POST https://coach.example.uz/webhook/telegram  # 403
```
Keyin Telegram'da: `/start` → til → qahramon → sozlash → Mini App tugmasi → mashq → yakunlash.
Backend logida `set_webhook failed` bo'lsa — domen/SSL hali tayyor emas; Caddy sertifikat olgach `docker compose ... restart backend`.

## 5. Payme (ixtiyoriy)
merchant.paycom.uz da kassa oching: **Endpoint URL** `https://coach.example.uz/api/v1/payments/payme`, summa 69 000 so'm = 6 900 000 tiyin.
Sinov rejimida (`ENVIRONMENT` production emas) checkout `checkout.test.paycom.uz` ga yo'naltiradi.

## 6. Backup va yangilash
```bash
# kunlik backup (cron: 15 3 * * *)
./deploy/backup.sh                    # backups/ ga, 14 kun saqlanadi
# yangilash
git pull && docker compose -f docker-compose.prod.yml --env-file .env up -d --build
```
Migratsiya yangilashdan **oldin** backup oling. Tiklash: `gunzip -c backups/<fayl>.sql.gz | docker compose -f docker-compose.prod.yml exec -T postgres psql -U postgres peak_fitness`.

## 7. Sirlarni almashtirish
Bot tokeni oshkor bo'lsa: BotFather `/revoke` → yangi token → `.env` → `docker compose ... up -d backend`.
`WEBHOOK_SECRET` ni almashtirsangiz backendni qayta ishga tushiring (webhook qayta o'rnatiladi).

## Xarajatni nazorat qilish
AI so'rovlari foydalanuvchiga cheklangan (API 12/daq, bot 15/daq). Provayder panelida oylik limit/budget alert qo'ying.

## Umumiy serverda (hozirgi joylashuv: 172.198.138.146, bozorliii bilan bitta VM)

80/443 ni `bozorliii-nginx-1` band qilgan, shuning uchun Caddy ishlatilmaydi — `docker-compose.server.yml`.

- Manzil: `https://peak.172-198-138-146.sslip.io` (sslip.io: DNS kerak emas). Kod: `/opt/peak`, sirlar: `/opt/peak/.env` (600).
- Konteynerlar: `peak-postgres`, `peak-redis`, `peak-backend`, `peak-webapp`; portlar tashqariga ochilmagan.
- nginx: `/opt/bozorliii/deploy/nginx/production.conf` oxiridagi `PEAK AI COACH` bloki. Konfiguratsiya image ichida —
  o'zgartirilgach **qayta yaratmang** (real_avto qo'lda ulangan tarmog'i uziladi), faqat:
  `docker cp production.conf bozorliii-nginx-1:/etc/nginx/nginx.conf && docker exec bozorliii-nginx-1 nginx -t && docker exec bozorliii-nginx-1 nginx -s reload`
- Bloklar nusxasi repoda: `deploy/nginx/peak-http.conf`, `deploy/nginx/peak-https.conf`. Zaxiralar: `production.conf.before-peak`.
- nginx `peak_net` tarmog'iga ulanadi; nginx konteyneri qayta yaratilsa `/opt/peak/deploy/peak-net-watchdog.sh` qayta ulaydi.
  Cron'ni bir marta qo'lda o'rnating: `(crontab -l; echo "*/5 * * * * /opt/peak/deploy/peak-net-watchdog.sh >> /opt/peak/watchdog.log 2>&1") | crontab -`
- SSL deploy-hook: `/etc/letsencrypt/renewal-hooks/deploy/peak.sh`.
- SSL: certbot webroot (`/opt/bozorliii/deploy/certbot/www`), sertifikat `/opt/bozorliii/deploy/ssl/peak/`.
  Yangilanish avtomatik (`certbot.timer`), deploy-hook nusxalaydi va nginx'ni to'xtatmasdan qayta yuklaydi.

Yangilash (lokal kompyuterdan):

```bash
git archive --format=tar.gz -o /tmp/peak.tar.gz HEAD
scp /tmp/peak.tar.gz bozorliii@172.198.138.146:/tmp/
ssh bozorliii@172.198.138.146 'cd /opt/peak && tar -xzf /tmp/peak.tar.gz && docker compose -f docker-compose.server.yml --env-file .env up -d --build --wait'
```

Muhim: production webhook rejimida ishlaydi. Shu bot tokeni bilan lokal `start_dev.sh` ni ishga tushirmang —
u webhook'ni o'chirib, polling'ga o'tadi va production bot xabar olmay qoladi. Lokal sinov uchun alohida test bot oching.
