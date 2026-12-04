
from .base import BaseGenerator


class GeneratorRegistry:
    """Central registry for Djangospice scaffold generators."""

    def __init__(self):
        self._generators = {}
        self._aliases = {}

    def register(self, name, generator, aliases=None):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Generator name is required.")

        if not isinstance(generator, type) or not issubclass(
            generator, BaseGenerator
        ):
            raise TypeError(
                "A generator must be a class derived from BaseGenerator."
            )

        key = name.strip().lower()

        if key in self._generators or key in self._aliases:
            raise ValueError(f"Generator '{key}' is already registered.")

        self._generators[key] = generator

        for alias in aliases or getattr(generator, "aliases", ()):
            alias = alias.strip().lower()

            if alias in self._generators or alias in self._aliases:
                raise ValueError(f"Generator alias '{alias}' is already registered.")

            self._aliases[alias] = key

        return generator

    def unregister(self, name):
        key = self.resolve_name(name)

        if key is None:
            return False

        self._generators.pop(key, None)

        self._aliases = {
            alias: target
            for alias, target in self._aliases.items()
            if target != key
        }

        return True

    def resolve_name(self, name):
        key = name.strip().lower()

        if key in self._generators:
            return key

        return self._aliases.get(key)

    def get(self, name):
        key = self.resolve_name(name)

        if key is None:
            return None

        return self._generators.get(key)

    def all(self):
        return self._generators.copy()

    def names(self):
        return sorted(self._generators.keys())

    def aliases(self):
        return self._aliases.copy()

    def clear(self):
        self._generators.clear()
        self._aliases.clear()


registry = GeneratorRegistry()

