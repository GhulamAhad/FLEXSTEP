#!/usr/bin/env bash
# Daily MySQL backup, keeps 14 days. Cron example: 0 3 * * * /path/to/shoe_ecommerce/scripts/backup.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PW=$(grep '^DB_ROOT_PASSWORD=' .env | cut -d= -f2-)
mkdir -p backups
f="backups/flexstep_$(date +%F_%H%M).sql.gz"
docker compose exec -T db mysqldump -uroot -p"$PW" --single-transaction --routines flexstep | gzip > "$f"
find backups -name 'flexstep_*.sql.gz' -mtime +14 -delete
echo "Backup written: $f"
