#!/usr/bin/env python3

"""
Archives the Open WebUI data (accounts, chats, settings) into backups/.
Open WebUI is stopped during the copy so the SQLite database is consistent.
Ollama models are not included; they can be downloaded again.
"""

import datetime
import logging
import pathlib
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


if __name__ == "__main__":
    main()
