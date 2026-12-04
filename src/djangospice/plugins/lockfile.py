
import json
from pathlib import Path

from .utils import compare_version, match_version
from .metadata import PluginMetadata


class LockFile:
    """
    Manages the creation, loading, and saving of plugins.lock.

    Construction is side-effect free. The lock file is created
    only when data is explicitly written.
    """

    def __init__(self, lock_file_path: Path):
        self.lock_file = Path(lock_file_path)
        self.lock_dir = self.lock_file.parent

    def initialize(self):
        """Create the lock directory and lock file if necessary."""
        self.lock_dir.mkdir(parents=True, exist_ok=True)

        if not self.lock_file.exists():
            self.write({"plugins": {}})

    def read(self) -> dict:
        """Load lock file data without creating filesystem artifacts."""
        if not self.lock_file.exists():
            return {"plugins": {}}

        try:
            data = json.loads(
                self.lock_file.read_text(encoding="utf-8")
            )

            if not isinstance(data, dict):
                return {"plugins": {}}

            data.setdefault("plugins", {})
            return data

        except (json.JSONDecodeError, OSError):
            return {"plugins": {}}

    def write(self, data: dict):
        """Save lock file data."""
        self.lock_dir.mkdir(parents=True, exist_ok=True)

        self.lock_file.write_text(
            json.dumps(data, indent=2),
            encoding="utf-8"
        )

    def add_plugin(
        self,
        name: str,
        version: str,
        source,
        pin: str = None,
        force: bool = False,
    ):
        data = self.read()
        plugins = data.setdefault("plugins", {})

        existing = plugins.get(name)

        if existing and not force:
            existing_version = existing.get("version")

            if (
                existing_version
                and compare_version(version, existing_version) < 0
            ):
                raise ValueError(
                    f"Downgrade detected for {name}:{version} "
                    f"< {existing_version}. Use --force to override."
                )

            existing_pin = existing.get("pin")

            if existing_pin and not match_version(version, existing_pin):
                raise ValueError(
                    f"Version {version} of {name} "
                    f"does not satisfy constraint {existing_pin}"
                )

        plugins[name] = {
            "version": version,
            "source": source,
            "pin": pin if pin is not None else (
                existing.get("pin") if existing else None
            ),
        }

        self.write(data)

    def get_plugins(self) -> dict:
        """Return all locked plugins."""
        return self.read().get("plugins", {})

    def get_plugin(self, name: str) -> dict | None:
        """Return a locked plugin by name."""
        return self.get_plugins().get(name)

    def delete_plugin(self, name: str) -> bool:
        """Remove a plugin from the lock file."""
        data = self.read()
        plugins = data.get("plugins", {})

        if name not in plugins:
            return False

        del plugins[name]
        self.write(data)

        return True

    def get_locked(self) -> list[PluginMetadata]:
        """Return metadata objects for all locked plugins."""
        plugins = self.get_plugins()

        return [
            PluginMetadata.from_dict(meta)
            for meta in plugins.values()
        ]
