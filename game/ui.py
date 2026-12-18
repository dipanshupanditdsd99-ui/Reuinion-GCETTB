"""Fonts and UI drawing helpers."""

import os

import pygame

FONT_DIR = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")

FONT_FILES = {
    "black": ["segoeuiblack.ttf", "ariblk.ttf", "impact.ttf"],
    "bold": ["segoeuib.ttf", "arialbd.ttf", "verdanab.ttf", "trebucbd.ttf"],
}

_fonts = {}


def get_font(size, weight="black"):
    """Load a system font, falling back to a generic one when unavailable."""
    key = (size, weight)
    if key not in _fonts:
        font = None
        for name in FONT_FILES.get(weight, []):
            path = os.path.join(FONT_DIR, name)
            if os.path.exists(path):
                try:
                    font = pygame.font.Font(path, size)
                    break
                except OSError:
                    continue
        if font is None:
            font = pygame.font.SysFont(None, size, bold=weight != "regular")
        _fonts[key] = font
    return _fonts[key]


def render_text(text, font, color, outline_color=None, outline_width=3):
    """Render text, optionally with a chunky outline for readability."""
    if outline_color is None:
        return font.render(text, True, color)

    base = font.render(text, True, color)
    outline = font.render(text, True, outline_color)
    size = (base.get_width() + outline_width * 2, base.get_height() + outline_width * 2)
    surface = pygame.Surface(size, pygame.SRCALPHA)
    for dx in range(-outline_width, outline_width + 1):
        for dy in range(-outline_width, outline_width + 1):
            if dx == 0 and dy == 0:
                continue
            surface.blit(outline, (outline_width + dx, outline_width + dy))
    surface.blit(base, (outline_width, outline_width))
    return surface


def draw_text(target, text, font, color, center=None, topleft=None,
              outline_color=None, outline_width=3, alpha=255):
    """Draw text at a centre point or top-left corner.

    ``alpha`` below 255 fades the text out, which the menus use to make the
    start option blink.
    """
    surface = render_text(text, font, color, outline_color, outline_width)
    if alpha < 255:
        surface = surface.copy()
        surface.set_alpha(alpha)
    rect = surface.get_rect()
    if center is not None:
        rect.center = center
    if topleft is not None:
        rect.topleft = topleft
    target.blit(surface, rect)
    return rect


def draw_panel(target, rect, bg=(18, 28, 40, 218), border=(255, 255, 255, 60), radius=18):
    """Draw a translucent rounded panel behind menu text."""
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(panel, bg, panel.get_rect(), border_radius=radius)
    pygame.draw.rect(panel, border, panel.get_rect(), width=2, border_radius=radius)
    target.blit(panel, rect.topleft)
