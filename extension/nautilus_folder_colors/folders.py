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

"""Folder icon metadata, generated icons and the registry of colored folders.

Only depends on Gio/GLib, so both the Nautilus extension and the reset
command can use it.
"""

import os

from gi.repository import Gio, GLib

from .recolor import ICON_PREFIX, icon_name, render

DOMAIN = "nautilus-folder-colors"
DATA_DIR = os.path.join(GLib.get_user_data_dir(), DOMAIN)
CUSTOM_ICON_DIR = os.path.join(DATA_DIR, "icons")
REGISTRY = os.path.join(DATA_DIR, "colored-folders")

ICON_NAME_ATTR = "metadata::custom-icon-name"
ICON_FILE_ATTR = "metadata::custom-icon"
ICON_ATTRS = (ICON_FILE_ATTR, ICON_NAME_ATTR)


def folder_kind(path):
    """Adwaita folder kind for XDG user directories, "" for regular folders."""
    kinds = {}
    for directory, kind in ((GLib.UserDirectory.DIRECTORY_DESKTOP, "desktop"),
                            (GLib.UserDirectory.DIRECTORY_DOCUMENTS, "documents"),
                            (GLib.UserDirectory.DIRECTORY_DOWNLOAD, "download"),
                            (GLib.UserDirectory.DIRECTORY_MUSIC, "music"),
                            (GLib.UserDirectory.DIRECTORY_PICTURES, "pictures"),
                            (GLib.UserDirectory.DIRECTORY_PUBLIC_SHARE, "publicshare"),
                            (GLib.UserDirectory.DIRECTORY_TEMPLATES, "templates"),
                            (GLib.UserDirectory.DIRECTORY_VIDEOS, "videos")):
        special = GLib.get_user_special_dir(directory)
        if special:
            kinds[os.path.realpath(special)] = kind
    # Unset XDG dirs fall back to $HOME; home wins over them.
    kinds[os.path.realpath(GLib.get_home_dir())] = "home"
    return kinds.get(os.path.realpath(path), "")


def custom_icon_file(color, kind):
    """Path to a recolored icon in the user data dir, generated on demand.

    `color` is a preset name or a #rrggbb color.
    """
    key = color.lstrip("#").lower()
    path = os.path.join(CUSTOM_ICON_DIR, icon_name(key, kind) + ".svg")
    if not os.path.exists(path):
        os.makedirs(CUSTOM_ICON_DIR, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            f.write(render(color, kind))
        os.replace(tmp, path)
    return path


def get_icon(path):
    """(attribute, value) of the folder's custom icon, or (None, None)."""
    try:
        info = Gio.File.new_for_path(path).query_info(",".join(ICON_ATTRS),
                                                      Gio.FileQueryInfoFlags.NONE, None)
    except GLib.Error:
        return None, None
    for attr in ICON_ATTRS:
        value = info.get_attribute_as_string(attr)
        if value:
            return attr, value
    return None, None


def has_custom_icon(path):
    return get_icon(path)[0] is not None


def is_ours(path):
    """True when the folder's custom icon was set by this extension."""
    attr, value = get_icon(path)
    if attr == ICON_NAME_ATTR:
        return value.startswith(ICON_PREFIX + "-")
    if attr == ICON_FILE_ATTR:
        icon_path = Gio.File.new_for_uri(value).get_path() or ""
        return os.path.dirname(icon_path) == CUSTOM_ICON_DIR
    return False


def set_icon(path, attr, value):
    """Set one custom icon attribute (or none, to reset) and clear the other."""
    info = Gio.FileInfo()
    for other in ICON_ATTRS:
        info.set_attribute(other, Gio.FileAttributeType.INVALID, 0)
    if attr:
        info.set_attribute_string(attr, value)
    Gio.File.new_for_path(path).set_attributes_from_info(info, Gio.FileQueryInfoFlags.NONE, None)
    _update_registry(path, add=bool(attr))
    refresh(path)


def reset(path):
    set_icon(path, None, None)


def refresh(path):
    """Make Nautilus redraw the folder without changing its timestamps.

    Rewriting the same times triggers an inotify attribute event, so Nautilus
    reloads the file info (and the new metadata) without touching mtime.
    """
    try:
        st = os.stat(path)
        os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))
    except OSError:
        pass


def registered_folders():
    try:
        with open(REGISTRY, encoding="utf-8") as f:
            return [line.rstrip("\n") for line in f if line.strip()]
    except OSError:
        return []


def _update_registry(path, add):
    path = os.path.abspath(path)
    folders = registered_folders()
    if add == (path in folders):
        return
    folders = folders + [path] if add else [p for p in folders if p != path]
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = REGISTRY + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.writelines(p + "\n" for p in folders)
        os.replace(tmp, REGISTRY)
    except OSError:
        pass  # the registry only speeds up the reset; scanning still works
