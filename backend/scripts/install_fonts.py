"""
Convert woff2 fonts to TTF and install into fontconfig directory.

WeasyPrint uses Pango/fontconfig for font resolution, which doesn't read
woff2 files directly. This script converts woff2 -> TTF and places them
where fontconfig can find them, then rebuilds the font cache.

Run once at container startup (before PDF generation).
"""

import os
import subprocess
from pathlib import Path

FONTS_SRC = Path(__file__).parent.parent / "static" / "fonts"
FONTS_DST = Path("/usr/local/share/fonts")


def install_fonts():
    """Convert woff2 fonts to TTF and update fontconfig cache."""
    FONTS_DST.mkdir(parents=True, exist_ok=True)

    converted = 0
    for woff2_file in FONTS_SRC.glob("*.woff2"):
        ttf_name = woff2_file.stem + ".ttf"
        ttf_path = FONTS_DST / ttf_name

        # Skip if already converted
        if ttf_path.exists():
            continue

        try:
            from fontTools.ttLib import TTFont
            font = TTFont(str(woff2_file))
            font.flavor = None  # Remove woff2 compression
            font.save(str(ttf_path))
            converted += 1
            print(f"Installed font: {woff2_file.name} -> {ttf_path}")
        except Exception as e:
            print(f"Failed to convert {woff2_file.name}: {e}")

    if converted > 0:
        subprocess.run(["fc-cache", "-f"], capture_output=True)
        print(f"Installed {converted} font(s), fontconfig cache updated.")
    else:
        print("All fonts already installed.")


if __name__ == "__main__":
    install_fonts()
