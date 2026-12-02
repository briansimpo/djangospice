from __future__ import annotations

from django.dispatch import Signal


# Fired before the scheduler evaluates registered tasks.
scheduler_starting = Signal()

# Fired after the scheduler finishes evaluating registered tasks.
scheduler_evaluated = Signal()

# Fired immediately before a scheduled task is dispatched.
scheduled_task_dispatching = Signal()

# Fired after a scheduled task has been successfully dispatched.
scheduled_task_dispatched = Signal()

# Fired when a scheduled task is skipped.
scheduled_task_skipped = Signal()

# Fired when dispatching a scheduled task fails.
scheduled_task_failed = Signal()

# Fired after the scheduler dispatch cycle completes.
scheduler_finished = Signal()
