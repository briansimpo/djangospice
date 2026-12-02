from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

from django.utils import timezone as django_timezone

from .definition import TaskDefinition
from .exceptions import ScheduleConditionError
from .expressions import is_due
from .registry import ScheduleRegistry, registry as default_registry
from .timezone import get_timezone


@dataclass(frozen=True, slots=True)
class ScheduleEvaluation:
    definition: TaskDefinition
    due: bool
    eligible: bool
    reason: str


class ScheduleRunner:
    """Evaluates schedule definitions only; it deliberately does not dispatch work."""

    def __init__(self, schedule_registry: ScheduleRegistry | None = None):
        self.registry = schedule_registry or default_registry

    def evaluate(self, now: datetime | None = None, definitions: Iterable[TaskDefinition] | None = None) -> tuple[ScheduleEvaluation, ...]:
        moment = now or django_timezone.now()
        if moment.tzinfo is None:
            raise ValueError("ScheduleRunner requires an aware datetime.")
        results = []
        for definition in definitions if definitions is not None else self.registry.all():
            local_moment = moment.astimezone(get_timezone(definition.timezone))
            due = definition.enabled and is_due(definition.expression, local_moment)
            if not due:
                results.append(ScheduleEvaluation(definition, False, False, "not_due" if definition.enabled else "disabled"))
                continue
            try:
                eligible = definition.should_run()
            except Exception as exc:
                raise ScheduleConditionError(
                    f"Condition evaluation failed for schedule {definition.key!r}."
                ) from exc
            results.append(ScheduleEvaluation(
                definition, True, eligible, "eligible" if eligible else "condition_not_met"
            ))
        return tuple(results)

    def due(self, now: datetime | None = None) -> tuple[TaskDefinition, ...]:
        return tuple(item.definition for item in self.evaluate(now) if item.due and item.eligible)

    def is_due(self, definition: TaskDefinition, now: datetime | None = None) -> bool:
        return any(item.due and item.eligible for item in self.evaluate(now, (definition,)))
