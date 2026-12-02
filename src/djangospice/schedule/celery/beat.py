from __future__ import annotations

from celery import current_app


DEFAULT_SCHEDULER_INTERVAL = 60

SCHEDULER_TASK_NAME = "djangospice.schedule.dispatch"
SCHEDULER_BEAT_ENTRY = "djangospice-scheduler"


def register_scheduler_beat(app=None, *, interval: int = DEFAULT_SCHEDULER_INTERVAL, entry_name: str = SCHEDULER_BEAT_ENTRY, task_name: str = SCHEDULER_TASK_NAME) -> None:
    """
    Register the Djangospice scheduler heartbeat with Celery Beat.

    Args:
        app: Optional Celery application instance.
        interval: Heartbeat interval in seconds.
        entry_name: Celery Beat schedule entry name.
        task_name: Registered Celery scheduler task name.
    """

    if interval <= 0:
        raise ValueError(
            "Scheduler heartbeat interval must be greater than zero."
        )

    celery_app = app or current_app

    celery_app.conf.beat_schedule = {
        **(celery_app.conf.beat_schedule or {}),
        entry_name: {
            "task": task_name,
            "schedule": interval,
            "options": {
                "queue": "default",
            },
        },
    }


def unregister_scheduler_beat(app=None, *, entry_name: str = SCHEDULER_BEAT_ENTRY) -> None:
    """
    Remove the Djangospice scheduler heartbeat from Celery Beat.
    """

    celery_app = app or current_app

    schedule = dict(celery_app.conf.beat_schedule or {})
    schedule.pop(entry_name, None)

    celery_app.conf.beat_schedule = schedule


def get_scheduler_beat_schedule(*, interval: int = DEFAULT_SCHEDULER_INTERVAL) -> dict:
    """
    Return the scheduler heartbeat as a Celery Beat schedule entry.
    """

    if interval <= 0:
        raise ValueError(
            "Scheduler heartbeat interval must be greater than zero."
        )

    return {
        SCHEDULER_BEAT_ENTRY: {
            "task": SCHEDULER_TASK_NAME,
            "schedule": interval,
            "options": {
                "queue": "default",
            },
        }
    }

