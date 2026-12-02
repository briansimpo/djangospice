from .base import TargetAdapter


class AdapterRegistry:
    """
    Registry of adapters responsible for dispatching scheduled targets.
    """

    def __init__(self):
        self._adapters: dict[str, TargetAdapter] = {}

    def register(self, adapter: TargetAdapter, *, replace: bool = False) -> None:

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

    def get(self, target_kind: str) -> TargetAdapter:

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