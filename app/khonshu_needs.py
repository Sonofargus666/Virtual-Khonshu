"""Optional flavour-only ritual energy: no loss of achievements or currency."""
import math
import time

INTERVAL = 1800  # one point every half hour, including offline time

def refresh_energy(state, now=None):
    now = time.time() if now is None else float(now)
    energy = max(0, min(100, int(state.get('offer_energy', 0))))
    stamp = state.get('offer_energy_at')
    if not isinstance(stamp, (int, float)) or not math.isfinite(stamp) or stamp <= 0 or stamp > now:
        state['offer_energy_at'] = now
        state['offer_energy'] = energy
        return energy
    steps = int((now - stamp) // INTERVAL)
    state['offer_energy'] = max(0, energy - steps)
    state['offer_energy_at'] = stamp + steps * INTERVAL if state['offer_energy'] else now
    return state['offer_energy']

def add_offering(state, now=None):
    now = time.time() if now is None else float(now)
    energy = refresh_energy(state, now)
    state['offer_energy'] = min(100, energy + 10)
    if energy == 0:
        state['offer_energy_at'] = now
    return state['offer_energy']
