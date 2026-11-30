# djangospice/events/jobs.py

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from djangospice.jobs.job import Job
from djangospice.core.resolver import resolve_class

from .event import Event
from .listener import EventListener


@dataclass(kw_only=True)
class ExecuteEventListener(Job):
    """
    Job responsible for executing an event listener.

    Supports both structured Event instances and named events.
    """

    listener_path: str
    event_name: str
    event_path: str | None = None

    # Structured event data or named-event arguments.
    payload: dict[str, Any] = field(default_factory=dict)

    def handle(self) -> Any:
        listener_cls = resolve_class(self.listener_path)

        if not isinstance(listener_cls, type) or not issubclass(listener_cls, EventListener):
            raise TypeError(f"{self.listener_path} is not a valid EventListener.")

        listener = listener_cls()

        # Structured event
        if self.event_path:
            event_cls = resolve_class(self.event_path)

            if not isinstance(event_cls, type) or not issubclass(event_cls, Event):
                raise TypeError(f"{self.event_path} is not a valid Event.")

            event = event_cls.from_dict(self.payload)

            return listener.handle(event)

        # Named event
        args = self.payload.get("args", [])
        kwargs = self.payload.get("kwargs", {})

        if not isinstance(args, list):
            raise TypeError("Named event arguments must be a list.")

        if not isinstance(kwargs, dict):
            raise TypeError("Named event keyword arguments must be a dictionary.")

        return listener.handle(
            self.event_name,
            *args,
            **kwargs,
        )