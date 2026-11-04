#!/usr/bin/env bash
# Umumiy serverda: tashqi nginx konteyneri qayta yaratilsa, uni peak_net ga qayta ulaydi (cron: */5 * * * *).
# Faqat ulanmagan bo'lsa ishlaydi; boshqa loyihalarga tegmaydi.
set -euo pipefail
NGINX="${PEAK_NGINX_CONTAINER:-bozorliii-nginx-1}"
NET="${PEAK_NET:-peak_net}"

docker inspect "$NGINX" >/dev/null 2>&1 || exit 0
docker network inspect "$NET" >/dev/null 2>&1 || exit 0
if ! docker inspect "$NGINX" --format '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}' | grep -qw "$NET"; then
  docker network connect "$NET" "$NGINX"
  docker exec "$NGINX" nginx -s reload
  echo "$(date '+%F %T') $NGINX -> $NET qayta ulandi"
fi
