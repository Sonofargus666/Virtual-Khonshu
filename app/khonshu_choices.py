"""English-only choices inside Talk, not an unrelated random Challenge menu."""
from __future__ import annotations
from dataclasses import dataclass
import re
import string


@dataclass(frozen=True)
class ChoicePrompt:
    topic: str
    left: str
    right: str
    source: str = "talk"
    language: str = "en"  # Kept for compatibility with old saves; always English.


DECISION_CUE = re.compile(
    r"(?:\bcan't decide\b|\bcannot decide\b|\bcan.t choose\b|"
    r"\bwhich should i (?:choose|pick|do)\b|\bshould i\b.{0,80}\bor\b|"
    r"\bhelp me (?:choose|decide)\b|\bchoose (?:for me|between)\b|"
    r"\bindecisive\b|\bi'm torn between\b|\bi am torn between\b)", re.I)


def wants_choice(text: str) -> bool:
    return bool(text and DECISION_CUE.search(text))


def _short(text: str) -> str:
    text = text.strip().strip(string.punctuation)
    text = re.sub(r"\s+", " ", text)
    return text[:29].rstrip()


def _direct_pair(text: str) -> tuple[str, str] | None:
    # Recover the options from an English question without translating them.
    for pattern in (
        r"\bbetween\s+(.{2,55}?)\s+and\s+(.{2,55}?)(?:[?.!]|$)",
        r"\b(?:should i|whether i should|whether to)\s+(.{2,55}?)\s+or\s+(.{2,55}?)(?:[?.!]|$)",
    ):
        match = re.search(pattern, text, re.I)
        if match:
            left, right = _short(match.group(1)), _short(match.group(2))
            if 2 <= len(left) <= 29 and 2 <= len(right) <= 29 and left.casefold() != right.casefold():
                return left, right
    return None


def _context_pair(text: str) -> tuple[str, str, str]:
    t = text.casefold()
    if re.search(r"\b(?:study|exam|homework|assignment)\b", t):
        return "study", "Study 20 min", "Rest 10 min"
    if re.search(r"\b(?:tired|exhausted|sleep|rest)\b", t):
        return "rest", "Rest 10 min", "Sleep early"
    if re.search(r"\b(?:project|report|deadline|task|work)\b", t):
        return "work", "Start for 15 min", "Plan for 5 min"
    if re.search(r"\b(?:draw|paint|sketch|art)\b", t):
        return "art", "Sketch 10 min", "Gather references"
    if re.search(r"\b(?:go out|going out|walk)\b", t):
        return "going out", "Go for a walk", "Prepare first"
    return "next step", "Take one small step", "Rest 10 min"


def propose_choice(text: str) -> ChoicePrompt | None:
    if not wants_choice(text):
        return None
    direct = _direct_pair(text)
    if direct:
        return ChoicePrompt(re.sub(r"\s+", " ", text.strip())[:90], *direct)
    topic, left, right = _context_pair(text)
    return ChoicePrompt(topic, left, right)


def selection_message(choice: ChoicePrompt, select_left: bool) -> str:
    label = choice.left if select_left else choice.right
    return (f"Regarding our two options about {choice.topic}: I choose '{label}'. "
            "Respond briefly in your Khonshu voice. Choosing an option is not proof that the work was performed. "
            "Reply in English only.")


def choice_buttons_text(choice: ChoicePrompt) -> str:
    return "Choose your next move, mortal."
