"""The Alumini boss encounter."""

import math

import pygame

from . import assets
from . import constants as C


class Projectile:
    """A glowing shot fired by the boss."""

    def __init__(self, x, y):
        self.rect = pygame.Rect(
            int(x - C.BOSS_PROJECTILE_SIZE / 2),
            int(y - C.BOSS_PROJECTILE_SIZE / 2),
            C.BOSS_PROJECTILE_SIZE,
            C.BOSS_PROJECTILE_SIZE,
        )
        self.velocity = -C.BOSS_PROJECTILE_SPEED

    def update(self, dt):
        self.rect.x += self.velocity * dt

    def draw(self, target):
        center = self.rect.center
        pygame.draw.circle(target, (255, 188, 54), center, self.rect.width // 2)
        pygame.draw.circle(
            target,
            (255, 245, 190),
            center,
            max(2, self.rect.width // 5),
        )


def build_boss_sprite():
    """Draw the fallback Alumini sprite with pygame shapes."""
    surface = pygame.Surface((C.BOSS_WIDTH, C.BOSS_HEIGHT), pygame.SRCALPHA)
    width, height = surface.get_size()

    outline = (38, 31, 58, 255)
    body = (104, 86, 142, 255)
    wing = (73, 61, 108, 255)
    eye = (255, 86, 70, 255)

    # Angular wings behind the body.
    left_wing = [
        (18, 62),
        (0, 24),
        (44, 34),
        (34, 78),
    ]
    pygame.draw.polygon(surface, wing, left_wing)
    pygame.draw.lines(surface, outline, True, left_wing + [left_wing[0]], 5)
    right_wing = [
        (width - 18, 62),
        (width, 24),
        (width - 44, 34),
        (width - 34, 78),
    ]
    pygame.draw.polygon(surface, wing, right_wing)
    pygame.draw.lines(surface, outline, True, right_wing + [right_wing[0]], 5)

    # Metallic body and head.
    body_rect = pygame.Rect(22, 28, width - 44, height - 48)
    pygame.draw.ellipse(surface, outline, body_rect.inflate(10, 10))
    pygame.draw.ellipse(surface, body, body_rect)
    head_rect = pygame.Rect(45, 6, width - 90, height // 2)
    pygame.draw.ellipse(surface, outline, head_rect.inflate(10, 10))
    pygame.draw.ellipse(surface, body, head_rect)

    # Brow, eyes and beak make the boss look ready for a fight.
    pygame.draw.line(
        surface,
        outline,
        (50, 35),
        (width // 2 - 12, 48),
        width=8,
    )
    pygame.draw.line(
        surface,
        outline,
        (width - 50, 35),
        (width // 2 + 12, 48),
        width=8,
    )
    pygame.draw.circle(surface, eye, (width // 2 - 24, 55), 13)
    pygame.draw.circle(surface, eye, (width // 2 + 24, 55), 13)
    pygame.draw.circle(surface, (30, 24, 40), (width // 2 - 24, 55), 6)
    pygame.draw.circle(surface, (30, 24, 40), (width // 2 + 24, 55), 6)
    beak = [
        (width // 2 - 17, 70),
        (width // 2 + 17, 70),
        (width // 2, 92),
    ]
    pygame.draw.polygon(surface, (244, 169, 47, 255), beak)
    pygame.draw.lines(surface, outline, True, beak + [beak[0]], 3)

    # Chest plate and bolts.
    chest = pygame.Rect(width // 2 - 35, 96, 70, 40)
    pygame.draw.rect(
        surface,
        (55, 48, 78, 255),
        chest,
        border_radius=10,
    )
    pygame.draw.rect(surface, outline, chest, width=4, border_radius=10)
    for x in (width // 2 - 20, width // 2 + 20):
        pygame.draw.circle(surface, (196, 181, 215, 255), (x, 116), 5)

    # Feet.
    pygame.draw.line(surface, outline, (width // 2 - 24, height - 24), (width // 2 - 42, height - 3), 7)
    pygame.draw.line(surface, outline, (width // 2 + 24, height - 24), (width // 2 + 42, height - 3), 7)

    return surface


class Boss:
    """Alumini: a moving boss that fires shots and can be rammed."""

    def __init__(self, image=None):
        self.image = image if image is not None else build_boss_sprite()
        self.max_health = C.BOSS_MAX_HEALTH
        self.reset()

    def reset(self):
        self.health = self.max_health
        self.x = C.BOSS_START_X
        self.y = C.BOSS_BASE_Y
        self.elapsed = 0.0
        self.intro_timer = C.BOSS_INTRO_DURATION
        self.shoot_timer = C.BOSS_FIRST_SHOT_DELAY
        self.invulnerable_timer = 0.0
        self.flash_timer = 0.0
        self.projectiles = []

    @property
    def alive(self):
        return self.health > 0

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
        """A forgiving body box that is slightly smaller than the art."""
        return self.rect.inflate(-18, -18)

    def update(self, dt):
        self.elapsed += dt
        self.intro_timer = max(0.0, self.intro_timer - dt)
        self.invulnerable_timer = max(0.0, self.invulnerable_timer - dt)
        self.flash_timer = max(0.0, self.flash_timer - dt)

        self.x = C.BOSS_BASE_X + math.sin(
            self.elapsed * C.BOSS_MOVE_SPEED_X
        ) * C.BOSS_MOVE_RANGE_X
        self.y = C.BOSS_BASE_Y + math.sin(
            self.elapsed * C.BOSS_MOVE_SPEED_Y
        ) * C.BOSS_MOVE_RANGE_Y

        if self.intro_timer <= 0:
            self.shoot_timer -= dt
            if self.shoot_timer <= 0:
                self.shoot_timer += C.BOSS_SHOT_INTERVAL
                self.shoot()

        for projectile in self.projectiles:
            projectile.update(dt)
        self.projectiles = [
            projectile for projectile in self.projectiles if projectile.rect.right > -30
        ]

    def shoot(self):
        """Fire one shot and return whether a new shot was created."""
        before = len(self.projectiles)
        self.projectiles.append(
            Projectile(self.x - self.width / 2 + 16, self.y + 8)
        )
        return len(self.projectiles) > before

    def damage(self):
        """Damage Alumini once, unless the boss is still flashing."""
        if not self.alive or self.invulnerable_timer > 0:
            return False
        self.health -= 1
        self.invulnerable_timer = C.BOSS_HIT_COOLDOWN
        self.flash_timer = 0.22
        return True

    def collides(self, bird_rect):
        return self.hitbox.colliderect(bird_rect)

    def projectile_collides(self, bird_rect):
        # Use a slightly smaller hit box than the visible shot so near misses
        # are forgiving for the player.
        return any(
            projectile.rect.inflate(-6, -6).colliderect(bird_rect)
            for projectile in self.projectiles
        )

    def draw(self, target):
        if self.flash_timer > 0:
            # A quick pale flash makes each successful hit obvious.
            flash = self.image.copy()
            flash.fill((255, 245, 210, 0), special_flags=pygame.BLEND_RGBA_ADD)
            target.blit(flash, self.rect.topleft)
        else:
            target.blit(self.image, self.rect.topleft)

        for projectile in self.projectiles:
            projectile.draw(target)


def build_boss_image():
    """Load an optional custom boss art, or build the built-in sprite."""
    image = assets.load_image("boss")
    if image is None:
        return build_boss_sprite()
    return assets.scale_to_fit(
        assets.to_rgba(image),
        (C.BOSS_WIDTH, C.BOSS_HEIGHT),
    )
