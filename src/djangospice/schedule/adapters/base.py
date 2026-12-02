from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

from ..definition import TaskDefinition
from ..dispatch import DispatchContext, DispatchResult


class BaseScheduledTargetAdapter(ABC):
    """
    Base class for scheduled target adapters.

    Each adapter handles one target type and translates a scheduled
    definition into an executable dispatch operation.
    """

    target_kind: ClassVar[str]

    @abstractmethod
    def dispatch(self, definition: TaskDefinition, context: DispatchContext) -> DispatchResult:
        """
        Dispatch a scheduled task.

        Args:
            definition: Scheduled task definition.
            context: Context for the current occurrence.

        Returns:
            DispatchResult describing the dispatch operation.
        """
        raise NotImplementedError

    def supports(self, definition: TaskDefinition) -> bool:
        return definition.target_kind == self.target_kind

    def validate(self, definition: TaskDefinition) -> None:

        if not self.supports(definition):
            raise TypeError(
                f"{self.__class__.__name__} cannot handle "
                f"target kind '{definition.target_kind}'. "
                f"Expected '{self.target_kind}'."
            )