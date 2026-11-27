#!/usr/bin/env python3
"""Generate Adwaita-style colored folder icons.

Adwaita draws its folder in shades of blue derived from the blue accent
(#3584e4). For a target accent, each original shade is moved in OKLCH space
by the same offset that separates the blue accent from the target: the
lightness shifts, the chroma scales and the hue rotates. The folder keeps its
shading and highlights, now in the target color.

Usage: recolor.py SOURCE.svg OUTPUT_DIR [--prefix nfc-folder]
"""

import argparse
import math
import re
from pathlib import Path

# libadwaita accent colors (AdwAccentColor).
ADWAITA_BLUE = "#3584e4"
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

HEX_RE = re.compile(r"#([0-9a-fA-F]{6})\b")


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
    bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, math.hypot(a, bb), math.degrees(math.atan2(bb, a)) % 360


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
    for _ in range(40):
        rgb = _oklch_to_linear(L, C, h)
        if all(-1e-4 <= c <= 1 + 1e-4 for c in rgb):
            break
        C *= 0.95
    return "#" + "".join(
        f"{round(min(max(_linear_to_srgb(min(max(c, 0.0), 1.0)), 0.0), 1.0) * 255):02x}"
        for c in rgb
    )


def recolor(svg, target):
    bL, bC, bh = hex_to_oklch(ADWAITA_BLUE)
    tL, tC, th = hex_to_oklch(target)

    def shift(match):
        L, C, h = hex_to_oklch(match.group(0))
        return oklch_to_hex(L + (tL - bL), C * (tC / bC), h + (th - bh))

    return HEX_RE.sub(shift, svg)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--prefix", default="nfc-folder")
    args = parser.parse_args()

    svg = args.source.read_text()
    args.output.mkdir(parents=True, exist_ok=True)
    for name, accent in ACCENTS.items():
        out = args.output / f"{args.prefix}-{name}.svg"
        out.write_text(recolor(svg, accent))
        print(out)


if __name__ == "__main__":
    main()
