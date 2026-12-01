"""Frame-time typewriter effect. Pure Python so it can be tested without Pygame.

A reply is never automatically dismissed. The user can skip the reveal at any
moment. Audio playback is handled by the UI so this module stays lightweight.
"""
from __future__ import annotations


class Typewriter:
    def __init__(self, chars_per_second: float = 62.0, punctuation: bool = False):
        self.chars_per_second = max(1.0, float(chars_per_second))
        self.punctuation = punctuation
        self.text = ''
        self.visible_count = 0
        self._fraction = 0.0
        self._wait = 0.0

    @property
    def complete(self) -> bool:
        return self.visible_count >= len(self.text)

    @property
    def visible_text(self) -> str:
        return self.text[:self.visible_count]

    def reset(self, text: str, instant: bool = False) -> None:
        self.text = text or ''
        self.visible_count = len(self.text) if instant else 0
        self._fraction = 0.0
        self._wait = 0.0

    def reveal_all(self) -> None:
        self.visible_count = len(self.text)
        self._fraction = 0.0

    def advance(self, dt_seconds: float) -> tuple[str, int]:
        """Return newly exposed characters and the count of nonspace glyphs."""
        if self.complete:
            return '', 0
        dt=max(0.0,min(float(dt_seconds),0.20))
        if self.punctuation and self._wait:
            dt=max(0.,dt-self._wait);self._wait=max(0.,self._wait-max(0.,min(float(dt_seconds),.20)))
        self._fraction += dt * self.chars_per_second
        count = int(self._fraction)
        if count <= 0:
            return '', 0
        self._fraction -= count
        previous = self.visible_count
        self.visible_count = min(len(self.text), previous + count)
        if self.punctuation:
            for i in range(previous,self.visible_count):
                c=self.text[i]
                if c in ',.;:!?':
                    self.visible_count=i+1;self._wait=.18 if c in ',;:' else .35;self._fraction=0.;break
        changed = self.text[previous:self.visible_count]
        return changed, sum(c.isalnum() for c in changed)
