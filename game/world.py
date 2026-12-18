"""Scrolling background layers."""


class Scroller:
    """Tiles a surface horizontally and scrolls it at a fraction of the speed."""

    def __init__(self, surface, factor=1.0):
        self.surface = surface
        self.factor = factor
        self.offset = 0.0

    @property
    def width(self):
        return self.surface.get_width()

    def update(self, dt, speed):
        self.offset = (self.offset + speed * dt * self.factor) % self.width

    def draw(self, target, y=0):
        x = -self.offset
        target.blit(self.surface, (round(x), y))
        target.blit(self.surface, (round(x + self.width), y))
