#!/usr/bin/env python3

"""
Restores Open WebUI data from an archive created by backup.sh.
The current data is moved to backups/ first, never deleted.
"""

import logging
import os
import pathlib
import shutil
import subprocess
import sys


from common import BACKUP_ROOT
