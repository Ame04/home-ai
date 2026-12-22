#!/usr/bin/env python3

"""
Archives the Open WebUI data (accounts, chats, settings) into backups/.
Open WebUI is stopped during the copy so the SQLite database is consistent.
Ollama models are not included; they can be downloaded again.
"""

import argparse
import datetime as dt
import logging
import pathlib
import subprocess
import sys

from common import ARCHIVE_PATERN, BACKUP_ROOT, DATA_ROOT

LOGGER = logging.getLogger(__name__)
DC = "sudo docker compose"


def main(args: argparse.Namespace):
    """
    The main part of the program
    """
    open_webui_data_path = DATA_ROOT / pathlib.Path("open-webui")
    if not open_webui_data_path.exists():
        LOGGER.error("ERROR: data/open-webui does not exist. Nothing to back up.")
        sys.exit()

    BACKUP_ROOT.mkdir(parents=True, exist_ok=True)

    was_running = False
    result = subprocess.run(
        [f"{DC} ps --status running -q open-webui"],
        capture_output=True,
        shell=True,
        check=False,
        text=True,
    )
    if result.returncode == 0 and result.stdout.strip():
        was_running = True
        LOGGER.info("Stopping open-webui for a consistant copy...")
        subresult = subprocess.run(
            [f"{DC} stop open-webui"],
            capture_output=True,
            shell=True,
            check=False,
            text=True,
        )
        if subresult.returncode != 0:
            LOGGER.error(rf"Failed to stop the container : {subresult.stderr}")
            sys.exit()
    elif result.returncode != 0:
        LOGGER.error(rf"Failed to read the status : {result.stderr}")
        sys.exit()
    if args.output is not None:
        archive_name = args.output
    else:
        archive_name = ARCHIVE_PATERN.format(stamp=dt.date.today().isoformat())
    archive_path = BACKUP_ROOT / pathlib.Path(archive_name)
    LOGGER.info(f"Writting {archive_path}...")
    result = subprocess.run(
        [
            (
                "sudo docker run --rm "
                f'-v "{DATA_ROOT}/open-webui:/src:ro" '
                f'-v "{BACKUP_ROOT}:/dst" '
                f'alpine:3 tar -czf "/dst/{archive_name}" -C /src .'
            )
        ],
        capture_output=True,
        shell=True,
        check=False,
        text=True,
    )
    if result.returncode != 0:
        LOGGER.error(rf"Failed to write the archive : {result.stderr}")
        sys.exit()
    LOGGER.info(f"Backup created: {archive_path}")

    if was_running:
        LOGGER.info("Restarting open-webui ...")
        result = subprocess.run(
            [f"{DC} up -d open-webui"],
            capture_output=True,
            shell=True,
            check=False,
            text=True,
        )
        if result.returncode != 0:
            LOGGER.error(rf"Failed to restart container : {result.stderr}")


def get_parser():
    """
    returns the parser
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("-o", "--output", dest="output", help="Archive name")
    return parser


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = get_parser()
    args = parser.parse_args()
    main(args=args)
