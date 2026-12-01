"""Lossless page/queue model shared by the desktop pet and regression tests."""
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Notice:
    title: str
    text: str
    task_id: str | None = None

    @classmethod
    def parse(cls, payload):
        if isinstance(payload, (tuple, list)) and len(payload) == 3:
            return cls(str(payload[0]), str(payload[1]), payload[2])
        return cls('KHONSHU', str(payload))

    def payload(self):
        return (self.title, self.text, self.task_id)


def wrap_pixels(text, measure, width):
    """Wrap even long unbroken task titles, without dropping any characters."""
    lines = []
    line = ''
    for word in (' '.join(str(text).split()) or '…').split(' '):
        candidate = (line + ' ' + word).strip()
        if measure(candidate) <= width:
            line = candidate
            continue
        if line:
            lines.append(line)
            line = ''
        for ch in word:
            if line and measure(line + ch) > width:
                lines.append(line)
                line = ''
            line += ch
    if line:
        lines.append(line)
    return lines


class BubbleQueue:
    def __init__(self):
        self.pending = deque()
        self.current = None
        self.pages = []
        self.page = 0
        self.until = 0

    def add(self, notice):
        # Coalesce repeat reminders for the same task rather than losing tasks
        # or showing stale repetitions after a large burst.
        if notice.task_id and (self.current and self.current.task_id == notice.task_id or any(n.task_id == notice.task_id for n in self.pending)):
            return
        self.pending.append(notice)

    def _layout(self, measure, width):
        lines = wrap_pixels(self.current.text, measure, width)
        self.pages = [lines[i:i+3] for i in range(0, len(lines), 3)]

    def reflow(self, measure, width, now):
        if self.current:
            # Preserve the entire message when settings or width change.
            self._layout(measure, width)
            self.page = 0
            self.until = now + 7

    def advance(self, now, measure, width):
        changed = False
        if self.current and now >= self.until:
            if self.page + 1 < len(self.pages):
                self.page += 1
                self.until = now + 7
                return True
            self.current = None
            changed = True
        if self.current is None and self.pending:
            self.current = self.pending.popleft()
            self._layout(measure, width)
            self.page = 0
            self.until = now + 7
            changed = True
        return changed

    def dismiss(self):
        self.current = None
        self.until = 0

    def cancel_task(self, task_id):
        self.pending = deque(n for n in self.pending if n.task_id != task_id)
        if self.current and self.current.task_id == task_id:
            self.dismiss()
            return True
        return False

    def drain(self):
        # A displayed, complete one-page message has already been delivered.
        # Return pending and partially shown messages to the main window.
        result = []
        if self.current and self.page + 1 < len(self.pages):
            result.append(self.current)
        result.extend(self.pending)
        self.pending.clear()
        self.dismiss()
        return result
