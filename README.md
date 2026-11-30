# Home AI

A local, Docker-based AI stack for running large language models at home. Once the models are downloaded, everything runs on your own machine and does not need an internet connection.

## Overview

The project starts two containers with Docker Compose:

| Service     | Image                                  | Host port (default) | Purpose                                              |
|-------------|----------------------------------------|---------------------|------------------------------------------------------|
| `ollama`    | `ollama/ollama:0.40.18`                | Not published       | Runs the LLMs and provides the Ollama HTTP API       |
| `open-webui`| `ghcr.io/open-webui/open-webui:v0.13.5`| `3000`              | Browser-based chat interface, connected to Ollama    |

A third one-shot container, `ollama-init`, pulls the configured models on the first `make start` and then exits. Models that are already installed are skipped.

The services share a Docker network (`ai-network`). Open WebUI and `ollama-init` reach Ollama at `http://ollama:11434` on that network; Ollama has no published host port. Open WebUI's published port is bound to `127.0.0.1` by default, so only this machine can reach it.

Open WebUI requires login by default and signup is disabled. Each service has a healthcheck, and Open WebUI starts only after Ollama is healthy.

Data is persisted in bind-mounted folders under `data/`:

- `data/ollama/`: downloaded model weights (can reach tens of GB)
- `data/open-webui/`: users, conversations, settings and uploads

## Repository layout

```
.
├── docker-compose.yaml       # Services (ollama, ollama-init, open-webui) and network
├── docker-compose.gpu.yaml   # Optional NVIDIA GPU override
├── .env.example              # Template for local configuration (copied to .env by make setup)
├── .env                      # Local configuration (git-ignored)
├── Makefile                  # Shortcuts for the common commands (run `make help`)
├── scripts/
│   ├── setup.sh              # Checks prerequisites, creates folders, validates files
│   ├── pull_models.sh        # Pulls HOUSE_MODEL and CODE_MODEL (runs in ollama-init)
│   ├── backup.sh             # Archives Open WebUI data into backups/
│   └── restore.sh            # Restores Open WebUI data from an archive
├── data/                     # Created at runtime; persistent data (git-ignored)
├── backups/                  # Created by make backup (git-ignored)
└── .gitignore
```

## Configuration

All local settings live in `.env`. The file is git-ignored, so each installation can have its own values. Create it from the template with `make setup`, or copy `.env.example` by hand.

| Variable          | Default              | Description                                              |
|-------------------|----------------------|----------------------------------------------------------|
| `BIND_ADDRESS`    | `127.0.0.1`          | Address the Open WebUI port is bound to. Use `0.0.0.0` to allow other machines on the network |
| `OPENWEBUI_PORT`  | `3000`               | Host port mapped to the Open WebUI interface             |
| `WEBUI_AUTH`      | `true`               | Requires login to Open WebUI                             |
| `ENABLE_SIGNUP`   | `false`              | Allows new accounts to be created from the login page    |
| `OLLAMA_KEEP_ALIVE` | `24h`              | How long a model stays in memory after its last use. Lower it to free RAM or VRAM sooner |
| `ENABLE_GPU`      | `0`                  | Set to `1` to use the NVIDIA GPU override (see below)    |
| `OLLAMA_CPU_LIMIT` | `0`                 | Ollama CPU limit in cores, e.g. `4` or `1.5`; `0` means unlimited |
| `OLLAMA_MEMORY_LIMIT` | `0`              | Ollama system RAM limit, e.g. `16G`; `0` means unlimited |
| `OLLAMA_MEMORY_RESERVATION` | `0`        | Ollama soft system RAM reservation, e.g. `8G`; `0` disables it |
| `OLLAMA_GPU_COUNT` | `all`               | Number of NVIDIA GPUs to expose to Ollama: `all` or a positive integer |
| `HOUSE_MODEL`     | `qwen2.5:14b`        | General-purpose model pulled on start and by `make pull-models` |
| `CODE_MODEL`      | `deepseek-coder-v2`  | Coding model pulled on start and by `make pull-models`   |
| `QDRANT_PORT`     | `6333`               | Reserved for a future Qdrant vector database (not used yet) |
| `LANGFUSE_PORT`   | `3001`               | Reserved for a future Langfuse observability tool (not used yet) |

After changing the Open WebUI port or other Compose settings, run `make start` to recreate affected containers. For a new model, run `make pull-models`.

Variables that are missing from an older `.env` fall back to the defaults above, except `HOUSE_MODEL` and `CODE_MODEL`, which must be set.

## Prerequisites

Required:

- **Docker** with the daemon running
- **Docker Compose v2** (the `docker compose` plugin). `make setup` checks for it.
- **Bash** and standard Unix tools (`mkdir`, `cp`, `tar`)

Optional:

- **make**, to use the shortcuts in the Makefile. Without it, run the Docker and script commands listed below by hand.
- **NVIDIA GPU** with a working host driver and the [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html), for GPU acceleration.

Hardware: the default models are large. `qwen2.5:14b` and `deepseek-coder-v2` need several GB of RAM (or GPU VRAM) each. Without the GPU override, inference runs on the CPU.

### Enabling the GPU

Install the NVIDIA host driver for your Linux distribution first and verify that `nvidia-smi` works. Driver installation is not automated and may require a reboot.

Set `ENABLE_GPU=1` in `.env`, then run `make setup`. On Ubuntu or Debian with a local, standard (rootful) Docker daemon, setup checks the driver and toolkit. If needed, it asks for confirmation before adding NVIDIA's apt repository, installing the toolkit, configuring Docker, and restarting Docker. A restart interrupts all running Docker containers, including unrelated ones. Setup then tests GPU access using an `ubuntu:24.04` container; the image may need to be downloaded. Internet access, `sudo` or root privileges, and systemd are required for installation.

For other distributions, remote Docker, or rootless Docker, follow NVIDIA's [installation and configuration instructions](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) instead. If running the script directly rather than through make, use `ENABLE_GPU=1 ./scripts/setup.sh` to enable the check.

Run `make start` to apply the GPU override; `make restart` alone does not recreate containers with changed configuration. The Makefile adds `docker-compose.gpu.yaml` to each compose command. Without make, include both files: `docker compose -f docker-compose.yaml -f docker-compose.gpu.yaml up -d`.

The GPU override also applies `OLLAMA_CPU_LIMIT`, `OLLAMA_MEMORY_LIMIT`, `OLLAMA_MEMORY_RESERVATION`, and `OLLAMA_GPU_COUNT` to the Ollama container only. For example:

```dotenv
OLLAMA_CPU_LIMIT=4
OLLAMA_MEMORY_LIMIT=16G
OLLAMA_MEMORY_RESERVATION=8G
OLLAMA_GPU_COUNT=1
```

By default CPU and system RAM are unlimited, the soft reservation is disabled, and all GPUs are exposed. These settings apply only when the GPU override is enabled. The RAM reservation is a soft limit used under memory pressure, not preallocated or guaranteed memory. If a hard memory limit is also set, choose a reservation lower than that limit. Neither setting reserves or caps GPU VRAM; Docker may also allow swap beyond the RAM limit. Set limits high enough for your models or Ollama may run slowly or be killed for exceeding memory. After changing them, run `make start` to recreate the container with the new limits.

## Getting started

```bash
# 1. Check prerequisites, create the data folders and the .env file
make setup

# 2. Start the stack. The models are pulled automatically on the first start.
make start
```

Then open **http://localhost:3000** (or the `OPENWEBUI_PORT` you configured). Create the first account in Open WebUI. Open WebUI treats it as the administrator. Select a model from the list at the top of the chat and start talking.

If you cannot create the first account because signup is disabled, set `ENABLE_SIGNUP=true` in `.env`, run `make start`, create the account, then set it back to `false` and run `make start` again.

To check that Ollama responds and list the installed models, run:

```bash
docker exec ollama ollama list
```

Ollama's API is not published on the host.

## Makefile commands

Run `make help` to list the commands.

| Command             | What it does                                                    |
|---------------------|-----------------------------------------------------------------|
| `make help`         | Lists all commands                                              |
| `make setup`        | Runs `scripts/setup.sh`: checks tools, Docker daemon, `.env`, creates folders |
| `make start`        | `docker compose up -d`: starts the containers (models are pulled on first start) |
| `make stop`         | `docker compose down`: stops and removes the containers (data is kept) |
| `make restart`      | `docker compose restart`: restarts the running containers       |
| `make logs`         | `docker compose logs -f`: follows the logs of all services      |
| `make status`       | `docker compose ps`: shows the state of the containers          |
| `make pull-models`  | Runs `ollama-init` to pull `HOUSE_MODEL` and `CODE_MODEL` (installed models are skipped) |
| `make backup`       | Archives the Open WebUI data into `backups/`                    |
| `make restore FILE=backups/<archive>` | Restores Open WebUI data from an archive                |

Without make, the equivalents are:

```bash
docker compose up -d
docker compose down
docker compose run --rm ollama-init
```

## Managing models

Models are stored in `data/ollama/`. You can manage them directly with the Ollama CLI inside the container:

```bash
docker exec -it ollama ollama list                 # installed models
docker exec -it ollama ollama pull <model>         # download another model
docker exec -it ollama ollama rm <model>           # delete a model
```

To use a new model in the scripts, change `HOUSE_MODEL` or `CODE_MODEL` in `.env` and run `make pull-models`.

## Backup and reset

- **Keep your data**: `make stop` only removes the containers. The folders under `data/` remain.
- **Back up** the Open WebUI data (accounts, chats, settings) with `make backup`. It writes `backups/open-webui-<timestamp>.tar.gz`. Open WebUI is stopped during the copy and restarted afterwards. Models are not included, since they can be downloaded again.
- **Restore** with `make restore FILE=backups/open-webui-<timestamp>.tar.gz`. You are asked to confirm. The current data is moved to `backups/previous-open-webui-<timestamp>/` rather than deleted.
- **Full reset**: run `make stop`, then delete `data/`. All models, users and conversations will be lost.

`backup.sh` and `restore.sh` use the `alpine:3` image to read and write the files, because the containers create files owned by root.

## Troubleshooting

- **`make setup` reports "Missing docker-compose.yml or docker-compose.yaml"**: neither file is in the project folder. Run the command from the repository root.
- **`make setup` reports "is not executable"**: the script lost its executable bit, which can happen when the repository is copied between systems. Fix it with `chmod +x scripts/*.sh`, then run `make setup` again.
- **`make setup` reports "Docker Compose plugin ... is not available"**: install the Docker Compose v2 plugin.
- **Models are missing after `make start`**: check the `ollama-init` output with `docker compose logs ollama-init`. The most common causes are no internet connection on the first start, or an empty `HOUSE_MODEL` / `CODE_MODEL` value. Run `make pull-models` once the problem is fixed.
- **`make pull-models` fails with "No such container"**: this should not happen with the current setup. If it does, run `make start` first, then try again.
- **Open WebUI shows no models**: check that `make pull-models` finished successfully, and that `OLLAMA_BASE_URL` in `docker-compose.yaml` is `http://ollama:11434`.
- **Open WebUI is unhealthy or slow to start**: its healthcheck allows 60 seconds at startup. Check `make logs`.
- **Port already in use**: change `OPENWEBUI_PORT` in `.env`, then run `make start`.
- **GPU not used**: confirm that `ENABLE_GPU=1` is set, run `make setup`, and use `make start` to recreate the service with the GPU override. Check `nvidia-smi` on the host and `docker run --rm --gpus all ubuntu:24.04 nvidia-smi` in Docker.
- **Slow or out-of-memory responses**: use a smaller model in `HOUSE_MODEL` / `CODE_MODEL`, and check resource usage with `docker stats`.
- **Inspect problems**: run `make logs` or `make status`.

## Network access

By default, Open WebUI is published only on `127.0.0.1`, so it cannot be reached from other machines. To allow access from your local network, set `BIND_ADDRESS=0.0.0.0` in `.env` and run `make start`. Anyone who can reach the machine can access the Open WebUI login page; use this only on trusted networks, as the connection is not encrypted by this stack. Ollama's API remains reachable from the Docker host and containers attached to its network, but has no published host port.

## Offline use

Only the initial steps need internet access: pulling the Docker images, downloading the models, and (on first use) any extra files that Open WebUI fetches for its features. After that, the stack can run without a connection.

## Roadmap

`.env` already reserves ports for components that are not in `docker-compose.yaml` yet:

- **Qdrant** (`QDRANT_PORT=6333`): vector database for retrieval-augmented generation
- **Langfuse** (`LANGFUSE_PORT=3001`): observability for LLM calls
- **PostgreSQL**: `data/postgres/` is already git-ignored in anticipation

## License

No license is specified in this repository.