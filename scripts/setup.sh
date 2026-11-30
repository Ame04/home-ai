#!/bin/bash

set -euo pipefail

echo "====================================="
echo "Home AI - Environment Validation"
echo "====================================="

#
# Required commands
#
REQUIRED_COMMANDS=(
  docker
  mkdir
  cp
)

echo ""
echo "[1/6] Checking required commands..."

for cmd in "${REQUIRED_COMMANDS[@]}"; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "ERROR: Missing command '$cmd'"
    exit 1
  fi
done

echo "OK"

#
# Docker daemon
#
echo ""
echo "[2/6] Checking Docker daemon..."

if ! docker info >/dev/null 2>&1; then
  echo "ERROR: Docker daemon is not running."
  exit 1
fi

if ! docker compose version >/dev/null 2>&1; then
  echo "ERROR: Docker Compose plugin ('docker compose') is not available."
  exit 1
fi

echo "OK"

#
# Directory structure
#
echo ""
echo "[3/6] Creating project directories..."

mkdir -p data/ollama
mkdir -p data/open-webui
mkdir -p backups

echo "OK"

#
# Environment file
#
echo ""
echo "[4/6] Validating environment file..."

if [ ! -f ".env" ]; then
  if [ ! -f ".env.example" ]; then
    echo "ERROR: Missing .env and .env.example"
    exit 1
  fi
  cp .env.example .env
  echo "Created .env from .env.example. Review it before starting the stack."
fi

echo "OK"

#
# Required project files
#
echo ""
echo "[5/6] Checking project files and script permissions..."

REQUIRED_FILES=(
  Makefile
)

for file in "${REQUIRED_FILES[@]}"; do
  if [ ! -f "$file" ]; then
    echo "ERROR: Missing $file"
    exit 1
  fi
done

# Docker Compose accepts both extensions
if [ ! -f "docker-compose.yml" ] && [ ! -f "docker-compose.yaml" ]; then
  echo "ERROR: Missing docker-compose.yml or docker-compose.yaml"
  exit 1
fi

REQUIRED_SCRIPTS=(
  scripts/setup.sh
  scripts/backup.sh
  scripts/restore.sh
)

for script in "${REQUIRED_SCRIPTS[@]}"; do
  if [ ! -x "$script" ]; then
    echo "ERROR: $script is not executable (run: chmod +x $script)"
    exit 1
  fi
done

echo "OK"

echo ""
echo "[6/6] Checking NVIDIA GPU support..."

if [ "${ENABLE_GPU:-0}" = "1" ]; then
  if [ ! -f "docker-compose.gpu.yaml" ]; then
    echo "ERROR: Missing docker-compose.gpu.yaml."
    exit 1
  fi

  if ! command -v nvidia-smi >/dev/null 2>&1 || ! nvidia-smi; then
    echo "ERROR: A working NVIDIA driver and GPU are required on the host."
    echo "Install the driver for your distribution and confirm that nvidia-smi works."
    echo "See https://docs.nvidia.com/datacenter/tesla/driver-installation-guide/"
    exit 1
  fi

  if [ -n "${DOCKER_HOST:-}" ]; then
    docker_host=$DOCKER_HOST
  else
    if ! docker_host=$(docker context inspect --format '{{.Endpoints.docker.Host}}'); then
      echo "ERROR: Could not determine the Docker endpoint."
      exit 1
    fi
  fi
  case "$docker_host" in
  unix:///var/run/docker.sock | unix:///run/docker.sock) ;;
  *)
    echo "ERROR: GPU setup supports only the local standard Docker daemon, not $docker_host."
    echo "Configure remote or rootless Docker manually using NVIDIA's documentation."
    exit 1
    ;;
  esac

  if ! security_options=$(docker info --format '{{range .SecurityOptions}}{{println .}}{{end}}'); then
    echo "ERROR: Could not inspect Docker security options."
    exit 1
  fi
  if printf '%s\n' "$security_options" | grep -q 'name=rootless'; then
    echo "ERROR: Automatic GPU setup does not support rootless Docker."
    exit 1
  fi
  if ! runtimes=$(docker info --format '{{range $name, $_ := .Runtimes}}{{println $name}}{{end}}'); then
    echo "ERROR: Could not inspect Docker runtimes."
    exit 1
  fi

  toolkit_missing=0
  runtime_missing=0
  command -v nvidia-ctk >/dev/null 2>&1 || toolkit_missing=1
  printf '%s\n' "$runtimes" | grep -Fxq nvidia || runtime_missing=1

  if [ "$toolkit_missing" = "1" ] || [ "$runtime_missing" = "1" ]; then
    if [ ! -r /etc/os-release ]; then
      echo "ERROR: Cannot identify the Linux distribution from /etc/os-release."
      exit 1
    fi
    # shellcheck source=/dev/null
    . /etc/os-release
    case " ${ID:-} ${ID_LIKE:-} " in
    *" ubuntu "* | *" debian "*) ;;
    *)
      echo "ERROR: Automatic toolkit setup supports Ubuntu and Debian only."
      echo "See https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html"
      exit 1
      ;;
    esac

    for cmd in apt-get systemctl; do
      if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "ERROR: GPU setup requires '$cmd'."
        exit 1
      fi
    done
    ROOT_COMMAND=()
    if [ "$EUID" -ne 0 ]; then
      if ! command -v sudo >/dev/null 2>&1; then
        echo "ERROR: GPU setup requires sudo or root privileges."
        exit 1
      fi
      ROOT_COMMAND=(sudo)
    fi

    echo "NVIDIA Container Toolkit installation or Docker configuration is needed."
    echo "This can add NVIDIA's apt repository, install packages, modify /etc/docker/daemon.json,"
    echo "and restart Docker, interrupting running containers."
    if [ ! -t 0 ]; then
      echo "ERROR: Interactive confirmation is required for GPU setup."
      exit 1
    fi
    read -r -p "Continue? [y/N] " answer
    case "$answer" in
    y | Y | yes | YES) ;;
    *)
      echo "ERROR: GPU setup declined; no GPU configuration changes were made."
      exit 1
      ;;
    esac

    if [ "$toolkit_missing" = "1" ]; then
      "${ROOT_COMMAND[@]}" apt-get update
      "${ROOT_COMMAND[@]}" apt-get install -y --no-install-recommends ca-certificates curl gnupg

      keyring=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
      repo=/etc/apt/sources.list.d/nvidia-container-toolkit.list
      if [ ! -e "$repo" ]; then
        gpu_tmp_dir=$(mktemp -d)
        trap 'rm -f "$gpu_tmp_dir/key" "$gpu_tmp_dir/list"; rmdir "$gpu_tmp_dir"' EXIT
        if [ ! -e "$keyring" ]; then
          curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey |
            gpg --dearmor >"$gpu_tmp_dir/key"
          "${ROOT_COMMAND[@]}" install -m 0644 "$gpu_tmp_dir/key" "$keyring"
        fi
        curl -fsSL https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list |
          sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' >"$gpu_tmp_dir/list"
        "${ROOT_COMMAND[@]}" install -m 0644 "$gpu_tmp_dir/list" "$repo"
      else
        echo "Using existing NVIDIA toolkit repository configuration: $repo"
      fi
      "${ROOT_COMMAND[@]}" apt-get update
      "${ROOT_COMMAND[@]}" apt-get install -y nvidia-container-toolkit
      if ! command -v nvidia-ctk >/dev/null 2>&1; then
        echo "ERROR: nvidia-ctk is not available after toolkit installation."
        exit 1
      fi
    fi

    "${ROOT_COMMAND[@]}" nvidia-ctk runtime configure --runtime=docker
    "${ROOT_COMMAND[@]}" systemctl restart docker
  fi

  echo "Testing GPU access in a Docker container (ubuntu:24.04 may be downloaded)..."
  if ! docker run --rm --gpus all ubuntu:24.04 nvidia-smi; then
    echo "ERROR: Docker could not access the NVIDIA GPU."
    echo "Check the driver, Docker runtime configuration, and network access to the test image."
    exit 1
  fi
  echo "OK"
else
  echo "Skipped (set ENABLE_GPU=1 in .env to enable NVIDIA GPU setup)."
fi

echo ""
echo "Setup validation completed successfully."
echo ""
echo "Next steps:"
echo "  make start   (models are pulled automatically on first start)"
echo "  make help    (list all commands)"

