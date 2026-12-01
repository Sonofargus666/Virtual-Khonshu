"""Session history is ephemeral; deliberate notes and progress are persistent."""
from __future__ import annotations
from typing import Any


def begin_new_session(state: dict[str, Any]) -> dict[str, Any]:
    state = dict(state)
    # Opening the app should NEVER begin with 6/6 chat slots already consumed.
    # Explicit notes (max 8) are a different, intentional long-term feature.
    state['chat_history'] = []
    state['chat_summary'] = []
    state['pending_offer'] = ''
    state['mood_event'] = ''
    state['mood_ttl'] = 0
    # Override stale 2.8 saves with start_in_pet_mode=true.
    state['start_in_pet_mode'] = False
    return state
