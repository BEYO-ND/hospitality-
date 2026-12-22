#!/usr/bin/env bash
# Run a backup immediately, then every BACKUP_INTERVAL_SECONDS (default: daily).
# Used by the docker-compose "backup" service; safe to run manually.
set -u

interval="${BACKUP_INTERVAL_SECONDS:-86400}"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

while true; do
  if "$script_dir/backup-database.sh"; then
    sleep "$interval"
  else
    echo "backup failed; retrying in 300s" >&2
    sleep 300
  fi
done
