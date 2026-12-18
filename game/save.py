"""Persistent high score storage (best score survives restarts)."""

import json
import os
import sys
from pathlib import Path


APP_NAME = "ReuinionGCETTB"
LEGACY_APP_NAME = "SkyHopper"


def _save_path() -> Path:
    base = os.environ.get("APPDATA")
    if base:
        return Path(base) / APP_NAME / "save.json"
    return Path.home() / ".reuinion_gcettb" / "save.json"


def _legacy_save_path() -> Path:
    base = os.environ.get("APPDATA")
    if base:
        return Path(base) / LEGACY_APP_NAME / "save.json"
    return Path.home() / ".skyhopper" / "save.json"


def _local_path() -> Path:
    """A place next to the game itself, used when the profile is not writable."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "save.json"
    return Path(__file__).resolve().parent.parent / "save.json"


def _read_best(path: Path) -> int:
    """Read one best-score file, returning 0 for missing or invalid data."""
    try:
        if not path.exists():
            return 0
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return 0
        return max(0, int(data.get("best", 0)))
    except (OSError, ValueError, TypeError):
        return 0


def load_best() -> int:
    """Return the stored best score, or 0 if there is none."""
    paths = (_save_path(), _legacy_save_path(), _local_path())
    best = max((_read_best(path) for path in paths), default=0)

    # Keep the renamed profile up to date with an older or fallback score.
    if best > 0 and _read_best(_save_path()) < best:
        save_best(best)
    return best


def save_best(score: int) -> bool:
    """Persist the best score. Returns True on success."""
    try:
        path = _save_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"best": int(score)}), encoding="utf-8")
        return True
    except OSError:
        # Fall back to a file next to the game as a last resort.
        try:
            local = _local_path()
            local.write_text(json.dumps({"best": int(score)}), encoding="utf-8")
            return True
        except OSError:
            return False
