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

"""Recolor Adwaita folder icons.

Adwaita draws its folders in shades of blue derived from the blue accent
(#3584e4). For a target color, each original shade is moved in OKLCH space
by the same offset that separates the blue accent from the target: the
lightness shifts, the chroma scales and the hue rotates. The folder keeps its
shading, highlights and symbol, now in the target color.

Pure Python with no GTK dependency, so the icon generator can use it too.
"""

import math
import re
from pathlib import Path

ADWAITA_BLUE = "#3584e4"
MIN_LIGHTNESS = 0.38
MAX_LIGHTNESS = 0.70

# libadwaita accent colors (AdwAccentColor), in GNOME Settings order.
ACCENTS = {
    "blue": "#3584e4",
    "teal": "#2190a4",
    "green": "#3a944a",
    "yellow": "#c88800",
    "orange": "#ed5b00",
    "red": "#e62d42",
    "pink": "#d56199",
    "purple": "#9141ac",
    "slate": "#6f8396",
}

# Hand tuning for presets whose light shades come out muddy. libadwaita's
# yellow and orange accents are dark and warm for contrast, so a plain shift
# turns the folder front peach and salmon. Each entry is (hue offset in
# degrees, chroma factor) at the tab (darkest shade) and at the front and
# highlights (lightest shades), interpolated by lightness in between. The
# values land the shades on GNOME's palette: yellow tab ~ Yellow 5, front ~
# Yellow 3; orange tab ~ Orange 3, front ~ Orange 2.
PRESET_TUNING = {
    "yellow": ((8, 1.1), (28, 1.7)),
    "orange": ((10, 1.05), (28, 1.45)),
}
_TAB_LIGHTNESS = 0.64    # Adwaita's #438de6
_FRONT_LIGHTNESS = 0.86  # Adwaita's highlights (#afd4ff, #c0d5ea)

# Folder kind -> Adwaita template. "" is a regular folder.
TEMPLATES = {
    "": "folder.svg",
    "desktop": "user-desktop.svg",
    "documents": "folder-documents.svg",
    "download": "folder-download.svg",
    "home": "user-home.svg",
    "music": "folder-music.svg",
    "pictures": "folder-pictures.svg",
    "publicshare": "folder-publicshare.svg",
    "templates": "folder-templates.svg",
    "videos": "folder-videos.svg",
}

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"

_HEX_RE = re.compile(r"#([0-9a-fA-F]{6})\b")


ICON_PREFIX = "nfc-folder"


def icon_name(color, kind="", prefix=ICON_PREFIX):
    """Icon name for a color (preset name or hex without '#') and folder kind."""
    return f"{prefix}-{color}-{kind}" if kind else f"{prefix}-{color}"


def _srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _linear_to_srgb(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def hex_to_oklch(value):
    r, g, b = (_srgb_to_linear(int(value[i:i + 2], 16) / 255) for i in (1, 3, 5))
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    b2 = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, math.hypot(a, b2), math.degrees(math.atan2(b2, a)) % 360


def _oklch_to_linear(L, C, h):
    a = C * math.cos(math.radians(h))
    b = C * math.sin(math.radians(h))
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    )


def oklch_to_hex(L, C, h):
    L = min(max(L, 0.0), 1.0)
    # Reduce chroma until the color fits in sRGB, keeping lightness and hue.
    for _ in range(60):
        rgb = _oklch_to_linear(L, C, h)
        if all(-1e-4 <= c <= 1 + 1e-4 for c in rgb):
            break
        C *= 0.95
    return "#" + "".join(
        f"{round(min(max(_linear_to_srgb(min(max(c, 0.0), 1.0)), 0.0), 1.0) * 255):02x}"
        for c in rgb
    )


def recolor(svg, target, tuning=None):
    """Return the SVG text with Adwaita's blue shades moved to `target` (#rrggbb).

    `tuning` is an optional PRESET_TUNING entry.
    """
    bL, bC, bh = hex_to_oklch(ADWAITA_BLUE)
    tL, tC, th = hex_to_oklch(target)
    # Keep the folder legible on light and dark backgrounds: a near-white
    # target would wash the front face out to white, a near-black one would
    # make it vanish on dark themes. GNOME's own accents (L 0.52-0.67) are
    # untouched; extremes are pulled in, as libadwaita does for accents.
    tL = min(max(tL, MIN_LIGHTNESS), MAX_LIGHTNESS)
    # Grays have no meaningful hue: keep the shades neutral instead of
    # amplifying noise in the chroma ratio.
    ratio = tC / bC if tC > 0.02 else 0.0
    (dark_dh, dark_k), (light_dh, light_k) = tuning or ((0, 1.0), (0, 1.0))

    def shift(match):
        L, C, h = hex_to_oklch(match.group(0))
        t = min(max((L - _TAB_LIGHTNESS) / (_FRONT_LIGHTNESS - _TAB_LIGHTNESS), 0.0), 1.0)
        dh = dark_dh + (light_dh - dark_dh) * t
        k = dark_k + (light_k - dark_k) * t
        return oklch_to_hex(L + (tL - bL), C * ratio * k, h + (th - bh) + dh)

    return _HEX_RE.sub(shift, svg)


def render(color, kind=""):
    """Recolored SVG text for a folder kind.

    `color` is a preset name (an ACCENTS key, tuned) or a #rrggbb color.
    """
    if color in ACCENTS:
        target, tuning = ACCENTS[color], PRESET_TUNING.get(color)
    else:
        target, tuning = color, None
    return recolor((TEMPLATE_DIR / TEMPLATES[kind]).read_text(), target, tuning)
