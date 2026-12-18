"""Loading and preparing image assets."""

import json
import os
import sys

import pygame


def _bundle_root():
    """The folder that holds the game files.

    A frozen build (PyInstaller) unpacks everything into a temporary
    folder, so the assets sit next to that folder instead of next to the
    code.
    """
    bundled = getattr(sys, "_MEIPASS", None)
    if bundled:
        return bundled
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sfx_dir():
    """Where the generated sound effects are cached.

    A frozen build must not write into its own program folder, so the
    cache goes into the user profile and survives between runs.
    """
    if getattr(sys, "frozen", False):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "ReuinionGCETTB", "sfx")
    return os.path.join(ASSETS_DIR, "sfx")


ROOT = _bundle_root()
ASSETS_DIR = os.path.join(ROOT, "assets")
SFX_DIR = _sfx_dir()


def find_image(stem):
    """Return the path to an asset image, whatever extension it has."""
    for ext in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
        path = os.path.join(ASSETS_DIR, stem + ext)
        if os.path.exists(path):
            return path
    return None


def load_image(stem):
    """Load an asset image by name, or None when it is missing."""
    path = find_image(stem)
    if path is None:
        return None
    try:
        return pygame.image.load(path)
    except pygame.error:
        return None


def to_rgba(surface):
    """Convert a surface to RGBA, tolerating an uninitialised display."""
    if surface.get_flags() & pygame.SRCALPHA:
        return surface
    try:
        return surface.convert_alpha()
    except pygame.error:
        # No display yet: build an RGBA copy by hand instead.
        converted = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        converted.blit(surface, (0, 0))
        return converted


def crop_alpha_info(surface):
    """Crop the transparent margins and report where the content ended up.

    Returns ``(cropped, offset)``. ``offset`` is the position of the cropped
    image's top-left corner inside the original image, so points can be
    carried over from the original frame into the cropped one.
    """
    surface = to_rgba(surface)
    rect = surface.get_bounding_rect()
    if rect and rect.width > 1 and rect.height > 1:
        cropped = surface.subsurface(rect).copy()
        return cropped, (rect.x, rect.y)
    return surface, (0, 0)


def crop_alpha(surface):
    """Trim fully transparent margins so scaling behaves predictably."""
    return crop_alpha_info(surface)[0]


def remap_fraction(point, old_size, new_size, offset=(0, 0)):
    """Move a point given as a fraction of one image into another frame.

    ``old_size`` is the size the fraction refers to and ``offset`` the pixel
    position of the new frame's top-left corner inside it. The result is a
    fraction of the new frame.
    """
    x = point[0] * old_size[0] - offset[0]
    y = point[1] * old_size[1] - offset[1]
    return (x / max(1, new_size[0]), y / max(1, new_size[1]))


def scale_to_fit(surface, size):
    """Scale down so the image fits inside size while keeping its aspect."""
    width, height = size
    source_w, source_h = surface.get_size()
    if source_w <= 0 or source_h <= 0:
        return surface
    factor = min(width / source_w, height / source_h)
    return pygame.transform.smoothscale(
        surface,
        (max(1, int(source_w * factor)), max(1, int(source_h * factor))),
    )


def cover(surface, size):
    """Scale to fill size completely, cropping whatever overflows."""
    width, height = size
    source_w, source_h = surface.get_size()
    factor = max(width / source_w, height / source_h)
    new_w = max(width, int(source_w * factor))
    new_h = max(height, int(source_h * factor))
    scaled = pygame.transform.smoothscale(surface, (new_w, new_h))
    offset_x = (new_w - width) // 2
    offset_y = (new_h - height) // 2
    return scaled.subsurface((offset_x, offset_y, width, height)).copy()


def load_face_meta(stem):
    """Load the optional ``<stem>.json`` file stored next to a face image.

    The file holds the position of the face's eyes as a fraction of the
    image, e.g. ``{"anchor": [0.5, 0.48]}``. It is written by
    ``tools/prepare_user_assets.py``.
    """
    path = os.path.join(ASSETS_DIR, stem + ".json")
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None

    anchor = data.get("anchor") if isinstance(data, dict) else None
    if not isinstance(anchor, (list, tuple)) or len(anchor) != 2:
        return None
    try:
        return (float(anchor[0]), float(anchor[1]))
    except (TypeError, ValueError):
        return None


def prepare_face(surface, anchor=None):
    """Crop a face image and bring its anchor into the cropped frame.

    ``anchor`` is the position of the eyes as a fraction of the original
    image. The result is the cropped face and the anchor in that frame.
    """
    face = to_rgba(surface)
    original_size = face.get_size()
    face, offset = crop_alpha_info(face)
    if anchor is not None:
        anchor = remap_fraction(anchor, original_size, face.get_size(), offset)
    return face, anchor


def load_face(stem):
    """Load a face asset together with its recorded eye anchor.

    Returns ``(surface, anchor)``. The surface is None when there is no such
    asset. The anchor is the position of the eyes as a fraction of the
    cropped surface, or None when no anchor was recorded.
    """
    raw = load_image(stem)
    if raw is None:
        return None, None
    return prepare_face(raw, load_face_meta(stem))


def paste_face(sprite, face, position, scale, tint=None, anchor=None):
    """Paste a face image onto the bird sprite.

    ``position`` is the (x, y) point of the sprite the face is lined up on,
    as a fraction of the sprite size. Without an anchor the face is centred
    on that point; with an anchor the face's own anchor point (the eyes of a
    photo, for example) is put exactly there. The face keeps its own aspect
    ratio.
    """
    sprite = sprite.copy()
    sprite_w, sprite_h = sprite.get_size()

    face = to_rgba(face)
    if tint is not None:
        face = tint_surface(face, tint)

    target_w = max(1, int(sprite_w * scale))
    face_w, face_h = face.get_size()
    if face_w <= 0 or face_h <= 0:
        return sprite
    target_h = max(1, int(target_w * face_h / face_w))
    face = pygame.transform.smoothscale(face, (target_w, target_h))

    centre_x = int(sprite_w * position[0])
    centre_y = int(sprite_h * position[1])

    if anchor is None:
        rect = face.get_rect(center=(centre_x, centre_y))
    else:
        # Line the face's anchor up with the requested point.
        rect = face.get_rect(topleft=(0, 0))
        rect.left = centre_x - int(anchor[0] * rect.width)
        rect.top = centre_y - int(anchor[1] * rect.height)

    # Keep the whole face inside the sprite.
    rect.left = max(0, min(rect.left, sprite_w - rect.width))
    rect.top = max(0, min(rect.top, sprite_h - rect.height))

    sprite.blit(face, rect.topleft)
    return sprite


def tint_surface(surface, colour):
    """Recolour a surface while keeping its alpha channel."""
    red, green, blue = colour
    tinted = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    width, height = surface.get_size()
    for y in range(height):
        for x in range(width):
            alpha = surface.get_at((x, y))[3]
            if alpha:
                tinted.set_at((x, y), (red, green, blue, alpha))
    return tinted
