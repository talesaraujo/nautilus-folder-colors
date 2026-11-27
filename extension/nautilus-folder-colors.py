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
from nautilus_folder_colors.recolor import ACCENTS, icon_name, render  # noqa: E402

DOMAIN = "nautilus-folder-colors"
DEBUG = os.environ.get("DEBUG_NAUTILUS_FOLDER_COLORS") == "1"
CUSTOM_ICON_DIR = os.path.join(GLib.get_user_data_dir(), DOMAIN, "icons")
ICON_ATTRS = ("metadata::custom-icon", "metadata::custom-icon-name")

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


def _folder_kind(path):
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


def _custom_icon_file(hex_color, kind):
    """Path to a recolored icon in the user data dir, generated on demand."""
    path = os.path.join(CUSTOM_ICON_DIR, icon_name(hex_color.lstrip("#").lower(), kind) + ".svg")
    if not os.path.exists(path):
        os.makedirs(CUSTOM_ICON_DIR, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            f.write(render(hex_color, kind))
        os.replace(tmp, path)
    return path


def _set_icon(path, attr, value):
    """Set one custom icon attribute on a folder and clear the other."""
    gfile = Gio.File.new_for_path(path)
    info = Gio.FileInfo()
    for other in ICON_ATTRS:
        info.set_attribute(other, Gio.FileAttributeType.INVALID, 0)
    if attr:
        info.set_attribute_string(attr, value)
    gfile.set_attributes_from_info(info, Gio.FileQueryInfoFlags.NONE, None)
    _debug(f"{path}: {attr or 'reset'} {value or ''}")
    _refresh(path)


def _refresh(path):
    """Make Nautilus redraw the folder without changing its timestamps.

    Rewriting the same times triggers an inotify attribute event, so Nautilus
    reloads the file info (and the new metadata) without touching mtime.
    """
    try:
        st = os.stat(path)
        os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))
    except OSError as error:
        _debug(f"{path}: refresh failed: {error}")


def apply_preset(path, color):
    kind = _folder_kind(path)
    name = icon_name(color, kind)
    theme = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
    if theme.has_icon(name):
        _set_icon(path, "metadata::custom-icon-name", name)
    else:
        # Icons missing (not installed yet, or Nautilus started before they
        # were): an unknown name would render as a generic file, so point at
        # a generated copy instead.
        _debug(f"icon {name} not in theme, using a generated file")
        apply_custom(path, ACCENTS[color])


def apply_custom(path, hex_color):
    icon = _custom_icon_file(hex_color, _folder_kind(path))
    _set_icon(path, "metadata::custom-icon", Gio.File.new_for_path(icon).get_uri())


def reset(path):
    _set_icon(path, None, None)


def has_custom_icon(path):
    info = Gio.File.new_for_path(path).query_info(",".join(ICON_ATTRS),
                                                  Gio.FileQueryInfoFlags.NONE, None)
    return any(info.get_attribute_as_string(attr) for attr in ICON_ATTRS)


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

        if any(has_custom_icon(path) for path in paths):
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
            reset(path)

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
