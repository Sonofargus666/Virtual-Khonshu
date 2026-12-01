"""Safe Pygame text conversion; never damage saved conversational context."""
from __future__ import annotations
import re

PICTOGRAPHS = re.compile(r"[\U0001F000-\U0010FFFF\u2600-\u27BF\uFE0F\u200D]")

def display_text(message: str) -> str:
    if not isinstance(message, str):
        message = str(message) if message is not None else ''
    # Emoji and isolated UTF-16 surrogate code points may crash old SDL fonts.
    # Preserve newlines and normal typography (including the poem's lines).
    sanitized = ''.join('?' if 0xD800 <= ord(ch) <= 0xDFFF else
                        ' ' if ord(ch) < 32 and ch not in '\n\t' else ch for ch in message)
    return PICTOGRAPHS.sub('', sanitized).replace('\t', ' ').replace('  ', ' ').strip()
