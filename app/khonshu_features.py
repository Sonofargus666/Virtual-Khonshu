"""Settings and fictional protection rituals. English only."""
from __future__ import annotations
import random
import re
from typing import Any

COFFEE_OPTIONS = (0, 5, 10, 15, 20, 30, 45, 60, 90, 120)
DEFAULT_COFFEE_MINUTES = 30


def normalize_coffee_minutes(value: Any) -> int:
    try:
        n = int(value)
    except (TypeError, ValueError, OverflowError):
        return DEFAULT_COFFEE_MINUTES
    return n if n in COFFEE_OPTIONS else DEFAULT_COFFEE_MINUTES


def step_coffee_minutes(current: Any, direction: int) -> int:
    current = normalize_coffee_minutes(current)
    i = COFFEE_OPTIONS.index(current)
    return COFFEE_OPTIONS[max(0, min(len(COFFEE_OPTIONS) - 1, i + (1 if direction > 0 else -1)))]


def wants_protection(text: str) -> bool:
    t = text.casefold().strip()
    return bool(re.search(r"\b(?:protect|protection|bless|blessing|keep\s+me\s+safe|"
                          r"(?:i(?:'m| am)\s+(?:going\s+out|leaving))|heading\s+out|going\s+outside)\b", t))


def blessing_message(language: str = 'en', rng: random.Random | None = None,
                     request_text: str = '') -> str:
    """Always English, including calls from older saves with language='tr'."""
    r = rng or random
    dramatic = bool(re.search(r"\b(?:dramatic|epic|theatrical|grand|mystical)\b", request_text.casefold()))
    if dramatic:
        return ("DECREE OF THE MOON\nLet the night thunder and shadows gather. Walk on, mortal. "
                "Keep your wits; I will not excuse your carelessness. Return safely. Courage, not invincibility.")
    return r.choice([
        "MOON'S BLESSING\nGo, mortal. Take your keys and keep your wits. The moon will not tidy up every careless choice. Return safely.",
        "MOON'S DECREE\nThe road awaits. Watch where you step, mortal. I grant you a few stern words, not a force field. Return safely.",
        "PROTECTIVE RITUAL\nLet the shadows gather. Keep your judgment sharper than your excuses, mortal. Go wisely; return intact.",
    ])


def simple_blessing_request(text: str) -> bool:
    if not wants_protection(text):
        return False
    return not bool(re.search(
        r"\b(?:then|also|plus|and\s+(?:tell|remind|explain|answer|summarize|what|why|how)|"
        r"remind\s+me|what\s+(?:was|is))\b", text.casefold()))
