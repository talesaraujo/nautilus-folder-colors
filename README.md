# Nautilus Folder Colors

Color your folders in GNOME Files (Nautilus) with icons that look like
Adwaita's own.

Right-click one or more folders → **Color** → pick one of GNOME's accent
colors, choose any **Custom…** color, or go back to **Default**.

- **Adwaita look, no extra icon theme.** The icons are Adwaita's folders,
  recolored. You don't need Papirus, Yaru or any other colored icon theme.
- **GNOME's palette.** Blue, teal, green, yellow, orange, red, pink, purple and
  slate: the same accent colors as *Settings → Appearance*.
- **Any color you want.** *Custom…* opens the GNOME color picker and generates
  a matching icon on the spot.
- **Special folders keep their symbol.** Documents, Downloads, Music, Pictures,
  Videos, Templates, Public, Desktop and Home stay recognizable in any color.

Made for vanilla GNOME: Nautilus 43 or later (GTK 4) with nautilus-python 4.x.
Tested on GNOME 51 (Fedora 45).

## Install

Install nautilus-python first:

```sh
sudo dnf install nautilus-python        # Fedora
sudo apt install python3-nautilus       # Debian / Ubuntu
sudo pacman -S python-nautilus          # Arch
```

Then, from a clone of this repository:

```sh
make install                  # for your user, into ~/.local
nautilus -q                   # restart Files
```

For all users, run `sudo make install PREFIX=/usr` instead.

Building the translations needs `msgfmt` (the `gettext` package).

## Uninstall

```sh
make uninstall                # or: sudo make uninstall PREFIX=/usr
nautilus -q
```

A per-user uninstall first resets every folder you colored back to its
default icon. Otherwise those folders would keep pointing at icons that no
longer exist, and Files would show them as generic files.

To reset your folders without uninstalling (or before a system-wide
uninstall, once per user), run:

```sh
make reset-folders
```

Without the repository, run
`PYTHONPATH=<extensions dir> python3 -m nautilus_folder_colors.reset`.
The extensions dir is `~/.local/share/nautilus-python/extensions` or
`/usr/share/nautilus-python/extensions`. Add `--dry-run` to only list the
folders, or `--scan <dir>` to search somewhere other than your home folder.

The reset finds folders through a list the extension keeps, plus a scan of
your home folder that skips hidden folders. It only touches icons set by this
extension. A custom icon set through *Properties* stays as it is.

## How it works

Nautilus can show a custom icon for any file through GIO metadata, the same
setting behind *Properties → Set Custom Icon*. The extension writes:

- `metadata::custom-icon-name` for the preset colors, pointing at the icons it
  installs into the `hicolor` theme (`nfc-folder-<color>[-<kind>]`).
- `metadata::custom-icon` for custom colors, pointing at an SVG generated in
  `~/.local/share/nautilus-folder-colors/icons/`.

The icons are made by shifting Adwaita's blue shades in OKLCH color space to
the target color (`extension/nautilus_folder_colors/recolor.py`).
`make icons` regenerates the presets.

### Limitations

- The metadata is stored by GVfs on this computer only. A copied, synced or
  backed-up folder doesn't take its color along.
- Only GNOME Files shows the colors. File choosers and other apps ignore them.

## Translations

Translations live in `po/`. After changing strings, run `make update-po`.

## Credits

This is a fork of [Folder Color](https://github.com/costales/folder-color) by
Marcos Alvarez Costales, refocused on vanilla GNOME. Many thanks to him and to
Folder Color's translators, whose work is kept here.

## License

- Code: GPL-3.0-or-later (see `LICENSE.txt`).
- Folder icons (`extension/nautilus_folder_colors/templates/` and
  `icons/`): derived from the
  [Adwaita icon theme](https://gitlab.gnome.org/GNOME/adwaita-icon-theme)
  by the GNOME Project, used under LGPL-3.0
  (see `extension/nautilus_folder_colors/templates/COPYING.LGPL-3`).
