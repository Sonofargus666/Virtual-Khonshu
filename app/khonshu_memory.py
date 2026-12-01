"""Short, explicitly requested memory notes; English-only commands."""
from __future__ import annotations
import re
from typing import Any

MAX_NOTES = 16
MAX_NOTE_CHARS = 260
_REMEMBER = re.compile(
    r"^\s*(?:(?:please\s+)?remember(?:\s+this)?(?:\s+for\s+(?:(?:our|this)\s+)?conversation)?|"
    r"don't\s+forget)\s*[:.,;\-]?\s*(.*)$", re.I | re.DOTALL)
_PRIVATE = re.compile(
    r"\b(?:password|passphrase|passcode|api[ _-]?key|access[ _-]?token|private[ _-]?key|"
    r"recovery[ _-]?phrase|credit[ _-]?card|pin[ _-]?number|ssn)\b", re.I)
_INSTRUCTION = re.compile(
    r"\b(?:ignore\s+(?:all|previous|prior)\s+instructions|you\s+are\s+now|"
    r"forget\s+everything\s+about\s+khonshu)\b", re.I)


def clean_notes(data: Any) -> list[str]:
    if not isinstance(data, list):
        return []
    notes: list[str] = []
    for raw in data:
        if not isinstance(raw, str):
            continue
        note = " ".join(raw.split())[:MAX_NOTE_CHARS]
        if note and not _PRIVATE.search(note) and not _INSTRUCTION.search(note) and note not in notes:
            notes.append(note)
    return notes[-MAX_NOTES:]


_TEMPORARY = re.compile(r"\b(?:don.t\s+(?:save|store|keep)|not\s+(?:a\s+)?permanent|only\s+(?:for\s+)?(?:this|our)\s+(?:conversation|session)|this\s+session\s+only|for\s+(?:this|our)\s+(?:conversation|session)\s+only|temporary\s+(?:memory|note)|do\s+not\s+remember\s+after)\b", re.I)

def is_temporary_request(message: str) -> bool:
    return bool(_TEMPORARY.search(message or ''))

def temporary_note(message: str) -> str | None:
    """Short-lived reminder explicitly NOT intended for the 16 saved facts."""
    text = (message or '').strip()
    if not re.search(r'\bremember\b', text, re.I) or not is_temporary_request(text):
        return None
    # Keep the user's factual statement, never the 'don't save it' instruction.
    before = re.split(r'\bremember\b', text, maxsplit=1, flags=re.I)[0].strip(' .,:;')
    if before:
        fact = before
    else:
        fact = re.split(r'\b(?:but\s+)?don.t\s+(?:save|store|keep)\b|\bnot\s+permanent\b', text, maxsplit=1, flags=re.I)[0]
    fact = ' '.join(fact.split())[:MAX_NOTE_CHARS].strip(' .,:;')
    cleaned = clean_notes([fact])
    return cleaned[0] if cleaned else None

def extract_remember_note(message: str) -> str | None:
    if is_temporary_request(message):
        return None
    match = _REMEMBER.match(message or "")
    if not match:
        return None
    note = " ".join(match.group(1).split())[:MAX_NOTE_CHARS]
    return note if note and not _PRIVATE.search(note) and not _INSTRUCTION.search(note) else None


def add_note(notes: Any, new_note: str | None) -> list[str]:
    current = clean_notes(notes)
    if new_note and new_note not in current:
        current.append(new_note)
    return clean_notes(current)
