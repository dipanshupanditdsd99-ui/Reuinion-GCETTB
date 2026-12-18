"""Reuinion GCETTB - a Flappy Bird style game for PC.

Run with:  python main.py

The packaged version (ReuinionGCETTB.exe) uses the same entry point. Passing
``--selftest`` runs the game head-less for a moment and exits, which is
used to check that a build works. Pass ``--boss`` to launch directly into
the Alumini boss fight.
"""

import math
import os
import sys
import tempfile
from pathlib import Path


def selftest():
    """Play a few head-less frames and report whether everything works."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

    from game import constants as C
    from game.app import Game, STATE_BOSS, STATE_VICTORY

    game = Game()
    for _ in range(120):
        game._update(1 / 60)
        game._draw()

    direct_game = Game(start_in_boss=True)
    direct_game._draw()
    if direct_game.state != STATE_BOSS:
        raise RuntimeError("direct boss launch did not start the boss fight")

    game._run_action("start")
    for i in range(180):
        game._update(1 / 60)
        if i % 40 == 0:
            game._flap()
        game._draw()

    # Verify that point 20 enters the Alumini boss encounter.
    game.score = C.BOSS_LEVEL_SCORE - 1
    game.bird.reset()
    game.pipes.passed_bird = lambda _bird_x: 1
    game._update_play(1 / 60)
    if game.state != STATE_BOSS:
        raise RuntimeError("boss level did not start at score 20")

    for i in range(30):
        game._update(1 / 60)
        if i % 20 == 0:
            game._flap()
        game._draw()

    # Verify the victory path without changing the stored best score.
    game.best = 100000
    game.boss.health = 1
    game.boss.invulnerable_timer = 0
    collision_time = 3 * math.pi / (2 * C.BOSS_MOVE_SPEED_X)
    game.boss.elapsed = collision_time
    game.bird.y = C.BOSS_BASE_Y + math.sin(
        (collision_time + 1 / 60) * C.BOSS_MOVE_SPEED_Y
    ) * C.BOSS_MOVE_RANGE_Y
    game.bird.velocity = 0
    game._update_boss(1 / 60)
    game._draw()
    if game.state != STATE_VICTORY:
        raise RuntimeError("boss victory state was not entered")

    report = (
        f"selftest ok - score {game.score}, best {game.best}, "
        f"state {game.state}, bird {game.bird.image.get_size()}, "
        f"boss {game.boss.image.get_size()}"
    )
    print(report)

    # A windowed build has no console, so the result is written to a file
    # as well.
    try:
        path = Path(tempfile.gettempdir()) / "reuinion_gcettb_selftest.txt"
        path.write_text(report, encoding="utf-8")
    except OSError:
        pass

    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    from game.app import run

    run(start_in_boss="--boss" in sys.argv)
