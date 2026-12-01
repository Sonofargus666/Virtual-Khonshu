"""Generate ORIGINAL, low-volume retro dialogue sounds (not game sound samples).
No external dependencies. Files included with the Windows ZIP.
"""
from __future__ import annotations
from pathlib import Path
import math
import struct
import wave

RATE = 44100
DURATION = 0.050
FREQS = (245.0, 265.0, 285.0)


def build(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for index, frequency in enumerate(FREQS):
        samples = []
        for i in range(int(RATE * DURATION)):
            t = i / RATE
            # A tiny triangle-ish chirp with a soft 8-bit square edge.
            pitch = frequency * (1.06 - 0.11 * t / DURATION)
            phase = (pitch * t) % 1.0
            triangle = 1.0 - 4.0 * abs(phase - .5)
            square = 1.0 if phase < .5 else -1.0
            attack = min(1.0, t / .003)
            decay = (max(0, 1.0 - t / DURATION)) ** 2.3
            amplitude = 0.16 * attack * decay
            sample = max(-1.0, min(1.0, amplitude * (0.65 * triangle + 0.35 * square)))
            samples.append(int(sample * 32767))
        path = directory / f'khonshu_blip_{index+1}.wav'
        with wave.open(str(path), 'wb') as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(RATE)
            audio.writeframes(struct.pack('<' + 'h' * len(samples), *samples))


if __name__ == '__main__':
    build(Path(__file__).resolve().parent)
