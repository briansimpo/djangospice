from __future__ import annotations

from typing import Any, Callable

from django.utils.module_loading import import_string

from ..definition import TaskDefinition
from ..dispatch import DispatchContext, DispatchResult
from .base import BaseScheduledTargetAdapter


class CallablesScheduledTargetAdapter(BaseScheduledTargetAdapter):
    """
    Execute scheduled Python callables.

    Supported targets:
        - Python functions
        - Bound methods
        - Callable objects
        - Dotted import paths

    Example:
        Schedule.call("myapp.tasks.generate_report").daily()
    """

    target_kind = "call"

    def resolve_callable(self, definition: TaskDefinition) -> Callable[..., Any]:

        target = definition.target

        if isinstance(target, str):
            target = import_string(target)

        if not callable(target):
            raise TypeError(
                f"Scheduled callable target "
                f"{definition.target_ref!r} is not callable."
            )

        return target

    def build_arguments(self, definition: TaskDefinition) -> dict[str, Any]:

        payload = definition.payload

        if payload is None:
            return {}

        if not isinstance(payload, dict):
            raise TypeError(
                "Scheduled callable payload must be a dictionary "
                "of keyword arguments."
            )

        return dict(payload)

    def dispatch(self, definition: TaskDefinition, context: DispatchContext) -> DispatchResult:

        self.validate(definition)

        callback = self.resolve_callable(definition)
        arguments = self.build_arguments(definition)

        # Phase 2 executes callables synchronously.
        # Queue-backed callable execution can be added separately.
        callback(**arguments)

        return DispatchResult(
            task_key=context.task_key,
            occurrence_key=context.occurrence_key,
            dispatched=True,
            reason="callable_executed",
        )

