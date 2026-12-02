import importlib
from collections.abc import Iterable
from types import ModuleType
from typing import Any

from django.apps import apps
from django.conf import settings

from .exceptions import ScheduleDiscoveryError
from .registry import ScheduleRegistry, registry as default_registry
from .schedule import Schedule


class ScheduleDiscovery:
    """Discovers `<installed_app>.schedule` modules and registers their definitions."""

    def __init__(self, schedule_registry: ScheduleRegistry | None = None):
        self.registry = schedule_registry or default_registry
        self._discovered: set[str] = set()

    @staticmethod
    def _configured_modules() -> tuple[str, ...]:
        configured = getattr(settings, "DJANGOSPICE_SCHEDULE_MODULE", ())
        if isinstance(configured, str):
            configured = (configured,)
        return tuple(configured or ())

    @staticmethod
    def _import_optional(module_path: str) -> ModuleType | None:
        try:
            return importlib.import_module(module_path)
        except ModuleNotFoundError as exc:
            # Ignore only absence of the requested module (or its parent package).
            if exc.name and (module_path == exc.name or module_path.startswith(exc.name + ".")):
                return None
            raise

    def discover(self) -> tuple:
        modules: list[tuple[str, str]] = []
        for app_config in apps.get_app_configs():
            modules.append((f"{app_config.name}.scheduling", app_config.label))
        for module_path in self._configured_modules():
            namespace = module_path.rsplit(".", 1)[0].replace(".", "_") or "project"
            modules.append((module_path, namespace))

        registered = []
        for module_path, namespace in modules:
            if module_path in self._discovered:
                continue
            module = self._import_optional(module_path)
            if module is None:
                self._discovered.add(module_path)
                continue
            register = getattr(module, "register", None)
            if not callable(register):
                raise ScheduleDiscoveryError(
                    f"{module_path!r} exists but does not expose register(schedule)."
                )
            schedule = Schedule(namespace=namespace)
            try:
                register(schedule)
                definitions = schedule.definitions()
                self.registry.register_many(definitions)
            except Exception as exc:
                raise ScheduleDiscoveryError(
                    f"Failed to discover schedules from {module_path!r}."
                ) from exc
            self._discovered.add(module_path)
            registered.extend(definitions)
        return tuple(registered)
