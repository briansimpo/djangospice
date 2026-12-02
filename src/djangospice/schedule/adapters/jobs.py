from __future__ import annotations

from typing import Any

from django.utils.module_loading import import_string

from djangospice.queues.queue import Queue
from djangospice.queues.queueable import Queueable

from ..definition import TaskDefinition
from ..dispatch import DispatchContext, DispatchResult
from .base import BaseScheduledTargetAdapter


class JobsScheduledTargetAdapter(BaseScheduledTargetAdapter):
    """
    Dispatch scheduled jobs through Djangospice Queues.

    The scheduler owns timing and occurrence evaluation.

    The existing Jobs subsystem owns:
        - Job persistence
        - Job idempotency
        - Celery dispatch
        - Queue management
        - Retries
        - Worker lifecycle
    """

    target_kind = "job"

    def resolve_job_class(self, definition: TaskDefinition) -> type[Queueable]:
        """
        Resolve the configured target into a Queueable class.

        Supported targets:
            - Queueable subclass
            - Queueable instance
            - Dotted Python import path
        """

        target: Any = definition.target

        if isinstance(target, Queueable):
            job_class = type(target)

        elif isinstance(target, type):
            job_class = target

        elif isinstance(target, str):
            resolved = import_string(target)

            if isinstance(resolved, Queueable):
                job_class = type(resolved)
            else:
                job_class = resolved

        else:
            raise TypeError(
                f"Scheduled job target {definition.target_ref!r} "
                "must resolve to a Queueable class or instance."
            )

        if (not isinstance(job_class, type) or not issubclass(job_class, Queueable)):
            raise TypeError(
                f"Scheduled job target {definition.target_ref!r} "
                "is not a Queueable subclass."
            )

        return job_class

    def build_job(self, definition: TaskDefinition) -> Queueable:
        """
        Construct a fresh Queueable instance.

        The configured payload is passed to the Queueable constructor.
        """

        job_class = self.resolve_job_class(definition)
        payload = dict(definition.payload)

        try:
            job = job_class(**payload)

        except TypeError as exc:
            raise TypeError(
                f"Could not construct scheduled job "
                f"{definition.target_ref!r} from its configured "
                f"payload: {exc}"
            ) from exc

        if not isinstance(job, Queueable):
            raise TypeError(
                f"Scheduled job constructor "
                f"{definition.target_ref!r} did not return "
                "a Queueable instance."
            )

        return job

    def dispatch(self, definition: TaskDefinition, context: DispatchContext) -> DispatchResult:

        self.validate(definition)

        job = self.build_job(definition)

        # Always dispatch through the existing Djangospice Queue API.
        # Do not call Celery or JobDispatcher directly.
        handle = Queue.push(
            job,
            queue=definition.queue,
            priority=definition.priority,
        )

        return DispatchResult(
            task_key=context.task_key,
            occurrence_key=context.occurrence_key,
            dispatched=True,
            handle=handle,
            reason="queued",
        )


