"""Prepares the user's own photos for use in the game.

    python tools/prepare_user_assets.py [background_photo] [portrait_photo]

Turns a portrait photo into a cut-out face for the bird, and turns a
landscape photo into a 960x600 background. Both are written into assets/ and
are picked up by the game automatically.

The face cut-out is masked into a soft oval and its eye position is recorded
in assets/bird_face.json, so the game can line the eyes up with the bird's
own eye instead of guessing.
"""

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

# Where the photos are expected to live.
DEFAULT_BACKGROUND_SOURCES = [
    os.path.join(os.path.expanduser("~"), "Downloads", "images.png"),
    os.path.join(os.path.expanduser("~"), "Desktop", "images.png"),
]
DEFAULT_FACE_SOURCES = [
    os.path.join(os.path.expanduser("~"), "Desktop", "OIC.webp"),
    os.path.join(os.path.expanduser("~"), "Downloads", "OIC.webp"),
]

BACKGROUND_OUT = os.path.join(ASSETS, "background_custom.png")
FACE_OUT = os.path.join(ASSETS, "bird_face.png")
FACE_META_OUT = os.path.join(ASSETS, "bird_face.json")

SCREEN_W, SCREEN_H = 960, 600


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def find_source(candidates):
    """Return the first candidate path that exists."""
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def remove_flat_background(image):
    """Make a plain studio background transparent.

    The backdrop is a uniform pale blue-white while the subject is clearly
    darker, so brightness alone separates them reliably. Pixels above
    ``bright_cut`` become transparent, pixels below ``bright_keep`` stay
    solid, and the band in between is faded smoothly so the edge is not
    jagged.
    """
    image = image.convert("RGBA")
    width, height = image.size
    pixels = image.load()

    bright_cut = 225
    bright_keep = 205

    alpha = Image.new("L", image.size)
    alpha_pixels = alpha.load()

    for y in range(height):
        for x in range(width):
            r, g, b, _ = pixels[x, y]
            # Darkest channel decides how pale the pixel is.
            pale = min(r, g, b)
            if pale >= bright_cut:
                value = 0
            elif pale <= bright_keep:
                value = 255
            else:
                value = int(255 * (bright_cut - pale) / (bright_cut - bright_keep))
            alpha_pixels[x, y] = value

    # Slight blur so the cut-out edge looks smooth.
    alpha = alpha.filter(ImageFilter.GaussianBlur(0.8))

    image.putalpha(alpha)
    return image


def alpha_bbox(image):
    """Bounding box of the visible pixels, or None when fully transparent."""
    return image.getbbox()


def find_eyes(image):
    """Return the (x, y) centre of the eyes, or None when they cannot be found."""
    width, height = image.size
    pixels = image.load()

    # The eyes sit in the lower-middle of the head, away from the dark hair.
    dark = []
    for y in range(int(height * 0.42), int(height * 0.60)):
        for x in range(int(width * 0.20), int(width * 0.80)):
            r, g, b = pixels[x, y][:3]
            if r < 90 and g < 90 and b < 110:
                dark.append((x, y))

    if not dark:
        return None

    # Group the dark pixels into vertical clusters.
    xs = sorted(set(point[0] for point in dark))
    groups = []
    current = [xs[0]]
    for x in xs[1:]:
        if x - current[-1] <= 5:
            current.append(x)
        else:
            groups.append(current)
            current = [x]
    groups.append(current)

    candidates = []
    for group in groups:
        members = [p for p in dark if group[0] <= p[0] <= group[-1]]
        if len(members) < 20:
            continue
        ys = [p[1] for p in members]
        candidates.append({
            "cx": (group[0] + group[-1]) / 2,
            "cy": sum(ys) / len(ys),
            "n": len(members),
        })

    if len(candidates) < 2:
        return None

    # The two eyes are the clusters nearest the middle of the picture that
    # sit at a similar height.
    candidates.sort(key=lambda c: abs(c["cx"] - width / 2))
    first = candidates[0]
    second = min(candidates[1:], key=lambda c: abs(c["cy"] - first["cy"]))
    if abs(first["cy"] - second["cy"]) > height * 0.05:
        return None

    return ((first["cx"] + second["cx"]) / 2, (first["cy"] + second["cy"]) / 2)


# --------------------------------------------------------------------------
# background
# --------------------------------------------------------------------------
def make_background(source_path, out_path, focal_x=0.48):
    """Crop a photo to the screen size without distorting it."""
    image = Image.open(source_path).convert("RGB")
    width, height = image.size

    scale = max(SCREEN_W / width, SCREEN_H / height)
    new_w = max(SCREEN_W, int(round(width * scale)))
    new_h = max(SCREEN_H, int(round(height * scale)))
    resized = image.resize((new_w, new_h), Image.LANCZOS)

    # Crop around the focal point.
    left = int((new_w - SCREEN_W) * max(0.0, min(1.0, focal_x)))
    top = (new_h - SCREEN_H) // 2
    cropped = resized.crop((left, top, left + SCREEN_W, top + SCREEN_H))

    cropped.save(out_path, "PNG")
    print(f"wrote {out_path}  ({cropped.size[0]}x{cropped.size[1]}, "
          f"from {width}x{height})")


# --------------------------------------------------------------------------
# face
# --------------------------------------------------------------------------
def make_face(source_path, out_path, meta_path):
    """Cut the face out of a portrait and save it as a transparent PNG."""
    original = Image.open(source_path).convert("RGB")
    width, height = original.size

    eyes = find_eyes(original)
    if eyes is None:
        print("could not locate the eyes - using the centre of the image")
        eyes = (width / 2, height * 0.52)

    image = remove_flat_background(original)

    # Frame the face around the eyes: from just above the brow down to the
    # chin, and wide enough to include the sides of the head.
    box_width = int(width * 0.62)
    box_height = int(box_width * 1.07)
    left = int(eyes[0] - box_width / 2)
    top = int(eyes[1] - box_height * 0.48)

    left = max(0, min(left, width - box_width))
    top = max(0, min(top, height - box_height))
    right = left + box_width
    bottom = top + box_height

    face = image.crop((left, top, right, bottom))

    # Soft oval mask so the photo reads as a face set into the bird's head
    # rather than a hard rectangle.
    mask = Image.new("L", face.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, face.size[0] - 1, face.size[1] - 1], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(6))

    alpha = face.getchannel("A")
    face.putalpha(Image.composite(alpha, Image.new("L", face.size, 0), mask))

    # Where the eyes ended up inside the cut-out.
    anchor = ((eyes[0] - left) / face.size[0], (eyes[1] - top) / face.size[1])

    # Square canvas so the face scales evenly.
    side = max(face.size)
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    offset_x = (side - face.size[0]) // 2
    offset_y = (side - face.size[1]) // 2
    square.paste(face, (offset_x, offset_y))

    # Downscale to a sensible size for a 68x56 bird sprite.
    square = square.resize((256, 256), Image.LANCZOS)
    anchor = (
        (offset_x + anchor[0] * face.size[0]) / side,
        (offset_y + anchor[1] * face.size[1]) / side,
    )

    square.save(out_path, "PNG")
    with open(meta_path, "w", encoding="utf-8") as handle:
        json.dump({"anchor": [round(anchor[0], 4), round(anchor[1], 4)]}, handle)

    print(f"wrote {out_path}  (256x256 oval cut-out, eyes at "
          f"{anchor[0]:.3f}, {anchor[1]:.3f})")


# --------------------------------------------------------------------------
def main():
    args = sys.argv[1:]

    background_source = args[0] if len(args) > 0 else find_source(DEFAULT_BACKGROUND_SOURCES)
    face_source = args[1] if len(args) > 1 else find_source(DEFAULT_FACE_SOURCES)

    if background_source:
        make_background(background_source, BACKGROUND_OUT)
    else:
        print("no background photo found - skipped")

    if face_source:
        make_face(face_source, FACE_OUT, FACE_META_OUT)
    else:
        print("no portrait photo found - skipped")


if __name__ == "__main__":
    main()
