"""Pipe obstacles and their manager."""

import random

import pygame

from . import constants as C


class PipePair:
    """A top and bottom pipe separated by a gap."""

    def __init__(self, x, gap_center, gap):
        self.x = x
        self.gap_center = gap_center
        self.gap = gap
        self.passed = False

    def update(self, dt, speed):
        self.x -= speed * dt

    @property
    def gap_top(self):
        return self.gap_center - self.gap / 2

    @property
    def gap_bottom(self):
        return self.gap_center + self.gap / 2

    def collision_rects(self):
        """Rects for the shaft and the wider rim of both pipes."""
        cap_height = C.PIPE_CAP_HEIGHT
        overhang = C.PIPE_CAP_OVERHANG
        width = C.PIPE_WIDTH + overhang * 2

        top_shaft = pygame.Rect(int(self.x), 0, C.PIPE_WIDTH, int(self.gap_top - cap_height))
        top_cap = pygame.Rect(
            int(self.x - overhang), int(self.gap_top - cap_height), width, cap_height
        )
        bottom_cap = pygame.Rect(
            int(self.x - overhang), int(self.gap_bottom), width, cap_height
        )
        bottom_shaft = pygame.Rect(
            int(self.x), int(self.gap_bottom + cap_height), C.PIPE_WIDTH,
            int(C.PLAY_BOTTOM - (self.gap_bottom + cap_height)),
        )
        return [top_shaft, top_cap, bottom_cap, bottom_shaft]


class PipeManager:
    """Spawns, scrolls, draws and tests the pipes."""

    def __init__(self, body_image, cap_image):
        self.body = body_image
        self.cap = cap_image
        self.pipes = []
        self.elapsed = 0.0

    def reset(self):
        self.pipes = []
        self.elapsed = 0.0

    def _random_gap_center(self, gap):
        low = C.GAP_MARGIN_TOP + gap / 2
        high = C.PLAY_BOTTOM - C.GAP_MARGIN_BOTTOM - gap / 2
        if high <= low:
            high = low + 1
        return random.uniform(low, high)

    def _maybe_spawn(self, gap):
        if not self.pipes:
            spawn_x = C.WIDTH + 20
        else:
            spawn_x = self.pipes[-1].x + C.PIPE_SPACING
        if spawn_x <= C.WIDTH + 20:
            self.pipes.append(PipePair(spawn_x, self._random_gap_center(gap), gap))

    def update(self, dt, speed, gap):
        self.elapsed += dt
        if self.elapsed >= C.FIRST_PIPE_DELAY:
            self._maybe_spawn(gap)
        for pipe in self.pipes:
            pipe.update(dt, speed)
        self.pipes = [pipe for pipe in self.pipes if pipe.x + C.PIPE_WIDTH > -40]

    def passed_bird(self, bird_x):
        """Count pipes the bird has fully cleared."""
        gained = 0
        for pipe in self.pipes:
            if not pipe.passed and pipe.x + C.PIPE_WIDTH < bird_x:
                pipe.passed = True
                gained += 1
        return gained

    def collides(self, bird_rect):
        for pipe in self.pipes:
            for rect in pipe.collision_rects():
                if rect.colliderect(bird_rect):
                    return True
        return False

    def _draw_shaft(self, target, x, y_top, y_bottom):
        """Tile the shaft between two heights.

        The body image is taller than the space it has to fill, so the last
        tile would otherwise spill past the cap and show up inside the gap.
        Clipping keeps the shaft exactly between the requested bounds.
        """
        top = int(y_top)
        bottom = int(y_bottom)
        if bottom <= top:
            return

        body_height = self.body.get_height()
        if body_height <= 0:
            return

        previous_clip = target.get_clip()
        target.set_clip(pygame.Rect(int(x), top, C.PIPE_WIDTH, bottom - top))
        try:
            y = top
            while y < bottom:
                target.blit(self.body, (int(x), y))
                y += body_height
        finally:
            target.set_clip(previous_clip)

    def draw(self, target):
        for pipe in self.pipes:
            cap_height = C.PIPE_CAP_HEIGHT
            overhang = C.PIPE_CAP_OVERHANG

            self._draw_shaft(target, pipe.x, 0, pipe.gap_top - cap_height)
            self._draw_shaft(target, pipe.x, pipe.gap_bottom + cap_height, C.PLAY_BOTTOM)

            top_cap_y = int(pipe.gap_top - cap_height)
            bottom_cap_y = int(pipe.gap_bottom)
            target.blit(self.cap, (int(pipe.x - overhang), top_cap_y))
            target.blit(self.cap, (int(pipe.x - overhang), bottom_cap_y))
