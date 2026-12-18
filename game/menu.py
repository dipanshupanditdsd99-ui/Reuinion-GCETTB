"""Menus with keyboard and mouse selection.

Used by the opening page and by the pause screen. A menu is a vertical list
of :class:`MenuItem` rows with one highlighted selection that can be moved
with the arrow keys or the mouse and activated with Enter, Space or a click.
"""

import pygame

from . import constants as C
from .ui import draw_text


class MenuItem:
    """A single selectable row."""

    def __init__(self, label, action, blink=False):
        self.label = label
        self.action = action
        self.blink = blink


class Menu:
    """A vertical list of options with a highlighted selection."""

    def __init__(self, items, center=(480, 320), width=360, row_height=48):
        self.items = list(items)
        self.center = center
        self.width = width
        self.row_height = row_height
        self.index = 0
        self.clock_time = 0.0

    # ------------------------------------------------------------------
    # state
    # ------------------------------------------------------------------
    @property
    def current(self):
        return self.items[self.index]

    def move(self, delta):
        """Move the selection, wrapping around at both ends."""
        self.index = (self.index + delta) % len(self.items)
        self.clock_time = 0.0

    def select(self, index):
        """Highlight a row directly, e.g. after a mouse hover."""
        if 0 <= index < len(self.items) and index != self.index:
            self.index = index
            self.clock_time = 0.0

    def find(self, action):
        """Return the item with the given action, or None."""
        for item in self.items:
            if item.action == action:
                return item
        return None

    def activate(self):
        """Return the action of the selected item."""
        return self.current.action

    def update(self, dt):
        self.clock_time += dt

    # ------------------------------------------------------------------
    # layout
    # ------------------------------------------------------------------
    def item_rects(self):
        """Hit box of every row, ordered top to bottom."""
        rects = []
        top = self.center[1] - len(self.items) * self.row_height / 2
        for i in range(len(self.items)):
            rect = pygame.Rect(0, 0, self.width, self.row_height)
            rect.center = (self.center[0], int(top + (i + 0.5) * self.row_height))
            rects.append(rect)
        return rects

    def hit_test(self, pos):
        """Index of the row under ``pos``, or None when the click missed."""
        for i, rect in enumerate(self.item_rects()):
            if rect.collidepoint(pos):
                return i
        return None

    # ------------------------------------------------------------------
    # drawing
    # ------------------------------------------------------------------
    def _blink_alpha(self, low=80, high=255, speed=1.6):
        """Smooth 0..1 pulse used to make an item blink."""
        phase = (self.clock_time * speed) % 2.0
        t = phase if phase < 1.0 else 2.0 - phase
        return int(low + (high - low) * t)

    def _draw_highlight(self, target, rect):
        """A soft bar behind the selected row."""
        glow = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(glow, (255, 255, 255, 30), glow.get_rect(), border_radius=14)
        target.blit(glow, rect.topleft)

    def _draw_arrow(self, target, rect):
        """A small triangle pointing at the selected row.

        It is anchored to the fixed row rect rather than the text, so it does
        not jump sideways when the selection moves to a wider label.
        """
        size = 9
        x = rect.left + 34
        y = rect.centery
        pygame.draw.polygon(
            target,
            C.GOLD,
            [(x - size, y), (x + size, y - size), (x + size, y + size)],
        )

    def draw(self, target, font, idle_color=(208, 222, 238)):
        """Render every row, highlighting and marking the selected one."""
        rects = self.item_rects()
        for i, item in enumerate(self.items):
            rect = rects[i]
            selected = i == self.index
            if selected:
                color = C.GOLD
            else:
                color = idle_color
            alpha = self._blink_alpha() if item.blink else 255

            if selected:
                self._draw_highlight(target, rect)

            draw_text(
                target,
                item.label,
                font,
                color,
                center=rect.center,
                outline_color=C.TEXT_OUTLINE,
                outline_width=3,
                alpha=alpha,
            )
            if selected:
                self._draw_arrow(target, rect)
