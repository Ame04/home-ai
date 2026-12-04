#!/usr/bin/env python3

"""
Common variables for the 3 scripts
"""

import pathlib

BACKUP_DIR_NAME = "backups"
SCRIPTS_DIR_NAME = "scripts"
DATA_DIR_NAME = "data"

PROJECT_ROOT = pathlib.Path(__file__).parent.parent.resolve()
BACKUP_ROOT = PROJECT_ROOT / pathlib.Path(BACKUP_DIR_NAME)
SCRIPTS_ROOT = PROJECT_ROOT / pathlib.Path(SCRIPTS_DIR_NAME)
DATA_ROOT = PROJECT_ROOT / pathlib.Path(DATA_DIR_NAME)

ARCHIVE_PATERN = "open-webui-{stamp}.tar.gz"
