#!/usr/bin/env bash
# Postgres zaxira nusxasi: ./deploy/backup.sh  (cron: 15 3 * * * cd /path/to/peak && ./deploy/backup.sh)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p backups
out="backups/peak_$(date +%Y%m%d_%H%M%S).sql.gz"
docker compose -f docker-compose.prod.yml exec -T postgres pg_dump -U postgres peak_fitness | gzip > "$out"
[ -s "$out" ] || { echo "backup failed: empty file" >&2; rm -f "$out"; exit 1; }
find backups -name 'peak_*.sql.gz' -mtime +14 -delete
echo "ok: $out ($(du -h "$out" | cut -f1))"
