"""Renders game frames to PNG without opening a window, for visual checks.

    python tools/screenshot.py
"""

import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame

from game.app import Game

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots")
DT = 1 / 60


def shot(game, name):
    pygame.image.save(game.screen, os.path.join(OUT, name + ".png"))
    print("saved", name)


def main():
    os.makedirs(OUT, exist_ok=True)
    game = Game()
    # Keep visual checks from replacing the player's stored high score.
    game.best = 100000

    for _ in range(40):
        game._update(DT)
        game._draw()
    shot(game, "01_menu")

    game._run_action("start")
    for i in range(360):
        game._update(DT)
        if i % 42 == 0:
            game._flap()
        game._draw()
    print("state:", game.state, "score:", game.score, "speed:", round(game.speed), "gap:", round(game.gap))
    shot(game, "02_play")

    game._enter_boss_level()
    game._draw()
    shot(game, "03_boss_intro")

    game.boss.intro_timer = 0
    game.boss.shoot()
    for i in range(30):
        game._update(DT)
        if i % 30 == 0:
            game._flap()
        game._draw()
    shot(game, "04_boss")

    game._die()
    for _ in range(80):
        game._update(DT)
        game._draw()
    shot(game, "05_gameover")
    print("state:", game.state, "score:", game.score, "best:", game.best)


if __name__ == "__main__":
    main()
