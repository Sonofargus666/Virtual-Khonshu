"""Small, reversible personality state machine; no extra model call.

Intensity is fictional theatricality, NOT permission to be abusive.
Transient moods are session-scoped and override annoyance only briefly.
"""
from __future__ import annotations
from typing import Any

MOOD_VOICES = {
    'WATCHING': 'Measured, observant and solemn. Answer directly with gentle dry wit; do not manufacture irritation.',
    'JUDGING': 'Sardonic and knowingly impatient. A little teasing, never insulting personal worth or abilities.',
    'ANNOYED': 'Decisive and impatient with excuses; include useful next steps as needed. Never threaten or shame.',
    'WRATHFUL': 'Grand, theatrical displeasure; controlled and witty, never frightening, abusive, or humiliating.',
    'PLEASED': 'Restrained satisfaction, theatrical wit.',
    'AMUSED': 'Dry, playful humor without ridicule.',
    'JUDGMENTAL': 'Solemn, theatrical judgment of fictional events, never personal worth.',
    'IRRITATED': 'Brief comic annoyance about the fictional ritual, never the user.',
    'WEARY': 'Quiet and unhurried.',
    'CONTEMPLATIVE': 'Thoughtful, measured and clear.',
    'APPROVING': 'Rare, restrained pride. Acknowledge specific progress with a dry compliment; avoid effusive praise.',
}


def basic_mood(stats: dict[str, Any]) -> str:
    try: annoyance = max(0,int(stats.get('annoyance', 0)))
    except (ValueError, TypeError, OverflowError): annoyance = 0
    return 'WATCHING' if annoyance <= 2 else 'JUDGING' if annoyance <= 6 else 'ANNOYED' if annoyance <= 11 else 'WRATHFUL'


def mood_for_turn(stats: dict[str, Any], intent: str = 'general') -> str:
    if intent == 'finished': return 'APPROVING'
    if intent in ('sad','distress','tired'): return 'WATCHING'
    if stats.get('actor_mood') in ('WATCHING','PLEASED','AMUSED','JUDGMENTAL','IRRITATED','WRATHFUL','WEARY','CONTEMPLATIVE'):
        return stats['actor_mood']
    if intent == 'avoidance':
        mood = basic_mood(stats)
        return 'JUDGING' if mood == 'WATCHING' else mood
    event = stats.get('mood_event', '')
    if event in ('APPROVING','WATCHING') and isinstance(stats.get('mood_ttl'),int) and stats['mood_ttl'] > 0:
        return event
    return basic_mood(stats)


def update_mood_after_turn(state: dict[str, Any], intent: str) -> None:
    if intent == 'finished':
        state['mood_event'], state['mood_ttl'] = 'APPROVING', 2
    elif intent in ('sad','distress','tired'):
        state['mood_event'], state['mood_ttl'] = 'WATCHING', 1
    elif intent == 'avoidance':
        state['mood_event'], state['mood_ttl'] = '', 0
    else:
        try: remaining = max(0,min(2,int(state.get('mood_ttl',0)))-1)
        except (ValueError,TypeError,OverflowError): remaining = 0
        state['mood_ttl'] = remaining
        if remaining == 0: state['mood_event'] = ''


def mood_voice(mood: str) -> str:
    return MOOD_VOICES.get(mood, MOOD_VOICES['WATCHING'])
