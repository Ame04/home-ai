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


PROJECT_ROOT = pathlib.Path(__file__).parent.parent.resolve()
LOGGER = logging.getLogger(__name__)
NULL_REDIRECT = ">/dev/null 2>&1"
REQUIRED_COMMANDS = ["docker", "mkdir", "cp"]
REQUIRED_FOLDER = ["data/ollama", "data/open-webui", "backups"]


def check_command(cmd_list: list, err_msg: str):
    """Check a given command and logs and exit if it fails
    Args:
        - cmd_list: the command to check, each command and args are elements of a list
        - err_msg: the error message to log if error at exec
    """
    res = subprocess.run(
        cmd_list.extend(NULL_REDIRECT),
        capture_output=True,
        shell=True,
        check=False,
    )
    if res.returncode != 0:
        LOGGER.error(err_msg)
        sys.exit()


def main():
    """The main part of this script"""
    # Required commands
    print("For info about the script output please have a look at the log file")
    logging.basicConfig(filename="setup.log", level=logging.INFO)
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

    LOGGER.info("OK")


if __name__ == "__main__":
    main()
