"""Turns the bird sprite into a Windows icon file.

    python tools/make_icon.py

Writes ReuinionGCETTB.ico next to this tool. It is a plain format conversion of
assets/bird.png - no new artwork is drawn.
"""

import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "assets", "bird.png")
TARGET = os.path.join(ROOT, "ReuinionGCETTB.ico")

SIZES = (16, 24, 32, 48, 64, 128, 256)


def main():
    if not os.path.exists(SOURCE):
        print("missing", SOURCE)
        return

    image = Image.open(SOURCE).convert("RGBA")
    # Centre the bird on a square canvas so it is not squashed.
    side = max(image.size)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(image, ((side - image.width) // 2, (side - image.height) // 2), image)

    canvas.save(TARGET, sizes=[(size, size) for size in SIZES])
    print("wrote", TARGET)


if __name__ == "__main__":
    main()
