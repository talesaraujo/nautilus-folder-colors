# Nautilus Folder Colors - https://github.com/talesaraujo/nautilus-folder-colors
# Copyright (C) 2026 Tales Araujo
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.

"""Reset every folder colored by Nautilus Folder Colors back to its default icon.

GVfs can't list which files carry metadata, so the folders are found through
the registry the extension keeps, plus a scan of the home folder (hidden
folders skipped) that catches colored folders moved or renamed since. Custom
icons set by other means, such as Properties → Set Custom Icon, are left alone.

Usage: python3 -m nautilus_folder_colors.reset [options]
"""

import argparse
import os
import shutil
import sys

from . import folders


def _scan(root):
    stack = [root]
    while stack:
        directory = stack.pop()
        try:
            entries = os.scandir(directory)
        except OSError:
            continue
        with entries:
            for entry in entries:
                if entry.name.startswith(".") or not entry.is_dir(follow_symlinks=False):
                    continue
                yield entry.path
                stack.append(entry.path)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python3 -m nautilus_folder_colors.reset",
        description="Reset folders colored by Nautilus Folder Colors to the default icon.")
    parser.add_argument("--scan", metavar="DIR", action="append",
                        help="folder to scan (repeatable; default: your home folder)")
    parser.add_argument("--no-scan", action="store_true",
                        help="only reset the folders in the registry")
    parser.add_argument("--dry-run", action="store_true",
                        help="list the folders without changing them")
    parser.add_argument("--purge", action="store_true",
                        help="also delete generated icons and the registry")
    args = parser.parse_args(argv)

    candidates = dict.fromkeys(folders.registered_folders())
    if not args.no_scan:
        for root in args.scan or [os.path.expanduser("~")]:
            candidates.update(dict.fromkeys(_scan(os.path.abspath(root))))

    count = 0
    for path in candidates:
        if os.path.isdir(path) and folders.is_ours(path):
            print(path)
            count += 1
            if not args.dry_run:
                folders.reset(path)

    verb = "Would reset" if args.dry_run else "Reset"
    print(f"{verb} {count} folder{'s' if count != 1 else ''}.", file=sys.stderr)

    if args.purge and not args.dry_run:
        shutil.rmtree(folders.DATA_DIR, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
