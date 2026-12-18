"""Sound effects generated entirely in code - the game ships with no audio files.

Each effect is synthesised into a small WAV file on first run and cached in
assets/sfx so subsequent launches start instantly.
"""

import math
import os
import random
import wave
from array import array

import pygame

RATE = 44100


def _write_wav(path: str, samples) -> None:
    """Write mono 16-bit PCM samples to a WAV file."""
    frames = array("h")
    for value in samples:
        clipped = max(-1.0, min(1.0, value))
        frames.append(int(clipped * 32000))
    with wave.open(path, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(frames.tobytes())


def _flap():
    """Short upward chirp with a puff of air."""
    count = int(RATE * 0.13)
    phase = 0.0
    samples = []
    for i in range(count):
        t = i / RATE
        progress = i / count
        frequency = 520.0 + 560.0 * progress
        phase += 2.0 * math.pi * frequency / RATE
        envelope = math.exp(-15.0 * t)
        air = (random.random() * 2.0 - 1.0) * 0.22 * math.exp(-42.0 * t)
        samples.append((math.sin(phase) * 0.55 + air) * envelope)
    return samples


def _score():
    """Bright two-note chime."""
    count = int(RATE * 0.30)
    samples = []
    for i in range(count):
        t = i / RATE
        envelope = math.exp(-9.0 * t)
        wave_sum = (
            math.sin(2.0 * math.pi * 988.0 * t) * 0.50
            + math.sin(2.0 * math.pi * 1319.0 * t) * 0.32
            + math.sin(2.0 * math.pi * 1976.0 * t) * 0.14
        )
        samples.append(wave_sum * envelope)
    return samples


def _hit():
    """Dull impact thud."""
    count = int(RATE * 0.30)
    phase = 0.0
    samples = []
    for i in range(count):
        t = i / RATE
        frequency = 230.0 * math.exp(-3.4 * t) + 55.0
        phase += 2.0 * math.pi * frequency / RATE
        envelope = math.exp(-8.0 * t)
        crunch = (random.random() * 2.0 - 1.0) * 0.28 * math.exp(-26.0 * t)
        samples.append((math.sin(phase) * 0.70 + crunch) * envelope)
    return samples


def _die():
    """Descending falling tone."""
    count = int(RATE * 0.55)
    phase = 0.0
    samples = []
    for i in range(count):
        t = i / RATE
        frequency = 430.0 * math.exp(-2.4 * t) + 65.0
        phase += 2.0 * math.pi * frequency / RATE
        envelope = math.exp(-4.0 * t)
        samples.append(math.sin(phase) * 0.55 * envelope)
    return samples


GENERATORS = {
    "flap": _flap,
    "score": _score,
    "hit": _hit,
    "die": _die,
}


class AudioManager:
    """Owns the mixer and the generated sound effects."""

    def __init__(self, cache_dir: str):
        self.enabled = False
        self.muted = False
        self.sounds = {}

        try:
            pygame.mixer.init(frequency=RATE, size=-16, channels=2, buffer=512)
            self.enabled = True
        except pygame.error:
            self.enabled = False
            return

        try:
            os.makedirs(cache_dir, exist_ok=True)
        except OSError:
            self.enabled = False
            return

        for name, generator in GENERATORS.items():
            path = os.path.join(cache_dir, name + ".wav")
            try:
                if not os.path.exists(path):
                    _write_wav(path, generator())
                self.sounds[name] = pygame.mixer.Sound(path)
            except (OSError, pygame.error, wave.Error):
                continue

    def play(self, name: str, volume: float = 1.0) -> None:
        """Play a named effect if audio is available."""
        if not self.enabled or self.muted:
            return
        sound = self.sounds.get(name)
        if sound is None:
            return
        try:
            sound.set_volume(volume)
            sound.play()
        except pygame.error:
            pass

    def toggle_mute(self) -> bool:
        """Flip the mute flag and report the new state."""
        self.muted = not self.muted
        return self.muted
