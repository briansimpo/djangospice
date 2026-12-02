from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Protocol

from .definition import TaskDefinition


@dataclass(frozen=True)
class DispatchContext:
    """
    Context describing one scheduled task occurrence.

    The occurrence key identifies the scheduled occurrence. It is
    metadata for scheduler-level tracking and is not a Jobs idempotency key.
    """

    occurrence_key: str
    scheduled_at: datetime
    task_key: str
    task_id: str
    namespace: str
    target_kind: str

    @classmethod
    def for_occurrence(cls, definition: TaskDefinition, scheduled_at: datetime) -> "DispatchContext":

        if scheduled_at.tzinfo is None:
            raise ValueError(
                "scheduled_at must be timezone-aware."
            )

        utc_time = scheduled_at.astimezone(timezone.utc)

        # Phase 1 uses five-field cron expressions with minute precision.
        occurrence_time = utc_time.replace(
            second=0,
            microsecond=0,
        )

        identity = (
            f"{definition.key}:"
            f"{occurrence_time.isoformat()}"
        )

        occurrence_key = hashlib.sha256(
            identity.encode("utf-8")
        ).hexdigest()

        return cls(
            occurrence_key=occurrence_key,
            scheduled_at=occurrence_time,
            task_key=definition.key,
            task_id=definition.task_id,
            namespace=definition.namespace,
            target_kind=definition.target_kind,
        )


@dataclass
class DispatchResult:
    """Result of dispatching a scheduled task."""

    task_key: str
    occurrence_key: str
    dispatched: bool
    handle: Any = None
    reason: str = "dispatched"


class ScheduledTargetAdapter(Protocol):
    """
    Contract implemented by scheduled task target adapters.
    """

    target_kind: str

    def dispatch(self, definition: TaskDefinition, context: DispatchContext) -> DispatchResult:
        pass


class AdapterRegistry:
    """
    Registry of adapters responsible for dispatching scheduled targets.
    """

    def __init__(self):
        self._adapters: dict[str, ScheduledTargetAdapter] = {}

    def register(self, adapter: ScheduledTargetAdapter, *, replace: bool = False) -> None:

        target_kind = adapter.target_kind

        if not target_kind:
            raise ValueError(
                "Adapter target_kind cannot be empty."
            )

        if target_kind in self._adapters and not replace:
            raise ValueError(
                f"An adapter for '{target_kind}' is already registered."
            )

        self._adapters[target_kind] = adapter

    def unregister(self, target_kind: str) -> None:
        self._adapters.pop(target_kind, None)

    def get(self, target_kind: str) -> ScheduledTargetAdapter:

        try:
            return self._adapters[target_kind]
        except KeyError:
            raise LookupError(
                f"No scheduled target adapter registered "
                f"for '{target_kind}'."
            ) from None

    def has(self, target_kind: str) -> bool:
        return target_kind in self._adapters

    def kinds(self) -> tuple[str, ...]:
        return tuple(self._adapters.keys())

    def clear(self) -> None:
        self._adapters.clear()