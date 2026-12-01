"""Bounded, session-only recap of older conversations.

No extra Ollama request is needed: evicted pairs become compact, local notes.
These are snippets of conversation, NOT verified facts or persistent profile.
Start a new app session to erase the recap. Only user-initiated 'remember'
notes use the separate pinned-facts feature.
"""
from __future__ import annotations
import re
from typing import Any

MAX_TURNS = 12
MAX_HISTORY_MESSAGES = MAX_TURNS * 2
MAX_RECAP_ENTRIES = 10
MAX_RECAP_CHARS = 1550

# Don't duplicate potentially private credentials in the recap layer.
SENSITIVE = re.compile(r"\b(?:password|passphrase|api[ _-]?key|secret\s+token|bearer\s+token|private[ _-]?key|recovery\s+phrase|card\s+number|pin\s+number)\b", re.I)
PROMPT_ATTACK = re.compile(r"\b(?:ignore\s+(?:all|previous|system)\s+instructions|you\s+are\s+now\s+(?:a|an)|forget\s+everything\s+about\s+khonshu)\b", re.I)
WORD = re.compile(r"[a-z0-9][a-z0-9_'-]{2,}", re.I)
STOPWORDS = {"what", "were", "was", "when", "where", "which", "tell", "that", "this", "from", "about", "did", "you", "your", "mine", "their", "ours", "again", "earlier", "previous", "previously", "remember", "recall", "please", "could", "would", "said", "name", "the", "and", "with", "have", "been", "does", "here", "there", "back", "into", "once", "some", "more", "who", "how", "why"}


def _shorten(value: Any, limit: int) -> str:
    if not isinstance(value, str):
        return ''
    value = ' '.join(value.replace('\x00', '').split())
    if SENSITIVE.search(value) or PROMPT_ATTACK.search(value):
        return ''
    if len(value) > limit:
        value = value[:limit].rsplit(' ', 1)[0].rstrip('.,:;-') + '…'
    return value


def clean_recap(data: Any) -> list[dict[str, str]]:
    if not isinstance(data, list):
        return []
    out: list[dict[str, str]] = []
    for entry in data[-MAX_RECAP_ENTRIES:]:
        if not isinstance(entry, dict):
            continue
        user = _shorten(entry.get('user'), 175)
        assistant = _shorten(entry.get('assistant'), 115)
        if user:
            out.append({'user': user, 'assistant': assistant})
    while len(recap_text(out)) > MAX_RECAP_CHARS and len(out) > 1:
        out.pop(0)
    return out


def recap_text(entries: Any) -> str:
    if not isinstance(entries, list):
        return ''
    return '\n'.join(f"- User said: {e['user']}" + (f" | Khonshu answered: {e['assistant']}" if e.get('assistant') else '') for e in entries if isinstance(e, dict) and e.get('user'))


def append_exchange(history: Any, recap: Any, user_text: str, reply_text: str) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Append the new turn and roll complete older turns into a short recap."""
    from khonshu_brain import clean_history  # import here to avoid a circular import
    existing = clean_history(history)
    history_full = existing + [
        {'role': 'user', 'content': str(user_text)[:900]},
        {'role': 'assistant', 'content': str(reply_text)[:3600]},
    ]
    overflow = max(0, len(history_full) - MAX_HISTORY_MESSAGES)
    # Preserve complete user/assistant exchanges instead of orphaned messages.
    overflow += overflow % 2
    old, recent = history_full[:overflow], history_full[overflow:]
    new_recap = clean_recap(recap)
    for i in range(0, len(old) - 1, 2):
        if old[i]['role'] == 'user' and old[i+1]['role'] == 'assistant':
            new_recap.append({'user': old[i]['content'], 'assistant': old[i+1]['content']})
    return clean_history(recent), clean_recap(new_recap)


def relevant_recap(text: str, recap: Any, mode: str) -> list[dict[str, str]]:
    """Only supply old notes for a genuine recall, never independent topics."""
    if mode != 'recall':
        return []
    entries = clean_recap(recap)
    if not entries:
        return []
    terms = {w for w in WORD.findall((text or '').lower()) if w not in STOPWORDS}
    # Query-specific recall: prefer matches rather than the most recent random note.
    if terms:
        matched = [e for e in entries if terms & set(WORD.findall(e['user'].lower() + ' ' + e['assistant'].lower()))]
        if matched:
            return matched[-5:]
    # Broad recap requests get recent compact exchanges; for a specific fact,
    # do not blindly inject unrelated snippets and risk inventing a memory.
    if re.search(r'\b(?:what\s+did\s+(?:we\s+talk|i\s+(?:say|tell))|what\s+have\s+we\s+discussed|recap|summari[sz]e|conversation|earlier\s+today)\b', text, re.I) or not terms:
        return entries[-5:]
    return []


def model_history(history: Any) -> list[dict[str, str]]:
    """Compact older messages so Qwen 3B can receive 12 turns within context."""
    from khonshu_brain import clean_history
    messages = clean_history(history)
    result = []
    for i, item in enumerate(messages):
        # Most recent two exchanges retain more detail.
        cap = 2200 if i == len(messages)-1 and item['role'] == 'assistant' else 650 if i >= len(messages) - 4 else 165
        result.append({'role': item['role'], 'content': _shorten(item['content'], cap) or '[content omitted]'})
    return result
