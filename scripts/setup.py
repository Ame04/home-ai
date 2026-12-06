#!/usr/bin/env python3

"""
This script is to setup the home AI environment
"""

import logging
import os
import pathlib
import shutil
import subprocess
import sys

from common import PROJECT_ROOT, SCRIPTS_ROOT

LOGGER = logging.getLogger(__name__)
NULL_REDIRECT = [">/dev/null 2>&1"]
REQUIRED_COMMANDS = ["docker", "mkdir", "cp"]
REQUIRED_FOLDER = ["data/ollama", "data/open-webui", "backups"]
REQUIRED_FILES = ["Makefile", "docker-compose.yaml"]
REQUIRED_SCRIPTS = ["setup.py", "backup.py", "restore.py"]


def check_command(cmd_list: list, err_msg: str):
    """Check a given command and logs and exit if it fails
    Args:
        - cmd_list: the command to check, each command and args are elements of a list
        - err_msg: the error message to log if error at exec
    """
    cmd_list.extend(NULL_REDIRECT)
    res = subprocess.run(
        cmd_list,
        capture_output=True,
        shell=True,
        check=False,
        text=True,
    )
    if res.returncode != 0:
        LOGGER.error(err_msg)
        sys.exit()
    else:
        return res.stdout


def main():
    """The main part of this script"""
    # Required commands
    log_path = PROJECT_ROOT / pathlib.Path("setup.log")
    if log_path.exists():
        log_path.unlink()
    print("For info about the script output please have a look at the log file")
    logging.basicConfig(filename=log_path, level=logging.INFO)
    LOGGER.info("[1/6] Checking required commands...")

    for cmd in REQUIRED_COMMANDS:
        cmd_list = ["command -v", cmd]
        err_msg = f"Missing command {cmd}"
        check_command(cmd_list, err_msg)
    LOGGER.info("OK")

    # Docker daemon
    LOGGER.info("[2/6] Checking Docker deamon...")
    cmd_list = ["docker", "info"]
    err_msg = "Docker deamon is not running"
    check_command(cmd_list, err_msg)

    cmd_list = ["docker", "compose", "version"]
    err_msg = "Docker Compose plugin ('docker compose') is not available"
    check_command(cmd_list, err_msg)
    LOGGER.info("OK")

    # Directory structure
    LOGGER.info("[3/6] Creating project directories...")
    for new_path in REQUIRED_FOLDER:
        curr_path = PROJECT_ROOT / pathlib.Path(new_path)
        if not curr_path.exists():
            os.makedirs(curr_path)
    LOGGER.info("OK")

    # Environment file
    LOGGER.info("[4/6] Validating environment file ...")
    env_path = PROJECT_ROOT / pathlib.Path(".env")
    env_example_path = PROJECT_ROOT / pathlib.Path(".env.example")
    if not env_path.exists():
        if not env_example_path.exists():
            LOGGER.error(
                "Missing .env and .env.example files. Please create at least one of them"
            )
            sys.exit()
        shutil.copyfile(env_example_path, env_path)
        LOGGER.info(f"Created {env_path.name} from {env_example_path.name}")
    LOGGER.info("OK")

    # Required project files
    LOGGER.info("[5/6] Checking project files and script permissions...")
    for req_file in REQUIRED_FILES:
        path = PROJECT_ROOT / pathlib.Path(req_file)
        if not path.exists():
            LOGGER.error(f"Missing {path} file")
            sys.exit()

    for script in REQUIRED_SCRIPTS:
        path = SCRIPTS_ROOT / pathlib.Path(script)
        if not path.exists():
            LOGGER.error(f"Missing {script} script")
            sys.exit()
        if not os.access(path, os.X_OK):
            LOGGER.error(f"{script} script is not executable")
            sys.exit()
    LOGGER.info("OK")

    # NVIDIA driver check
    LOGGER.info("[6/6] Checking NVIDIA GPU support...")
    if os.getenv("ENABLE_GPU", "0") == "1":
        gpu_yaml_file = PROJECT_ROOT / pathlib.Path("docker-compose.gpu.yaml")
        if not gpu_yaml_file.exists():
            LOGGER.error(f"Missing {gpu_yaml_file.name}")
            sys.exit()

        check_command(
            ["command -v", "nvidia-smi"],
            err_msg=(
                "A working NVIDIA driver and GPU are required on the host.\n"
                "Install the driver for your distribution and confirm that nvidia-smi works.\n"
                "See https://docs.nvidia.com/datacenter/tesla/driver-installation-guide/\n"
            ),
        )

        docker_host = os.get("DOCKER_HOST")
        if os.getenv("DOCKER_HOST") is None:
            docker_host = check_command(
                ["docker context inspect --format '{{.Endpoints.docker.Host}}'"],
                err_msg="Could not determine the docker endpoint",
            )
        if docker_host in ("unix:///var/run/docker.sock", "unix:///run/docker.sock"):
            LOGGER.error(
                f"GPU setup supports only the local standard Docker deamon, not {docker_host}\n"
                "Configure remote or rootless Docker manually using NVIDIA's documentation."
            )
            sys.exit()
        security_options = check_command(
            ["docker info --format '{{range .SecurityOptions}}{{println .}}{{end}}'"],
            err_msg="Could not inspect Docker secrity options",
        )
        if "name=rootless" in security_options:
            LOGGER.error("Automatic GPU setup does not support rootless Docker.")
        runtimes = check_command(
            [
                "docker info --format '{{range $name, $_ := .Runtimes}}{{println $name}}{{end}}'"
            ],
            err_msg="Could not inspect Docker runtimes.",
        )
        check_command(
            ["command -v nvidia-ctk"],
            err_msg=(
                "NVIDIA toolkit is missing"
                "See https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html"
            ),
        )
        if not "nvidia" in runtimes:
            LOGGER.error("NVIDIA docker runtime is missing, please install it")
            sys.exit()


if __name__ == "__main__":
    main()
