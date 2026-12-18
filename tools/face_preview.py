"""Preview a custom bird face on the game sprite.

    python tools/face_preview.py [path/to/image]

Shows the current bird with the face applied, using the live settings from
game/constants.py. Without an argument it looks for assets/bird_face.png.

The preview uses the same sprite builder as the game, so what you see here
is exactly what the bird looks like in play. When the face asset comes with
an anchor - the small JSON file next to it - the eyes of the photo are
lined up with the eye of the bird. For an image given on the command line
the eyes are detected automatically.
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, TOOLS)

import pygame

from game import assets, constants as C
from game.bird import build_sprite


def detect_anchor(path):
    """Find the eyes in an image and return them as a fraction of its size.

    Returns None when the eyes cannot be found.
    """
    try:
        from PIL import Image

        from prepare_user_assets import find_eyes
    except ImportError:
        return None

    try:
        image = Image.open(path).convert("RGB")
    except (OSError, ValueError):
        return None

    eyes = find_eyes(image)
    if eyes is None:
        return None

    width, height = image.size
    return (eyes[0] / width, eyes[1] / height)


def load_face(path):
    """Load a face image and, when possible, the position of its eyes."""
    try:
        surface = pygame.image.load(path)
    except pygame.error:
        return None, None
    return surface, detect_anchor(path)


def main():
    pygame.init()

    face_path = sys.argv[1] if len(sys.argv) > 1 else None
    if face_path:
        face, anchor = load_face(face_path)
        if face is None:
            print("could not read", face_path)
            return
        sprite = build_sprite(face, anchor)
        if anchor is None:
            print("eyes not found - the face is centred on the configured spot")
        else:
            print("eyes at {:.3f}, {:.3f}".format(*anchor))
    else:
        sprite = build_sprite()
        meta = assets.load_face_meta(C.BIRD_FACE_ASSET)
        if meta is None:
            print("no anchor file - the face is centred on the configured spot")
        else:
            print("anchor file:", C.BIRD_FACE_ASSET + ".json", meta)

    if sprite is None:
        print("no bird sprite found in assets/")
        return

    print("bird sprite:", sprite.get_size())
    print("face scale:", C.BIRD_FACE_SCALE, " bird eye:", C.BIRD_EYE_POS)
    print("to adjust, edit BIRD_FACE_SCALE / BIRD_EYE_POS in game/constants.py")

    scale = 6
    big = pygame.transform.scale(sprite, (sprite.get_width() * scale, sprite.get_height() * scale))
    screen = pygame.display.set_mode((big.get_width() + 40, big.get_height() + 40))
    pygame.display.set_caption("Bird face preview - close the window to exit")
    screen.fill((120, 180, 225))
    screen.blit(big, (20, 20))
    pygame.display.flip()

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_SPACE):
                    running = False
    pygame.quit()


if __name__ == "__main__":
    main()
