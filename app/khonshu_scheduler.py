"""Local reminder scheduler for Virtual Khonshu.

Only creates, lists, edits and deletes reminders INSIDE the application.
No arbitrary operating-system commands, file access, or shell execution.
Dates use the PC's local wall clock. The app must be running to deliver.
"""
from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import datetime, timedelta, time
import re
import uuid

MAX_REMINDERS = 128
DATE_FORMAT = "%Y-%m-%dT%H:%M:%S"
WEEKDAYS = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
            "friday": 4, "saturday": 5, "sunday": 6,
            "pazartesi": 0, "salı": 1, "sali": 1, "çarşamba": 2,
            "carsamba": 2, "perşembe": 3, "persembe": 3,
            "cuma": 4, "cumartesi": 5, "pazar": 6}

@dataclass(frozen=True)
class Command:
    intent: str  # none, list, create, clarify
    message: str = ""
    task: dict | None = None


def _valid_due(value: str) -> datetime | None:
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (ValueError, TypeError):
        return None


def clean_reminders(values):
    if not isinstance(values, list):
        return []
    output, used = [], set()
    for value in values[:MAX_REMINDERS * 2]:
        if not isinstance(value, dict):
            continue
        id_ = value.get('id')
        due = _valid_due(value.get('due_at'))
        repeat = value.get('repeat', 'none')
        title = value.get('title')
        until = value.get('until') or None
        if (not isinstance(id_, str) or not re.fullmatch(r'[a-zA-Z0-9_-]{5,48}', id_)
                or id_ in used or not due or repeat not in ('none', 'daily', 'weekly')
                or not isinstance(title, str) or not title.strip()):
            continue
        if until is not None:
            try:
                datetime.strptime(until, '%Y-%m-%d')
            except (TypeError, ValueError):
                until = None
        output.append({'id': id_, 'title': title.strip()[:160],
                       'due_at': due.strftime(DATE_FORMAT), 'repeat': repeat,
                       'until': until, 'enabled': value.get('enabled') is not False})
        used.add(id_)
        if len(output) >= MAX_REMINDERS:
            break
    return output


def new_reminder(title, due_at: datetime, repeat='none', until=None):
    if repeat not in ('none', 'daily', 'weekly'):
        raise ValueError('Unknown recurrence')
    if not isinstance(due_at, datetime):
        raise ValueError('Invalid date')
    title = str(title).strip()[:160]
    if not title:
        raise ValueError('Reminder title must not be empty')
    return {'id': uuid.uuid4().hex, 'title': title,
            'due_at': due_at.replace(microsecond=0).strftime(DATE_FORMAT),
            'repeat': repeat, 'until': until, 'enabled': True}


def due_reminders(values, now=None):
    """Return (updated_reminders, fired). Fire once after sleep; skip stale repeats.

    Pure operation: safe to call under the application's state lock.
    """
    now = now or datetime.now()
    updated = clean_reminders(values)
    fired = []
    for task in updated:
        if not task['enabled']:
            continue
        due = _valid_due(task['due_at'])
        if due is None or due > now:
            continue
        until = task['until']
        if until and (due.date().isoformat() > until or now.date().isoformat() > until):
            task['enabled'] = False
            continue
        fired.append(dict(task))
        if task['repeat'] == 'none':
            task['enabled'] = False
            continue
        delta = timedelta(days=1 if task['repeat'] == 'daily' else 7)
        elapsed = (now - due).total_seconds()
        jumps = max(1, int(elapsed // delta.total_seconds()) + 1)
        next_due = due + jumps * delta
        if until and next_due.date().isoformat() > until:
            task['enabled'] = False
        else:
            task['due_at'] = next_due.strftime(DATE_FORMAT)
    return updated, fired


def _time_of_day(text):
    """Returns (hour, minute, matched span). Accepts 19:30, 7 PM, 7pm, saat 19."""
    m = re.search(r'(?<!\d)([01]?\d|2[0-3]):([0-5]\d)\s*(am|pm)?\b', text, re.I)
    if m:
        h, minute = int(m.group(1)), int(m.group(2))
        if m.group(3):
            if not 1 <= h <= 12: return None
            h = h % 12 + (12 if m.group(3).lower() == 'pm' else 0)
        return h, minute, m.span()
    m = re.search(r'(?<!\w)(?:at|saat)\s*([01]?\d|2[0-3])\s*(am|pm)?\b', text, re.I)
    if m:
        h = int(m.group(1))
        if m.group(2):
            if not 1 <= h <= 12: return None
            h = h % 12 + (12 if m.group(2).lower() == 'pm' else 0)
        return h, 0, m.span()
    return None


def _extract_title(original):
    title = original.strip().strip(' .!?')
    transforms = [
        r'^\s*(?:khonshu[,!]?\s*)?(?:please\s+)?(?:set\s+(?:an?\s+)?alarm|set\s+(?:a\s+)?reminder|remind\s+me|create\s+(?:a\s+)?reminder)\b(?:\s+(?:for|about|to|of))?',
        r'^\s*(?:khonshu[,!]?\s*)?(?:bana\s+)?(?:hatırlat|hatırlatıcı\s+(?:kur|oluştur)|alarm\s+kur)\b',
        r'\b(?:in\s+\d+\s+(?:minutes?|hours?|days?|weeks?)|\d+\s*(?:dakika|saat|gün|gun|hafta)\s+sonra)\b',
        r'\b(?:tomorrow|today|yarın|yarin|bugün|bugun|tonight|every\s+day|daily|her\s+gün|her\s+gun)\b',
        r'\b(?:every\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)|her\s+(?:pazartesi|salı|sali|çarşamba|carsamba|perşembe|persembe|cuma|cumartesi|pazar))\b',
        r'\b(?:until|through|till|kadar)\s+(?:(?:next|bu|gelecek)\s+)?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|pazartesi|salı|sali|çarşamba|carsamba|perşembe|persembe|cuma|cumartesi|pazar)\b',
        r'(?<!\d)(?:[01]?\d|2[0-3]):[0-5]\d\s*(?:am|pm)?\b',
        r'\b(?:at|saat)\s*(?:[01]?\d|2[0-3])\s*(?:am|pm)?\b',
        r'\b(?:on|for|at|saat|every|her|to|about|of|me|bana|için|icin|de|da|ı|i|u|ü)\b',
    ]
    for pattern in transforms:
        title = re.sub(pattern, ' ', title, flags=re.I)
    title = re.sub(r'\b(?:alarm\s+kur|hatırlat(?:ıcı)?|hatirlat(?:ici)?|oluştur|olustur)\b', ' ', title, flags=re.I)
    title = re.sub(r'\s+', ' ', title).strip(' ,;:.-!?')
    return title[:160] or 'Reminder'


def _weekday_until(text, now):
    m = re.search(r'\b(?:until|through|till|kadar)\s+(?:(?:next|bu|gelecek)\s+)?([a-zçğıöşü]+)\b', text, re.I)
    if not m: return None
    name = m.group(1).casefold()
    if name not in WEEKDAYS: return None
    delta = (WEEKDAYS[name] - now.weekday()) % 7
    return (now.date() + timedelta(days=delta)).isoformat()


def parse_reminder_command(text, now=None):
    """Parse explicit user reminders only. Ambiguous commands ask for a clearer time.

    English and Turkish commands work offline. Does not run arbitrary PC commands.
    """
    if not isinstance(text, str): return Command('none')
    original = text.strip()
    t = original.casefold()
    if not original: return Command('none')
    listing = bool(re.fullmatch(r'(?:show|list|view)\s+(?:(?:my|all)\s+)?(?:reminders?|alarms?|tasks?)\??|(?:hatırlatıcılarım|alarmlarım|görevlerim)(?:ı|i)?\??', t))
    if listing: return Command('list', 'Open F4 to view or edit your reminders.')
    # Recall requests are for the conversational AI, not a new timer.
    if re.search(r'^remind\s+me\s+(?:what|who|where|when|why|how|which)\b', t):
        return Command('none')
    if re.match(r'^(?:why|how|what|do)\b', t): return Command('none')
    # Polite requests can schedule, but discussions about capability should not.
    if re.match(r'^(?:can|could|would)\s+you\s+', t):
        if not re.search(r'\b(?:remind me|set (?:an? )?(?:alarm|reminder))\b', t):
            return Command('none')
        if re.search(r'\b(?:how|whether|if)\b', t):
            return Command('none')
    elif re.match(r'^(?:can|could|would)\b', t):
        return Command('none')
    english = re.search(r'\b(?:remind\s+me|set\s+(?:an?\s+)?(?:alarm|reminder)|create\s+(?:a\s+)?reminder)\b', t)
    turkish = re.search(r'\b(?:hatırlat|hatirlat|hatırlatıcı\s+(?:kur|oluştur)|hatirlatici\s+kur|alarm\s+kur)\b', t)
    if not english and not turkish: return Command('none')
    now = (now or datetime.now()).replace(microsecond=0)
    timeinfo = _time_of_day(t)
    repeat = 'daily' if re.search(r'\b(?:every\s+day|daily|her\s+gün|her\s+gun)\b', t) else 'none'
    weekday = re.search(r'\b(?:every|her)\s+([a-zçğıöşü]+)\b', t)
    target_weekday = None
    if weekday and weekday.group(1) in WEEKDAYS:
        target_weekday = WEEKDAYS[weekday.group(1)]
        repeat = 'weekly'
    relative = re.search(r'\b(?:in\s+(\d+)\s*(minutes?|hours?|days?|weeks?)|(\d+)\s*(dakika|saat|gün|gun|hafta)\s+sonra)\b', t)
    if relative:
        n = int(relative.group(1) or relative.group(3))
        unit = relative.group(2) or relative.group(4)
        if not 1 <= n <= 10000:
            return Command('clarify', 'Choose a smaller interval. F4 opens the reminder editor.')
        if unit.startswith('min') or unit == 'dakika': delta = timedelta(minutes=n)
        elif unit.startswith('hour') or unit == 'saat': delta = timedelta(hours=n)
        elif unit.startswith('week') or unit == 'hafta': delta = timedelta(weeks=n)
        else: delta = timedelta(days=n)
        due = now + delta
        if repeat != 'none':
            return Command('clarify', 'For recurring reminders, use: "remind me every day at 19:00 to study".')
    else:
        day_offset = 1 if re.search(r'\b(?:tomorrow|yarın|yarin)\b', t) else 0
        if re.search(r'\b(?:today|bugün|bugun)\b', t): day_offset = 0
        if not timeinfo:
            return Command('clarify', 'Tell me when. For example: "Remind me in 30 minutes to drink water" or "her gün saat 19:00 ödevimi hatırlat".')
        hour, minute, _ = timeinfo
        due = datetime.combine(now.date() + timedelta(days=day_offset), time(hour, minute))
        if target_weekday is not None:
            due += timedelta(days=(target_weekday - due.weekday()) % 7)
            if due <= now: due += timedelta(days=7)
        elif due <= now and day_offset == 0:
            if repeat == 'daily' or not re.search(r'\b(?:today|bugün|bugun)\b', t):
                due += timedelta(days=1)
            else:
                return Command('clarify', 'That time has already passed today. Choose a future time.')
        if day_offset == 1 and due <= now:
            return Command('clarify', 'Please choose a future time.')
    until = _weekday_until(t, now)
    if until is not None and due.date().isoformat() > until:
        return Command('clarify', 'The first reminder is after the end date. Change the schedule in F4.')
    title = _extract_title(original)
    try:
        task = new_reminder(title, due, repeat=repeat, until=until)
    except ValueError as exc:
        return Command('clarify', str(exc))
    return Command('create', f'Reminder set: {title} · {due.strftime("%d %b %Y, %H:%M")}'+
                   (f' · repeats {repeat}' if repeat != 'none' else '')+'.', task)
