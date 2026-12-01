"""Explicit turn-following for small local language models.

A brief acceptance belongs to the immediately preceding offer; a later
reference to an offered poem can reach back through recent conversation.
This module stores no extra personal data and requires no network calls.
"""
from __future__ import annotations
from dataclasses import dataclass
import re
from typing import Any

ACCEPT_WITH_ACTION = re.compile(r"^\s*(?:yes|yeah|sure|okay|ok|go ahead)[, .!]*(?:(?:please\s+)?(?:write|read|recite|tell|show|give|do|start|make)\s+(?:it|that)(?:\s+now|\s+please)?)[.! ]*$", re.I)
OFFER_REQUEST = re.compile(r"^\s*(?:please\s+)?(?:offer\s+me|propose\s+me|suggest\s+(?:a|an)|ask\s+me\s+if\s+i(?:'d|\s+would)\s+like)\b",re.I)
ACCEPT = re.compile(r"^\s*(?:yes|yes please|yeah|yep|yup|sure|okay|ok|of course|go ahead|do it|please do|absolutely|sounds good|i'd love that|i would love that|why not|alright|let's do it)[.! ]*\s*$", re.I)
FOLLOW_UP = re.compile(r"\b(?:read|write|recite|tell|show|give|finish|continue)\b.{0,45}\b(?:poem|verse|riddle|joke|story)\b|^\s*(?:the|your|that)\s+(?:poem|verse|riddle|joke|story)\b|\b(?:read it|tell it|say it|where is it)\b", re.I)
ACTIVITY = re.compile(r"\b(poem|verse|riddle|joke|story)\b", re.I)
OFFER_CUE = re.compile(r"\b(?:would you like|shall i|should i|want me to|do you want|how about|care for|may i|can i|let me|i could|i can|perhaps a|maybe a|fancy a)\b", re.I)

@dataclass(frozen=True)
class TurnPlan:
    kind: str
    prompt: str
    context: list[dict[str,str]]
    offer: str = ''


def offered_activity(message: str) -> str:
    text = message or ''
    activity = ACTIVITY.search(text)
    if not activity:
        return ''
    # The model can speak about poetry; only a proposed activity counts.
    # A question *about* a poem is not automatically a new poem offer.
    if OFFER_CUE.search(text) or re.search(r'\b(?:a|another)\s+(?:poem|verse|riddle|joke|story)\s*\?\s*$', text, re.I):
        return 'poem' if activity.group(1).lower() == 'verse' else activity.group(1).lower()
    return ''


def offer_only_activity(text: str) -> str:
    """Explicitly requesting an offer is NOT asking for its content yet."""
    if not OFFER_REQUEST.search((text or '').strip()):
        return ''
    match = ACTIVITY.search(text)
    if not match: return ''
    kind = match.group(1).lower()
    return 'poem' if kind == 'verse' else kind


def offer_only_reply(kind: str) -> str:
    offers = {
        'poem': 'A dark poem waits beneath the moon, mortal. Shall I recite the poem?',
        'riddle': 'An old riddle would suit this evening. Shall I give you the riddle?',
        'joke': 'I have a joke worthy of the moon. Shall I tell you the joke?',
        'story': 'There is a story the shadows have kept. Shall I tell you the story?',
    }
    return offers.get(kind, offers['poem'])

def is_short_acceptance(text: str) -> bool:
    # A brief reply may contain a comma: 'Yes, please.' is still acceptance.
    normalized = re.sub(r"[\s,.!?]+", " ", (text or '').strip()).strip()
    return bool(ACCEPT.fullmatch(normalized))


def recent_offer(history: Any, *, last_only: bool = False) -> str:
    if not isinstance(history, list):
        return ''
    recent = [m for m in history[-10:] if isinstance(m, dict) and m.get('role')=='assistant']
    if last_only:
        recent = recent[-1:]
    for entry in reversed(recent):
        activity = offered_activity(str(entry.get('content','')))
        if activity:
            return activity
    return ''


def plan_turn(text: str, history: Any, pending_offer: str = '') -> TurnPlan:
    message = (text or '').strip()
    history = [dict(x) for x in history[-24:] if isinstance(x,dict) and x.get('role') in ('user','assistant') and isinstance(x.get('content'),str)] if isinstance(history,list) else []
    # When the user asks for an OFFER, do not deliver the activity yet.
    requested = offer_only_activity(message)
    if requested:
        return TurnPlan('offer', message, [], requested)
    # The direct request needs no prior offer; if one exists, retain it.
    explicit = FOLLOW_UP.search(message)
    offer = recent_offer(history, last_only=False) if explicit else ''
    if explicit:
        subject = ACTIVITY.search(message)
        kind = ('poem' if subject and subject.group(1).lower()=='verse' else subject.group(1).lower()) if subject else (offer or 'poem')
        return TurnPlan('creative', f'The user requests the {kind} now. Deliver the actual {kind} immediately, not an offer, explanation, apology, or unrelated reply. Keep your Khonshu voice and use English only. For a poem, write four short original lines on separate lines unless the user requests another length. Original user request: {message}', history[-6:], kind)
    if (is_short_acceptance(message) or ACCEPT_WITH_ACTION.fullmatch(message)) and history and history[-1].get('role')=='assistant':
        # A pending offer is valid only when the latest assistant message actually
        # contains the offer. A different intervening topic revokes it.
        offer = offered_activity(history[-1]['content'])
        if offer and pending_offer and offer != pending_offer: offer = '' 
        if offer:
            return TurnPlan('creative', f'The user ACCEPTED your previous offer to present a {offer}. Deliver the actual {offer} NOW. Do not ask permission again. Answer in English only. For a poem, write four short original lines on separate lines.', history[-4:], offer)
        return TurnPlan('followup', message, history[-4:])
    return TurnPlan('normal', message, [])


def valid_creative_answer(answer: str, kind: str) -> bool:
    answer = (answer or '').strip()
    if len(answer)<28 or re.search(r'\b(?:would you like|shall i|want me to|how about a|i could)\b', answer, re.I):
        return False
    if kind=='poem':
        lines = [x.strip() for x in answer.splitlines() if x.strip()]
        return len(lines)>=3 and all(len(line)<120 for line in lines[:6])
    return True


def creative_fallback(kind: str) -> str:
    if kind=='poem':
        return ("The moon keeps watch above the stone,\n"
                "A crown of silver, cold and lone.\n"
                "Your boredom knocks; I bar the gate.\n"
                "Go make some trouble. Do not be late.")
    if kind=='riddle':
        return 'A riddle, mortal: I follow you by day but flee the dark. What am I? Your shadow.'
    if kind=='joke':
        return 'A joke? The sun asked for a promotion. I told it to stop making everything about itself.'
    return 'Once, a mortal tried to outrun the moon. At dawn, the moon was still there. The mortal finally went to bed.'


# User-established fictional relationship cues; session-scoped and never saved
# as permanent personal facts. This is intentionally narrower than a full
# personality memory so unrelated questions are not contaminated.
WHO_AM_I = re.compile(r"^\s*(?:who\s+am\s+i(?:\s+to\s+you)?|what\s+am\s+i\s+to\s+you|who\s+do\s+you\s+think\s+i\s+am)\s*[?.!]*\s*$", re.I)
USER_CALLS_SELF_SON = re.compile(r"\b(?:your\s+(?:beloved\s+|dear\s+|own\s+)?son|i(?:'m|\s+am)\s+your\s+(?:beloved\s+|dear\s+)?son)\b", re.I)
NEGATED_SON = re.compile(r"\b(?:not|never)\s+(?:your\s+|a\s+)?(?:beloved\s+|dear\s+)?son\b", re.I)


def recent_familial_reply(text: str, history: Any) -> str:
    """Resolve an explicit recent self-reference when immediately asked about it.

    Only examines the two most recent USER turns to avoid hallucinating a long-
    lasting familial identity or carrying it into unrelated conversations.
    """
    if not WHO_AM_I.fullmatch((text or '').strip()) or not isinstance(history, list):
        return ''
    recent_users = [str(m.get('content', '')) for m in history[-5:]
                    if isinstance(m, dict) and m.get('role') == 'user'][-2:]
    for previous in reversed(recent_users):
        if USER_CALLS_SELF_SON.search(previous) and not NEGATED_SON.search(previous):
            return "My beloved son, of course. Tired, troublesome, and still under the moon's watch."
    return ''
