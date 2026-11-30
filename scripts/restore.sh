#!/bin/bash
#
# Restores Open WebUI data from an archive created by backup.sh.
# The current data is moved to backups/ first, never deleted.

set -euo pipefail

cd "$(dirname "$0")/.."

ARCHIVE="${1:-}"
if [ -z "$ARCHIVE" ]; then
  echo "Usage: make restore FILE=backups/<archive>.tar.gz"
  exit 1
fi
if [ ! -f "$ARCHIVE" ]; then
  echo "ERROR: Archive not found: $ARCHIVE"
  exit 1
fi

ARCHIVE_DIR="$(cd "$(dirname "$ARCHIVE")" && pwd)"
ARCHIVE_NAME="$(basename "$ARCHIVE")"
STAMP="$(date +%Y%m%d-%H%M%S)"

read -r -p "This replaces the current Open WebUI data. Continue? [y/N] " answer
case "$answer" in
y | Y | yes | YES) ;;
*)
  echo "Aborted."
  exit 1
  ;;
esac

docker compose stop open-webui

if [ -d data/open-webui ]; then
  mkdir -p backups
  mv data/open-webui "backups/previous-open-webui-$STAMP"
  echo "Current data moved to backups/previous-open-webui-$STAMP"
fi
mkdir -p data/open-webui

docker run --rm \
  -v "$PWD/data/open-webui:/dst" \
  -v "$ARCHIVE_DIR:/src:ro" \
  alpine:3 tar -xzf "/src/$ARCHIVE_NAME" -C /dst

docker compose up -d open-webui
echo "Restore complete."
