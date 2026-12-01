"""Local checklist with optional independent recurring reminders."""
from __future__ import annotations
from uuid import uuid4
from datetime import datetime, timedelta

MAX_TASKS = 200
DEFAULT_TASK_REMINDER_MINUTES = 15
MAX_INTERVAL_MINUTES = 43200  # 30 days


def interval_minutes(value):
    if isinstance(value, bool):
        return 0
    try:
        return max(0, min(MAX_INTERVAL_MINUTES, int(value)))
    except (ValueError, TypeError, OverflowError):
        return 0


def _parse_due(value):
    try:
        due = datetime.fromisoformat(value)
        return due if due.tzinfo is None else None
    except (ValueError, TypeError):
        return None


def _next_due(now, minutes):
    return (now + timedelta(minutes=minutes)).isoformat(timespec='seconds')


def clean_tasks(items, now=None):
    result, seen = [], set()
    if not isinstance(items, list):
        return result
    now = now or datetime.now()
    for item in items:
        if not isinstance(item, dict):
            continue
        ident = item.get('id')
        text = item.get('title')
        if not isinstance(ident, str) or not ident or len(ident) > 64 or ident in seen or not isinstance(text, str):
            continue
        title = ' '.join(text.split())[:160]
        if not title:
            continue
        seen.add(ident)
        done = item.get('done') is True
        minutes = interval_minutes(item.get('reminder_minutes', 0))
        due = _parse_due(item.get('next_reminder_at'))
        scheduled = _parse_due(item.get('scheduled_at'))
        fired = item.get('scheduled_fired') is True
        row = {'id': ident, 'title': title, 'done': done, 'reminder_minutes': minutes,
               'next_reminder_at': None}
        if scheduled:
            row.update(scheduled_at=scheduled.isoformat(timespec='seconds'), scheduled_fired=fired)
        if not done:
            if scheduled and not fired:
                row['next_reminder_at'] = row['scheduled_at']
            elif minutes:
                row['next_reminder_at'] = due.isoformat(timespec='seconds') if due else _next_due(now, minutes)
        result.append(row)
        if len(result) >= MAX_TASKS:
            break
    return result


def add_task(items, title, reminder_minutes=DEFAULT_TASK_REMINDER_MINUTES, now=None, scheduled_at=None):
    now = now or datetime.now()
    tasks = clean_tasks(items, now)
    title = ' '.join(str(title or '').split())[:160]
    if not title or len(tasks) >= MAX_TASKS:
        return tasks, None
    task = {'id': uuid4().hex, 'title': title, 'done': False,
            'reminder_minutes': interval_minutes(reminder_minutes)}
    if scheduled_at is not None:
        due = _parse_due(scheduled_at)
        if not due or due <= now: return tasks, None
        task['scheduled_at'] = due.isoformat(timespec='seconds')
        task['scheduled_fired'] = False
    return clean_tasks([task] + tasks, now), task['id']


def set_task_interval(items, ident, minutes, now=None):
    now = now or datetime.now()
    tasks = clean_tasks(items, now)
    task = next((t for t in tasks if t['id'] == ident), None)
    if task is None:
        return tasks, False
    task['reminder_minutes'] = interval_minutes(minutes)
    task['next_reminder_at'] = None  # restart from the user's edit
    return clean_tasks(tasks, now), True


def due_task_reminders(items, now=None):
    """At most one notification per overdue open task, no catch-up bursts."""
    now = now or datetime.now()
    tasks = clean_tasks(items, now)
    fired = []
    for task in tasks:
        due = _parse_due(task['next_reminder_at'])
        if not due or due > now:
            continue
        fired.append(dict(task))
        if task.get('scheduled_at'): task['scheduled_fired'] = True
        task['next_reminder_at'] = _next_due(now, task['reminder_minutes']) if task['reminder_minutes'] else None
    return tasks, fired


def next_task_message(title):
    return 'Well done. Next: ' + title


def set_task_done(items, ident, done, now=None):
    now = now or datetime.now()
    tasks = clean_tasks(items, now)
    task = next((t for t in tasks if t['id'] == ident), None)
    if task is None or task['done'] == bool(done):
        return tasks, None
    task['done'] = bool(done)
    task['next_reminder_at'] = None
    tasks = clean_tasks(tasks, now)
    if not done:
        return tasks, None
    following = next((t for t in tasks if not t['done'] and (not t.get('scheduled_at') or _parse_due(t['scheduled_at']) <= now)), None)
    if following: return tasks, next_task_message(following['title'])
    if any(not t['done'] for t in tasks): return tasks, 'No duties due now. Well done, mortal.'
    return tasks, 'All tasks complete. Well done, mortal.'


def set_task_schedule(items, ident, scheduled_at, now=None):
    """Set a first reminder in local wall-clock time; None clears the schedule."""
    now = now or datetime.now()
    tasks = clean_tasks(items, now)
    task = next((t for t in tasks if t['id'] == ident), None)
    if task is None: return tasks, False
    due = _parse_due(scheduled_at) if scheduled_at is not None else None
    if scheduled_at is not None and (due is None or due <= now): return tasks, False
    task.pop('scheduled_at', None); task.pop('scheduled_fired', None)
    if due:
        task['scheduled_at'] = due.isoformat(timespec='seconds')
        task['scheduled_fired'] = False
    task['next_reminder_at'] = None
    return clean_tasks(tasks, now), True


def task_reminder_valid(task, now=None):
    if task.get('done'): return False
    scheduled = _parse_due(task.get('scheduled_at'))
    if scheduled and (scheduled > (now or datetime.now()) or not task.get('scheduled_fired')): return False
    return bool(task.get('reminder_minutes', 0) or scheduled)
