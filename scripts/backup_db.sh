#!/usr/bin/env bash
# Encrypted PostgreSQL backup helper template for MediBridge
set -euo pipefail
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
OUT_FILE="${BACKUP_DIR:-./backups}/medibridge_${TIMESTAMP}.sql.gz"
mkdir -p "$(dirname "$OUT_FILE")"
pg_dump "${DATABASE_URL:?DATABASE_URL must be set}" | gzip > "$OUT_FILE"
echo "Backup created at $OUT_FILE (encrypt with GPG/KMS before offsite storage)"
