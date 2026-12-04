#!/bin/bash
#
# Pulls HOUSE_MODEL and CODE_MODEL into Ollama. It runs inside the ollama-init
# service, where OLLAMA_HOST points at the ollama container. Installed models
# are skipped, so the script can be run again safely.

set -eu

: "${HOUSE_MODEL:?HOUSE_MODEL is not set}"
: "${CODE_MODEL:?CODE_MODEL is not set}"

normalize() {
  case "$1" in
  *:*) echo "$1" ;;
  *) echo "$1:latest" ;;
  esac
}

create_if_missing() {
  model=$(normalize "$1")
  if ollama list | awk 'NR > 1 { print $1 }' | grep -qx "$model"; then
    echo "Already installed: $model"
  else
    echo "Pulling $model..."
    ollama create $model"
  fi
}

create_if_missing "$HOUSE_MODEL" -f /models/$HOUSE_MODEL/Modelfile
create_if_missing "$CODE_MODEL" -f /models/$CODE_MODEL/Modelfile

echo "Done."
