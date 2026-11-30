#!/bin/bash
#
# Archives the Open WebUI data (accounts, chats, settings) into backups/.
# Open WebUI is stopped during the copy so the SQLite database is consistent.
# Ollama models are not included; they can be downloaded again.

set -euo pipefail

cd "$(dirname "$0")/.."

BACKUP_DIR="backups"
STAMP="$(date +%Y%m%d-%H%M%S)"
ARCHIVE_NAME="open-webui-$STAMP.tar.gz"

if [ ! -d data/open-webui ]; then
  echo "ERROR: data/open-webui does not exist. Nothing to back up."
  exit 1
fi

mkdir -p "$BACKUP_DIR"

was_running=0
if [ -n "$(docker compose ps --status running -q open-webui)" ]; then
  was_running=1
fi

restart_if_needed() {
  if [ "$was_running" -eq 1 ]; then
    docker compose up -d open-webui
  fi
}
trap restart_if_needed EXIT

if [ "$was_running" -eq 1 ]; then
  echo "Stopping open-webui for a consistent copy..."
  docker compose stop open-webui
fi

echo "Writing $BACKUP_DIR/$ARCHIVE_NAME..."
docker run --rm \
  -v "$PWD/data/open-webui:/src:ro" \
  -v "$PWD/$BACKUP_DIR:/dst" \
  alpine:3 tar -czf "/dst/$ARCHIVE_NAME" -C /src .

echo "Backup created: $BACKUP_DIR/$ARCHIVE_NAME"
