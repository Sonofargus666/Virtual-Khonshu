"""Smooth, subtle vertical hover; integer pixel coordinates preserve crisp sprite art."""
import math

MAIN_HOVER_AMPLITUDE = 8
MAIN_HOVER_PERIOD_MS = 6800

def main_hover_offset(ticks_ms: int) -> int:
    """17 vertical pixel positions (previously 9), sampled every render frame."""
    return round(MAIN_HOVER_AMPLITUDE * math.sin(2*math.pi*(ticks_ms % MAIN_HOVER_PERIOD_MS)/MAIN_HOVER_PERIOD_MS))
