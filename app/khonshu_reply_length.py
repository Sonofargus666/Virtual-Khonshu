"""Content-aware response budgets, separate from personality and vocabulary."""
import re
from dataclasses import dataclass

MAX_REPLY_CHARS = 3600
MAX_USER_CHARS = 900

@dataclass(frozen=True)
class ReplyBudget:
    name: str
    tokens: int
    chars: int
    guidance: str

BRIEF = ReplyBudget('brief', 128, 640, 'Respond briefly, normally one or two sentences. Respect exact word, sentence, line or number constraints.')
NORMAL = ReplyBudget('normal', 360, 1800, 'Give a useful complete answer, normally two to six sentences. Add explanation or an example if useful; do not pad simple requests.')
DETAILED = ReplyBudget('detailed', 800, MAX_REPLY_CHARS, 'Give a developed answer, typically several short paragraphs or numbered steps with examples where useful. Explain reasoning and answer all parts. Do not stop after a single generic line. Plain language still applies; do not pad.')

# Explicit constraints outrank implicit complexity. Avoid treating "a short circuit"
# or "a long time" as an instruction about answer length.
SHORT = re.compile(r'\b(?:keep (?:it|your (?:answer|reply)) (?:short|brief|concise)|(?:answer|reply|respond) (?:briefly|concisely|in (?:one|1|two|2) sentences?)|(?:in|exactly|only|just|give me) (?:one|1|two|2) (?:short )?sentences?|(?:one|1)[ -](?:sentence|line) (?:answer|reply|summary|explanation)|(?:only|just) (?:the (?:number|answer|name)|yes or no|a number)|\d+ words or (?:fewer|less)|(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve) words or (?:fewer|less)|tl;dr|a short (?:poem|joke|story|answer|riddle|summary)|one (?:short |brief )?(?:line|fact)|no lectures)\b',re.I)
LONG = re.compile(r'\b(?:in detail|in depth|in-depth|step[ -]by[ -]step|detailed|thorough(?:ly)?|comprehensive|elaborate|expand (?:on|that|your)|tell me more|(?:explain|describe|discuss|analy[sz]e|compare|walk me through|teach me|how does|how do|how can|why (?:does|do|is|are|did))\b|pros and cons|give (?:me )?(?:\d+|several|multiple) examples|(?:long|longer) (?:answer|reply|story|explanation))',re.I)
SIMPLE = re.compile(r'^(?:hi|hello|hey|thanks|thank you|yes|no|ok(?:ay)?|good (?:morning|night)|who am i|how are you)[.!?\s]*$',re.I)


def reply_budget(text):
    t=(text or '').strip()
    if SHORT.search(t) or SIMPLE.fullmatch(t):
        return BRIEF
    if LONG.search(t) or len(t.split()) >= 25 or t.count('?') >= 2:
        return DETAILED
    return NORMAL


def fit_reply(text, limit):
    """Enforce a generous UI safety ceiling without cutting a word in half."""
    if not isinstance(text, str):
        return ''
    text=text.strip().strip('"').strip()
    if len(text)<=limit:
        return text
    clipped=text[:limit-1]
    # Prefer a nearby sentence/paragraph boundary, not an arbitrary early stop.
    ends=list(re.finditer(r'[.!?](?=\s|$)|\n',clipped))
    if ends and ends[-1].end()>=limit*0.82:
        return clipped[:ends[-1].end()].rstrip()
    return clipped.rsplit(' ',1)[0].rstrip()+'…' if ' ' in clipped else clipped+'…'
