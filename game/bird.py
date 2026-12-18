"""The player bird: physics, rotation and drawing."""

import pygame

from . import assets
from . import constants as C


def fallback_sprite():
    """A plain bird, used when the generated art is missing."""
    surface = pygame.Surface((C.BIRD_WIDTH, C.BIRD_HEIGHT), pygame.SRCALPHA)
    pygame.draw.ellipse(surface, (250, 196, 70), surface.get_rect())
    pygame.draw.circle(surface, (255, 255, 255), (int(C.BIRD_WIDTH * 0.66), int(C.BIRD_HEIGHT * 0.38)), 9)
    pygame.draw.circle(surface, (30, 30, 30), (int(C.BIRD_WIDTH * 0.69), int(C.BIRD_HEIGHT * 0.38)), 5)
    return surface


def build_sprite(face=None, anchor=None):
    """Build the bird sprite, with the optional custom face applied.

    ``face`` may be None (use the face configured in constants.py), the name
    of an asset in assets/, or an already loaded pygame surface. ``anchor``
    is only used together with a surface and gives the position of the eyes
    as a fraction of that image.

    The game and the preview tool both build the sprite this way, so the
    preview always matches what the player sees.
    """
    raw = assets.load_image("bird")
    if raw is None:
        sprite = fallback_sprite()
        eye = C.FALLBACK_EYE_POS
    else:
        raw = assets.to_rgba(raw)
        original_size = raw.get_size()
        sprite, offset = assets.crop_alpha_info(raw)
        eye = assets.remap_fraction(
            C.BIRD_EYE_POS, original_size, sprite.get_size(), offset
        )

    if isinstance(face, str):
        face_surface, face_anchor = assets.load_face(face)
    elif face is None:
        face_surface, face_anchor = assets.load_face(C.BIRD_FACE_ASSET)
    else:
        face_surface, face_anchor = assets.prepare_face(face, anchor)

    if face_surface is not None and face_surface.get_width() > 1 and face_surface.get_height() > 1:
        # With an anchor the eyes of the photo are put on the eye of the
        # bird, otherwise the face is centred on the configured spot.
        position = eye if face_anchor is not None else C.BIRD_FACE_POS
        sprite = assets.paste_face(
            sprite,
            face_surface,
            position,
            C.BIRD_FACE_SCALE,
            C.BIRD_FACE_TINT,
            anchor=face_anchor,
        )

    return assets.scale_to_fit(sprite, (C.BIRD_WIDTH, C.BIRD_HEIGHT))


class Bird:
    def __init__(self, image):
        self.image = image
        self.x = C.BIRD_X
        self.y = C.HEIGHT * 0.45
        self.velocity = 0.0
        self.angle = 0.0
        self.reset()

    def reset(self):
        self.y = C.HEIGHT * 0.45
        self.velocity = 0.0
        self.angle = 0.0

    def flap(self):
        """Give the bird an upward boost."""
        self.velocity = C.FLAP_VELOCITY

    def update(self, dt):
        self.velocity += C.GRAVITY * dt
        if self.velocity > C.MAX_FALL_SPEED:
            self.velocity = C.MAX_FALL_SPEED
        self.y += self.velocity * dt

        # The bird cannot leave through the ceiling.
        ceiling = C.PLAY_TOP + self.height / 2
        if self.y < ceiling:
            self.y = ceiling
            if self.velocity < 0:
                self.velocity = 0

        if self.velocity < 0:
            target_angle = -26.0
        else:
            target_angle = min(85.0, (self.velocity / C.MAX_FALL_SPEED) * 85.0)
        self.angle += (target_angle - self.angle) * min(1.0, dt * 11.0)

    @property
    def width(self):
        return self.image.get_width()

    @property
    def height(self):
        return self.image.get_height()

    @property
    def rect(self):
        return pygame.Rect(
            int(self.x - self.width / 2),
            int(self.y - self.height / 2),
            self.width,
            self.height,
        )

    @property
    def hitbox(self):
        """A slightly smaller box than the sprite, so collisions feel fair."""
        return self.rect.inflate(-C.BIRD_HITBOX_INSET * 2, -C.BIRD_HITBOX_INSET * 2)

    @property
    def bottom(self):
        return self.y + self.height / 2

    def draw(self, target):
        rotated = pygame.transform.rotate(self.image, self.angle)
        target.blit(rotated, rotated.get_rect(center=(int(self.x), int(self.y))))
