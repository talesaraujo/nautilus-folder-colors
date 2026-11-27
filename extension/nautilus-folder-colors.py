# Nautilus Folder Colors 0.1.0 - https://github.com/talesaraujo/nautilus-folder-colors
# Copyright (C) 2026 Tales Araujo
#
# Fork of Folder Color - https://github.com/costales/folder-color
# Copyright (C) 2012-2024 Marcos Alvarez Costales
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

"""Color folders in GNOME Files (Nautilus 43+) with Adwaita-style icons."""

import gettext
import os
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
for _version in ("4.1", "4.0"):  # Nautilus 49+ ships 4.1, Nautilus 43-48 ship 4.0
    try:
        gi.require_version("Nautilus", _version)
        break
    except ValueError:
        continue
from gi.repository import Gdk, Gio, GLib, GObject, Gtk, Nautilus  # noqa: E402

# The helper package lives next to this script. Put it first so a system-wide
# and a per-user install never mix each other's modules.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nautilus_folder_colors import folders  # noqa: E402
from nautilus_folder_colors.recolor import ACCENTS, icon_name  # noqa: E402

DOMAIN = folders.DOMAIN
DEBUG = os.environ.get("DEBUG_NAUTILUS_FOLDER_COLORS") == "1"

# i18n
# Search the catalogs shipped next to this script first, then the system ones.
# The language comes from the environment (LANGUAGE/LC_ALL/LC_MESSAGES/LANG), so
# an English session falls back to the untranslated msgid, i.e. English.
_here = os.path.dirname(os.path.abspath(__file__))
_translation = None
for localedir in (os.path.join(_here, "nautilus_folder_colors", "locale"),
                  os.path.join(GLib.get_user_data_dir(), "locale"),
                  "/usr/local/share/locale",
                  "/usr/share/locale"):
    try:
        _translation = gettext.translation(DOMAIN, localedir)
        break
    except OSError:
        continue
if _translation is None:
    _translation = gettext.NullTranslations()
_ = _translation.gettext

COLOR_LABELS = {
    "blue": _("Blue"),
    "teal": _("Teal"),
    "green": _("Green"),
    "yellow": _("Yellow"),
    "orange": _("Orange"),
    "red": _("Red"),
    "pink": _("Pink"),
    "purple": _("Purple"),
    "slate": _("Slate"),
}


def _debug(message):
    if DEBUG:
        print(f"[{DOMAIN}] {message}", file=sys.stderr)


def apply_preset(path, color):
    name = icon_name(color, folders.folder_kind(path))
    theme = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
    if theme.has_icon(name):
        folders.set_icon(path, folders.ICON_NAME_ATTR, name)
        _debug(f"{path}: {name}")
    else:
        # Icons missing (not installed yet, or Nautilus started before they
        # were): an unknown name would render as a generic file, so point at
        # a generated copy instead.
        _debug(f"icon {name} not in theme, using a generated file")
        apply_custom(path, color)


def apply_custom(path, color):
    """Color a folder with a generated icon; `color` is a preset name or #rrggbb."""
    icon = folders.custom_icon_file(color, folders.folder_kind(path))
    uri = Gio.File.new_for_path(icon).get_uri()
    folders.set_icon(path, folders.ICON_FILE_ATTR, uri)
    _debug(f"{path}: {uri}")


def _rgba_to_hex(rgba):
    return "#" + "".join(f"{round(min(max(c, 0.0), 1.0) * 255):02x}"
                         for c in (rgba.red, rgba.green, rgba.blue))


class NautilusFolderColorsMenu(GObject.GObject, Nautilus.MenuProvider):
    """"Color" submenu in the folder context menu."""

    def __init__(self):
        super().__init__()
        self.last_custom = ACCENTS["blue"]

    def get_file_items(self, *args):
        # Nautilus 43+ passes only the files; older APIs also passed a window.
        files = args[-1]
        paths = self._folder_paths(files)
        if not paths:
            return []

        top = Nautilus.MenuItem(name="NautilusFolderColors::menu", label=_("Color"))
        submenu = Nautilus.Menu()
        top.set_submenu(submenu)

        for color, label in COLOR_LABELS.items():
            item = Nautilus.MenuItem(name=f"NautilusFolderColors::{color}", label=label)
            item.connect("activate", self._on_preset, paths, color)
            submenu.append_item(item)

        item = Nautilus.MenuItem(name="NautilusFolderColors::custom", label=_("Custom…"))
        item.connect("activate", self._on_custom, paths)
        submenu.append_item(item)

        if any(folders.has_custom_icon(path) for path in paths):
            item = Nautilus.MenuItem(name="NautilusFolderColors::reset", label=_("Default"))
            item.connect("activate", self._on_reset, paths)
            submenu.append_item(item)

        return [top]

    @staticmethod
    def _folder_paths(files):
        """Local paths when every selected item is a local folder, else []."""
        if not files:
            return []
        paths = []
        for file in files:
            if file.get_uri_scheme() != "file" or not file.is_directory() or file.is_gone():
                return []
            path = file.get_location().get_path()
            if not path:
                return []
            paths.append(path)
        return paths

    def _on_preset(self, _item, paths, color):
        for path in paths:
            apply_preset(path, color)

    def _on_reset(self, _item, paths):
        for path in paths:
            folders.reset(path)
            _debug(f"{path}: reset")

    def _on_custom(self, _item, paths):
        dialog = Gtk.ColorDialog(title=_("Folder Color"), with_alpha=False)
        initial = Gdk.RGBA()
        initial.parse(self.last_custom)
        app = Gio.Application.get_default()
        parent = app.get_active_window() if isinstance(app, Gtk.Application) else None

        def on_chosen(dialog, result):
            try:
                rgba = dialog.choose_rgba_finish(result)
            except GLib.Error:  # cancelled
                return
            self.last_custom = _rgba_to_hex(rgba)
            for path in paths:
                apply_custom(path, self.last_custom)

        dialog.choose_rgba(parent, initial, None, on_chosen)
