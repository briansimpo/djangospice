from __future__ import annotations

from typing import Any

from django.core.management import call_command

from ..definition import TaskDefinition
from ..dispatch import DispatchContext, DispatchResult
from .base import BaseScheduledTargetAdapter


class CommandsScheduledTargetAdapter(BaseScheduledTargetAdapter):
    """
    Execute scheduled Django management commands.

    The target is the Django management command name.

    Example:
        target = "clearsessions"

    Payload:
        {
            "args": [],
            "options": {
                "verbosity": 0,
            },
        }
    """

    target_kind = "command"

    def resolve_command(self, definition: TaskDefinition) -> str:

        command = definition.target

        if not isinstance(command, str) or not command.strip():
            raise ValueError(
                "A scheduled management command must have "
                "a non-empty string target."
            )

        return command.strip()

    def build_arguments(self, definition: TaskDefinition) -> tuple[list[Any], dict[str, Any]]:

        payload = dict(definition.payload)

        args = payload.pop("args", [])
        options = payload.pop("options", {})

        if not isinstance(args, (list, tuple)):
            raise TypeError(
                "Scheduled command payload 'args' must be "
                "a list or tuple."
            )

        if not isinstance(options, dict):
            raise TypeError(
                "Scheduled command payload 'options' must "
                "be a dictionary."
            )

        # Allow simple command options directly in the payload
        # as well as under the explicit "options" key.
        options = {
            **payload,
            **options,
        }

        return list(args), options

    def dispatch(self, definition: TaskDefinition, context: DispatchContext) -> DispatchResult:

        self.validate(definition)

        command = self.resolve_command(definition)
        args, options = self.build_arguments(definition)

        # Phase 2 executes commands synchronously.
        # A later adapter can support queue-backed command execution.
        call_command(command, *args, **options)

        return DispatchResult(
            task_key=context.task_key,
            occurrence_key=context.occurrence_key,
            dispatched=True,
            reason=f"command_executed:{command}",
        )

