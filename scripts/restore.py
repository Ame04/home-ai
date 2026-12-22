#!/usr/bin/env python3

"""
Restores Open WebUI data from an archive created by backup.sh.
The current data is moved to backups/ first, never deleted.
"""

import argparse
import datetime
import logging
import os
import pathlib
import shutil
import subprocess
import sys

from common import BACKUP_ROOT

LOGGER = logging.getLogger(__name__)


def get_parser():
    """
    Returns the parser with all commands
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("archive_name", help="The name of the archive to restore.")
    parser.add_argument(
        "-y",
        "-Y",
        "--yes",
        "--YES",
        action="store_true",
        dest="yes",
        help="To force yes on all questions, deactivate interactive mode",
    )

    return parser


def main(args: argparse.Namespace):
    """
    The main function of the script
    """
    archive_path = BACKUP_ROOT / pathlib.Path(args.archive_name)
    if not archive_path.exists():
        LOGGER.error(
            f"The {args.archive_name} archive does not exist in the {BACKUP_ROOT} directory"
        )
        sys.exit(1)
    if not args.yes:
        answer = input(
            "This script replaces the current Open WebUI data. Continue? [y/N]"
        )
        if answer not in ("y", "Y"):
            LOGGER.info("Aborted")
            sys.exit(0)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = get_parser()
    args = parser.parse_args()
    main(args=args)
