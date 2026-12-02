from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from .definition import TaskDefinition
from .dispatch import (
    AdapterRegistry,
    DispatchContext,
    DispatchResult,
)
from .registry import ScheduleRegistry
from .runner import ScheduleRunner


logger = logging.getLogger(__name__)


@dataclass
class DispatchFailure:
    """Represents a scheduled task dispatch failure."""

    task_key: str
    occurrence_key: str | None
    exception: Exception


@dataclass
class SchedulerDispatchReport:
    """Summary of one scheduler dispatch cycle."""

    evaluated_at: datetime
    evaluated: int = 0
    due: int = 0
    dispatched: int = 0
    skipped: int = 0
    failures: list[DispatchFailure] = field(default_factory=list)
    results: list[DispatchResult] = field(default_factory=list)

    @property
    def failed(self) -> int:
        return len(self.failures)

    @property
    def successful(self) -> int:
        return self.dispatched


class SchedulerDispatcher:
    """
    Evaluates scheduled task definitions and dispatches due tasks.

    The dispatcher is deliberately independent of Celery. Celery Beat
    will invoke the scheduler through the integration layer.
    """

    def __init__(
        self,
        *,
        registry: ScheduleRegistry | None = None,
        adapters: AdapterRegistry | None = None,
        continue_on_error: bool = True,
    ):
        self.registry = registry or ScheduleRegistry()
        self.adapters = adapters or AdapterRegistry()
        self.continue_on_error = continue_on_error

        self.runner = ScheduleRunner(self.registry)

    def register_adapter(self, adapter: Any, *, replace: bool = False):
        self.adapters.register(adapter, replace=replace)

    def unregister_adapter(self, target_kind: str) -> None:
        self.adapters.unregister(target_kind)

    def dispatch(self, now: datetime | None = None) -> SchedulerDispatchReport:
        """
        Evaluate and dispatch all due scheduled tasks.

        Args:
            now: Optional timezone-aware evaluation datetime.

        Returns:
            SchedulerDispatchReport containing dispatch results.
        """

        evaluation = self.runner.evaluate(now)

        report = SchedulerDispatchReport(
            evaluated_at=evaluation.evaluated_at,
            evaluated=len(evaluation.tasks),
            due=len(evaluation.due),
        )

        for definition in evaluation.due:
            try:
                result = self._dispatch_definition(
                    definition,
                    evaluation.evaluated_at,
                )

                if result is None:
                    report.skipped += 1
                    continue

                report.results.append(result)

                if result.dispatched:
                    report.dispatched += 1
                else:
                    report.skipped += 1

            except Exception as exc:
                context = None

                try:
                    context = DispatchContext.for_occurrence(
                        definition,
                        evaluation.evaluated_at,
                    )
                except Exception:
                    logger.exception(
                        "Could not create dispatch context for %s",
                        definition.key,
                    )

                report.failures.append(
                    DispatchFailure(
                        task_key=definition.key,
                        occurrence_key=(
                            context.occurrence_key if context else None
                        ),
                        exception=exc,
                    )
                )

                logger.exception(
                    "Failed to dispatch scheduled task '%s'",
                    definition.key,
                )

                if not self.continue_on_error:
                    raise

        return report

    def _dispatch_definition(self, definition: TaskDefinition, scheduled_at: datetime) -> DispatchResult | None:

        if not definition.enabled:
            return None

        context = DispatchContext.for_occurrence(
            definition,
            scheduled_at,
        )

        adapter = self.adapters.get(definition.target_kind)

        adapter.validate(definition)

        return adapter.dispatch(
            definition,
            context,
        )


