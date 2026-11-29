
import importlib
import inspect
import logging
import sys

from pathlib import Path
from typing import Any, Dict, List, Optional, Type

from djangospice.services.exceptions import ServiceAlreadyRegisteredError
from djangospice.services.registry import ServiceRegistry

from .discoverers import (
    CompositeDiscoverer,
    DefaultDiscoverer,
    EntryPointDiscoverer,
    FileSystemDiscoverer,
    PackageDiscoverer,
)
from .extensions import PinExtension, ValidationExtension
from .exceptions import PluginDependencyError, PluginValidationError
from .metadata import PluginMetadata
from .lockfile import LockFile
from .validators import ChecksumValidator, DependencyValidator


logger = logging.getLogger(__name__)


class PluginLoader:
    """
    Discovers, validates, loads and unloads Djangospice plugins.

    Construction is side-effect free:
    - Does not create .plugins/
    - Does not create plugins.lock
    - Does not install or load plugins

    Environment initialization happens explicitly through initialize().
    """

    def __init__(self, service_registry: ServiceRegistry):
        self.service_registry = service_registry

        self.loaded_plugins: Dict[str, PluginMetadata] = {}

        self.base_dir = Path.cwd()
        self.plugin_dir = self.base_dir / ".plugins"

        self.lock_file = LockFile(self.base_dir / "plugins.lock")

        self.dependency_validator = DependencyValidator()
        self.checksum_validator = ChecksumValidator(self.lock_file)

        self.discoverer = CompositeDiscoverer(
            discoverers=[
                DefaultDiscoverer(),
                FileSystemDiscoverer([self.plugin_dir]),
                PackageDiscoverer(),
                EntryPointDiscoverer(),
            ],
            extensions=[
                PinExtension(),
                ValidationExtension(),
            ],
        )

        self.initialized = False

    # ------------------------------------------------------------------
    # Environment
    # ------------------------------------------------------------------

    def initialize(self):
        """
        Explicitly initialize the local plugin environment.

        Call this only when an operation requires the local plugin directory
        or lock file to exist.
        """
        if self.initialized:
            return self

        self.plugin_dir.mkdir(parents=True, exist_ok=True)
        self.lock_file.initialize()

        self.initialized = True

        return self

    # ------------------------------------------------------------------
    # Discovery
    # ------------------------------------------------------------------

    def discover_plugins(self) -> List[PluginMetadata]:
        """
        Discover plugins from all configured sources.

        Discovery must remain read-only and must not create directories.
        """
        return self.discoverer.discover()

    def discover_plugin(
        self,
        identifier: str,
    ) -> Optional[PluginMetadata]:
        """
        Find a plugin by name, app label, source path or partial identifier.
        """

        identifier_path = Path(identifier)
        resolved_path = (
            identifier_path.resolve()
            if identifier_path.exists()
            else None
        )

        plugin = self.discoverer.find(identifier)

        if plugin:
            return plugin

        discovered = self.discover_plugins()

        # Match source path.
        if resolved_path:
            for plugin in discovered:
                try:
                    plugin_source = Path(plugin.source).resolve()

                    if plugin_source == resolved_path:
                        return plugin

                except (TypeError, OSError):
                    continue

        # Match plugin name, Django app or source.
        identifier_lower = identifier.lower()

        for plugin in discovered:
            candidates = (
                plugin.name,
                plugin.app,
                plugin.source,
            )

            if any(
                identifier_lower in str(candidate).lower()
                for candidate in candidates
                if candidate
            ):
                return plugin

        return None

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate_plugin(self, plugin: PluginMetadata) -> bool:
        try:
            dependency_valid = self.dependency_validator.validate(
                plugin,
                self.loaded_plugins,
            )

            checksum_valid = self.checksum_validator.validate(plugin)

            return dependency_valid and checksum_valid

        except PluginValidationError as exc:
            logger.error(
                "Plugin %s failed validation: %s",
                plugin.name,
                exc,
            )
            return False

    # ------------------------------------------------------------------
    # Dependency resolution
    # ------------------------------------------------------------------

    def topo_sort(
        self,
        plugins: List[PluginMetadata],
    ) -> List[PluginMetadata]:
        """
        Return plugins in dependency order.

        Dependencies are always loaded before the plugins that require them.
        """

        plugin_map = {
            plugin.name: plugin
            for plugin in plugins
        }

        dependencies = {
            plugin.name: set()
            for plugin in plugins
        }

        dependents = {
            plugin.name: set()
            for plugin in plugins
        }

        for plugin in plugins:
            for dependency in plugin.requires:
                dependency_name, _ = (
                    self.dependency_validator.parse_dependency(
                        dependency
                    )
                )

                if dependency_name not in plugin_map:
                    continue

                dependencies[plugin.name].add(dependency_name)
                dependents[dependency_name].add(plugin.name)

        # Start with plugins that have no dependencies.
        queue = [
            name
            for name, required in dependencies.items()
            if not required
        ]

        ordered = []

        while queue:
            name = queue.pop(0)
            ordered.append(plugin_map[name])

            for dependent_name in dependents[name]:
                dependencies[dependent_name].discard(name)

                if not dependencies[dependent_name]:
                    queue.append(dependent_name)

        if len(ordered) != len(plugins):
            remaining = set(plugin_map) - {
                plugin.name for plugin in ordered
            }

            raise PluginDependencyError(
                f"Circular dependency detected among: {remaining}"
            )

        return ordered

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def load_plugins(self) -> None:
        """
        Discover and load plugins in dependency order.

        Does not initialize the local plugin environment.
        """
        discovered = self.discover_plugins()
        ordered = self.topo_sort(discovered)

        for plugin in ordered:
            self.load_plugin(plugin)

        self.start_all_services()

    def load_plugin(self, plugin: PluginMetadata):
        """Load an individual plugin."""

        if plugin.name in self.loaded_plugins:
            return

        try:
            app = importlib.import_module(plugin.app)
            self._register_plugin(plugin, app)

        except ModuleNotFoundError as exc:
            # Only use filesystem fallback when the plugin app itself
            # could not be imported. Do not hide missing dependencies
            # inside an otherwise valid plugin.
            if exc.name != plugin.app:
                logger.exception(
                    "A dependency of plugin %s could not be imported.",
                    plugin.name,
                )
                raise

            self._fallback_load(plugin)

    def _fallback_load(self, plugin: PluginMetadata):
        """
        Attempt to load a plugin directly from the local plugin directory.

        This method does not create the directory.
        """

        if not self.plugin_dir.is_dir():
            logger.warning(
                "Plugin %s could not be imported and the local "
                "plugin directory does not exist.",
                plugin.name,
            )
            return

        try:
            fs_discoverer = FileSystemDiscoverer(
                [self.plugin_dir]
            )

            fs_plugin = fs_discoverer.find(plugin.name)

            if not fs_plugin:
                return

            plugin_path = str(Path(fs_plugin.source).resolve())

            added_to_path = plugin_path not in sys.path

            if added_to_path:
                sys.path.insert(0, plugin_path)

            try:
                app = importlib.import_module(fs_plugin.app)
                self._register_plugin(fs_plugin, app)

            finally:
                if added_to_path and plugin_path in sys.path:
                    sys.path.remove(plugin_path)

        except Exception:
            logger.exception(
                "Failed to load plugin %s from the local plugin directory.",
                plugin.name,
            )

    def _register_plugin(
        self,
        plugin: PluginMetadata,
        app: Any,
    ):
        """Register plugin services and track the loaded plugin."""

        self.register_services(app)

        self.loaded_plugins[plugin.name] = plugin

        logger.info(
            "Plugin %s loaded successfully.",
            plugin.name,
        )

    # ------------------------------------------------------------------
    # Unloading
    # ------------------------------------------------------------------

    def unload_plugin(self, plugin_name: str):
        """Unload a plugin from the loader."""

        plugin = self.loaded_plugins.get(plugin_name)

        if not plugin:
            return

        self.unregister_services(plugin)

        self.loaded_plugins.pop(plugin_name, None)

        if plugin.app in sys.modules:
            del sys.modules[plugin.app]

        logger.info(
            "Plugin %s unloaded.",
            plugin_name,
        )

    # ------------------------------------------------------------------
    # Service lifecycle
    # ------------------------------------------------------------------

    def start_all_services(self):
        """Start registered singleton services."""
        self.service_registry.start_singletons()

    def stop_all_services(self):
        """Stop registered singleton services."""

        # This assumes ServiceRegistry exposes stop_singletons().
        self.service_registry.stop_singletons()

    # ------------------------------------------------------------------
    # Service registration
    # ------------------------------------------------------------------

    def register_services(self, plugin_module: Any):
        """
        Discover service contracts and implementations in a plugin module.

        Convention:
            IUserService -> UserService

        Implementations can define:
            __lifetime__ = "singleton"
        """

        for name, obj in inspect.getmembers(
            plugin_module,
            inspect.isclass,
        ):
            if not inspect.isabstract(obj):
                continue

            contract = obj

            implementation_name = (
                name[1:]
                if name.startswith("I")
                else name
            )

            implementation = getattr(
                plugin_module,
                implementation_name,
                None,
            )

            if (
                implementation is None
                or not inspect.isclass(implementation)
                or inspect.isabstract(implementation)
            ):
                continue

            lifetime = getattr(
                implementation,
                "__lifetime__",
                "singleton",
            )

            try:
                self.service_registry.register(
                    contract,
                    implementation,
                    lifetime,
                )

                logger.info(
                    "Registered service %s for contract %s.",
                    implementation.__name__,
                    contract.__name__,
                )

            except (
                TypeError,
                ServiceAlreadyRegisteredError,
            ) as exc:
                logger.warning(
                    "Failed to register service for contract %s: %s",
                    contract.__name__,
                    exc,
                )

    def unregister_services(self, plugin: PluginMetadata):
        """
        Unregister services provided by a plugin.

        Full unregistration requires ServiceRegistry to track registrations
        by their owning plugin.
        """

        logger.warning(
            "Service unregistration for plugin %s is not implemented.",
            plugin.name,
        )
