from __future__ import annotations

import logging

from typing import Any

from djangospice.core.resolver import (
    get_instance_path, 
    get_class_path
)

from .event import Event
from .registry import EventRegistry
from .listener import EventListener
from .jobs import ExecuteEventListener


logger = logging.getLogger(__name__)


class EventBus:
    """
    EventBus provides event publishing and listener notification.

    It supports:
        - Structured Event instances.
        - Named events with positional and keyword arguments.
        - Synchronous listeners.
        - Queued listeners executed through Djangospice Jobs.
    """

    @classmethod
    def listen(cls, event: str | type[Event], listener_cls: type[EventListener]) -> None:
        EventRegistry.register(event, listener_cls)

    @classmethod
    def unlisten(cls, event: str | type[Event], listener_cls: type[EventListener]) -> None:
        EventRegistry.unregister(event, listener_cls)

    @classmethod
    def listeners(cls, event: str | Event) -> list[type[EventListener]]:
        return EventRegistry.get_listeners(event)

    @classmethod
    def dispatch(cls, event: Event | str, *args: Any, **kwargs: Any) -> list[Any]:
        """
        Publish an event and notify its registered listeners.

        Queued listeners are submitted as Jobs.
        Synchronous listeners execute immediately.

        Returns handles for queued jobs.
        """

        if isinstance(event, Event):
            if args or kwargs:
                raise TypeError(
                    "Structured events contain their own payload. "
                    "Additional arguments are only supported for named events."
                )

            event_name = EventRegistry.normalize(event)

            event_path = get_instance_path(event)
            payload = event.to_dict()

        elif isinstance(event, str):
            event_name = EventRegistry.normalize(event)
            event_path = None

            payload = {
                "args": list(args),
                "kwargs": kwargs,
            }

        else:
            raise TypeError(
                "Event must be an Event instance or a string."
            )

        listeners = cls.listeners(event_name)

        if not listeners:
            logger.debug(
                "Event '%s' dispatched without listeners.",
                event_name,
            )
            return []

        job_handles = []

        for listener_cls in listeners:

            if getattr(listener_cls, "should_queue", False):

                job = ExecuteEventListener(
                    listener_path=get_class_path(listener_cls),
                    event_name=event_name,
                    event_path=event_path,
                    payload=payload,
                )

                # Delegate queueing and execution to Jobs.
                job_handles.append(job.dispatch())

            else:
                listener = listener_cls()

                if isinstance(event, Event):
                    listener.handle(event)
                else:
                    listener.handle(
                        event_name,
                        *args,
                        **kwargs,
                    )

        return job_handles