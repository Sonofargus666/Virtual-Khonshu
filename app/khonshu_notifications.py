"""Single delivery path for Virtual Khonshu notifications.

Worker threads only enqueue. Main UI alone decides: pet bubble OR an in-app notice; never both. The desktop_send parameter
is a legacy name for an injected in-app sink; no operating-system calls occur.
"""
from __future__ import annotations
import queue


def deliver_pending_notifications(inbox, *, pet_mode, pet_available,
                                  pet_commands, desktop_send, limit=50, structured=False, valid_task=None):
    sent = 0
    for _ in range(limit):
        try:
            item = inbox.get_nowait()
            title, message = item[:2]
            task_id = item[2] if len(item) == 3 else None
        except queue.Empty:
            break
        if task_id and valid_task is not None and not valid_task(task_id):
            continue
        if pet_mode and pet_available:
            try:
                pet_commands.put(('bubble', (str(title), str(message), task_id) if structured else str(message)))
            except (OSError, ValueError, EOFError):
                desktop_send(title, message)
        else:
            desktop_send(title, message)
        sent += 1
    return sent
