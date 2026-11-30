# djangospice/events/jobs.py

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from djangospice.core.resolvers import resolve_class
from djangospice.queues import Queueable

from .event import Event
from .listener import EventListener


@dataclass(kw_only=True)
class ExecuteEventListener(Queueable):
    """Executes an event listener through the Jobs subsystem."""

    listener_path: str
    event_name: str

    # Set for structured Event instances.
    event_path: str | None = None
    event_data: dict[str, Any] = field(default_factory=dict)

    # Used for named events.
    args: list[Any] = field(default_factory=list)
    kwargs: dict[str, Any] = field(default_factory=dict)

    def handle(self) -> Any:
        listener_cls = resolve_class(self.listener_path)

        if not isinstance(listener_cls, type) or not issubclass(listener_cls, EventListener):
            raise TypeError(
                f"{self.listener_path} is not a valid EventListener."
            )

        listener = listener_cls()

        if self.event_path:
            event_cls = resolve_class(self.event_path)

            if not isinstance(event_cls, type) or not issubclass(event_cls, Event):
                raise TypeError(
                    f"{self.event_path} is not a valid Event."
                )

            event = event_cls.from_dict(self.event_data)

            return listener.handle(event)

        return listener.handle(
            self.event_name,
            *self.args,
            **self.kwargs,
        )