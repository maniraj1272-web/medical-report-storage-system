#!/usr/bin/env bash
# PostgreSQL restore helper template for MediBridge
set -euo pipefail
BACKUP_FILE="${1:?Usage: ./scripts/restore_db.sh <backup.sql.gz>}"
gunzip -c "$BACKUP_FILE" | psql "${DATABASE_URL:?DATABASE_URL must be set}"
echo "Restore completed from $BACKUP_FILE"
