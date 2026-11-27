#!/usr/bin/env python3
"""Generate the preset Adwaita-style folder icons shipped with the extension.

Writes nfc-folder-<color>[-<kind>].svg for every libadwaita accent color and
folder kind into OUTPUT_DIR (default: icons/hicolor/scalable/places).
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "extension"))

from nautilus_folder_colors.recolor import ACCENTS, TEMPLATES, icon_name, render  # noqa: E402


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "icons/hicolor/scalable/places"
    out.mkdir(parents=True, exist_ok=True)
    for color, accent in ACCENTS.items():
        for kind in TEMPLATES:
            (out / f"{icon_name(color, kind)}.svg").write_text(render(accent, kind))
    print(f"{len(ACCENTS) * len(TEMPLATES)} icons in {out}")


if __name__ == "__main__":
    main()
