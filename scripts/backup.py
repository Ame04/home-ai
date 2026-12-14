#!/usr/bin/env python3

"""
Archives the Open WebUI data (accounts, chats, settings) into backups/.
Open WebUI is stopped during the copy so the SQLite database is consistent.
Ollama models are not included; they can be downloaded again.
"""

import datetime
import logging
import pathlib
import subprocess
import sys

from common import PROJECT_ROOT, BACKUP_ROOT, ARCHIVE_PATERN, DATA_ROOT

LOGGER = logging.getLogger(__name__)


def main():
    """
    The main part of the program
    """
    open_webui_data_path = DATA_ROOT / pathlib.Path("open-webui")
    if not open_webui_data_path.exists():
        LOGGER.error("ERROR: data/open-webui does not exist. Nothing to back up.")
        sys.exit()

    BACKUP_ROOT.mkdir(parents=True)

    result = subprocess.run(
        ["docker compose ps --status running -q open-webui"],
        capture_output=True,
        shell=True,
        check=False,
        text=True,
    )
    if result.returncode != 0:
        LOGGER.info("Stopping open-webui for a consistant copy...")
        subprocess.run(
            ["docker compose stop open-webui"],
            capture_output=True,
            shell=True,
            check=True,
            text=True,
        )
    archive_name = ARCHIVE_PATERN.format(stamp=datetime.today().date())
    archive_path = BACKUP_ROOT / pathlib.path(archive_name)
    LOGGER.info(f"Writting {archive_path}...")


if __name__ == "__main__":
    main()
