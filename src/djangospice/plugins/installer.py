
import json
import logging
import shutil
import subprocess
import sys
import tempfile
import zipfile

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Optional
from urllib.parse import urlparse

import requests

from .metadata import PluginMetadata
from .loader import PluginLoader
from .utils import compute_file_checksum, match_version
from .pip import (
    pip_upgrade,
    pip_uninstall,
    pip_show_version,
    pip_list_outdated_json,
)


logger = logging.getLogger(__name__)


# ======================================================================
# Base Installer
# ======================================================================

class BaseInstaller(ABC):
    """
    Base class for plugin installation strategies.

    Construction is side-effect free. Each strategy initializes only
    the resources it actually needs.
    """

    def __init__(self, loader: PluginLoader):
        self.loader = loader
        self.lock_file = loader.lock_file
        self.base_dir = loader.base_dir
        self.plugin_dir = loader.plugin_dir

    @abstractmethod
    def install(
        self,
        source: str,
        name: Optional[str] = None,
    ) -> Optional[PluginMetadata]:
        """Install a plugin and return its metadata."""
        raise NotImplementedError

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def load(self, plugin: PluginMetadata):
        """Load an installed plugin."""
        self.loader.load_plugin(plugin)

    # ------------------------------------------------------------------
    # Locking
    # ------------------------------------------------------------------

    def lock(self, plugin: PluginMetadata):
        """Write plugin metadata to the lock file."""

        if not plugin.checksum:
            path = Path(plugin.source)

            if path.is_file():
                plugin.checksum = compute_file_checksum(path)

        if not plugin.pin and plugin.version:
            plugin.pin = f"=={plugin.version}"

        data = self.lock_file.read()
        plugins = data.setdefault("plugins", {})

        plugins[plugin.name] = plugin.to_dict()

        self.lock_file.write(data)

        logger.info(
            "Plugin '%s' written to lock file successfully.",
            plugin.name,
        )

    def finalize(
        self,
        plugin: PluginMetadata,
    ) -> PluginMetadata:
        """
        Finalize a successful installation.

        Records the plugin and loads it into the current process.
        """

        self.lock(plugin)
        self.load(plugin)

        return plugin


# ======================================================================
# ZIP Installer
# ======================================================================

class ZipInstaller(BaseInstaller):
    """Install a plugin from a ZIP archive."""

    def _validate_archive(self, archive: zipfile.ZipFile):
        """
        Validate archive structure and prevent path traversal.

        Returns the single top-level directory.
        """

        top_level_dirs = set()

        for member in archive.infolist():
            if not member.filename.strip():
                continue

            member_path = Path(member.filename)

            if member_path.is_absolute() or ".." in member_path.parts:
                raise ValueError(
                    f"Unsafe path in plugin archive: {member.filename}"
                )

            if not member_path.parts:
                continue

            top_level_dirs.add(member_path.parts[0])

        if len(top_level_dirs) != 1:
            raise ValueError(
                "Plugin ZIP must contain exactly one top-level folder."
            )

        top_folder = top_level_dirs.pop()

        if not top_folder:
            raise ValueError("Invalid plugin archive structure.")

        if not (top_folder.endswith("/") or top_folder):
            raise ValueError("Invalid plugin top-level directory.")

        return top_folder

    def install(
        self,
        zip_path: str,
        name: Optional[str] = None,
    ) -> Optional[PluginMetadata]:

        zip_path = Path(zip_path).resolve()

        if not zip_path.is_file():
            logger.error("Plugin ZIP does not exist: %s", zip_path)
            return None

        # ZIP installation requires the local plugin directory.
        self.loader.initialize()

        target_dir = self.plugin_dir

        try:
            with zipfile.ZipFile(zip_path, "r") as archive:

                top_folder = self._validate_archive(archive)

                normalized_folder = top_folder.replace("-", "_")

                dest_path = target_dir / normalized_folder

                # Verify the destination remains inside .plugins.
                dest_path = dest_path.resolve()

                if not self._is_inside_plugin_dir(dest_path):
                    raise ValueError(
                        "Plugin extraction destination is outside "
                        "the plugin directory."
                    )

                # Remove previous installation.
                if dest_path.exists():
                    if dest_path.is_dir():
                        shutil.rmtree(dest_path)
                    else:
                        dest_path.unlink()

                # Extract into the plugin directory.
                archive.extractall(target_dir)

                original_path = target_dir / top_folder

                # Normalize directory name if necessary.
                if original_path != dest_path:
                    if not original_path.exists():
                        raise ValueError(
                            "Expected plugin directory was not found "
                            "after extraction."
                        )

                    original_path.rename(dest_path)

                # Add plugin path for immediate import.
                plugin_path = str(dest_path.resolve())

                if plugin_path not in sys.path:
                    sys.path.insert(0, plugin_path)

            logger.info(
                "Plugin extracted to %s.",
                dest_path,
            )

            # Discover plugin.
            plugin_path = (
                dest_path / name
                if name
                else dest_path
            )

            plugin = self.loader.discover_plugin(str(plugin_path))

            if not plugin:
                logger.error(
                    "Failed to discover plugin in %s.",
                    plugin_path,
                )
                return None

            return self.finalize(plugin)

        except (
            zipfile.BadZipFile,
            OSError,
            ValueError,
        ) as exc:
            logger.error(
                "Failed to install ZIP plugin %s: %s",
                zip_path,
                exc,
            )

            return None

    def _is_inside_plugin_dir(self, path: Path) -> bool:
        """Check whether a path is inside the plugin directory."""

        try:
            path.relative_to(self.plugin_dir.resolve())
            return True
        except ValueError:
            return False


# ======================================================================
# Git Installer
# ======================================================================

class GitInstaller(BaseInstaller):
    """Install a plugin from a Git repository."""

    def install(
        self,
        git_url: str,
        name: Optional[str] = None,
        branch: str = "main",
    ) -> Optional[PluginMetadata]:

        repo_name = (
            name
            or git_url.rstrip("/").split("/")[-1].removesuffix(".git")
        )

        # Git installation requires .plugins/.
        self.loader.initialize()

        clone_path = self.plugin_dir / repo_name

        if clone_path.exists():
            if clone_path.is_dir():
                shutil.rmtree(clone_path)
            else:
                clone_path.unlink()

        try:
            subprocess.run(
                [
                    "git",
                    "clone",
                    "--depth",
                    "1",
                    "--branch",
                    branch,
                    git_url,
                    str(clone_path),
                ],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

            plugin = self.loader.discover_plugin(str(clone_path))

            if not plugin:
                logger.error(
                    "Failed to discover plugin in repository %s.",
                    clone_path,
                )
                return None

            return self.finalize(plugin)

        except subprocess.CalledProcessError as exc:
            logger.error(
                "Git clone failed for %s: %s",
                git_url,
                exc.stderr,
            )

        except OSError as exc:
            logger.error(
                "Git installation failed for %s: %s",
                git_url,
                exc,
            )

        return None


# ======================================================================
# URL Installer
# ======================================================================

class URLInstaller(ZipInstaller):
    """
    Download a ZIP archive from a URL and delegate installation
    to ZipInstaller.
    """

    def install(
        self,
        url: str,
        name: Optional[str] = None,
    ) -> Optional[PluginMetadata]:

        filename = name or Path(urlparse(url).path).name

        if not filename.lower().endswith(".zip"):
            filename += ".zip"

        try:
            # Use a temporary directory outside the project.
            with tempfile.TemporaryDirectory(
                prefix="djangospice-plugin-"
            ) as temp_dir:

                temp_zip_path = Path(temp_dir) / filename

                response = requests.get(
                    url,
                    stream=True,
                    timeout=60,
                )

                response.raise_for_status()

                try:
                    with temp_zip_path.open("wb") as file:
                        for chunk in response.iter_content(
                            chunk_size=8192
                        ):
                            if chunk:
                                file.write(chunk)
                finally:
                    response.close()

                logger.info(
                    "Downloaded plugin archive to %s.",
                    temp_zip_path,
                )

                # ZIP installer handles .plugins initialization.
                return super().install(
                    str(temp_zip_path),
                    name,
                )

        except requests.RequestException as exc:
            logger.error(
                "Failed to download plugin from %s: %s",
                url,
                exc,
            )

        except OSError as exc:
            logger.error(
                "Failed to process downloaded plugin: %s",
                exc,
            )

        return None


# ======================================================================
# PyPI Installer
# ======================================================================

class PipInstaller(BaseInstaller):
    """Install a plugin from PyPI or another pip-compatible source."""

    def install(
        self,
        package_name: str,
        name: Optional[str] = None,
    ) -> Optional[PluginMetadata]:

        try:
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "install",
                    package_name,
                ],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

            plugin = self.loader.discover_plugin(
                name or package_name
            )

            if not plugin:
                logger.error(
                    "Package %s was installed but no plugin "
                    "could be discovered.",
                    package_name,
                )
                return None

            return self.finalize(plugin)

        except subprocess.CalledProcessError as exc:
            logger.error(
                "Pip installation failed for %s: %s",
                package_name,
                exc.stderr,
            )

        return None


# ======================================================================
# Plugin Installer
# ======================================================================

class PluginInstaller(BaseInstaller):
    """
    Coordinates plugin installation, upgrade, removal and validation.

    Supported sources:
        - ZIP archives
        - Git repositories
        - HTTP/HTTPS ZIP URLs
        - PyPI packages

    Constructing this class does not initialize the plugin environment.
    """

    def __init__(self, loader: PluginLoader):
        super().__init__(loader)

        self.strategies: Dict[str, BaseInstaller] = {
            "zip": ZipInstaller(loader),
            "git": GitInstaller(loader),
            "url": URLInstaller(loader),
            "pip": PipInstaller(loader),
        }

    # ------------------------------------------------------------------
    # Installation
    # ------------------------------------------------------------------

    def install(
        self,
        source: str,
        name: Optional[str] = None,
    ) -> Optional[PluginMetadata]:
        """
        Select and execute the appropriate installation strategy.

        Does not initialize the plugin environment itself.
        """

        parsed = urlparse(source)

        # Git repository.
        if (
            parsed.scheme in ("http", "https", "git", "ssh")
            and parsed.path.lower().endswith(".git")
        ):
            return self.strategies["git"].install(
                source,
                name,
            )

        # Remote URL.
        if parsed.scheme in ("http", "https"):
            return self.strategies["url"].install(
                source,
                name,
            )

        # Local ZIP.
        source_path = Path(source).expanduser()

        if (
            source_path.is_file()
            and source_path.suffix.lower() == ".zip"
        ):
            return self.strategies["zip"].install(
                str(source_path),
                name,
            )

        # PyPI package or pip-compatible source.
        return self.strategies["pip"].install(
            source,
            name,
        )

    # ------------------------------------------------------------------
    # Upgrade
    # ------------------------------------------------------------------

    def upgrade(
        self,
        plugin_name: str,
        target_version: Optional[str] = None,
    ) -> Optional[PluginMetadata]:
        """
        Upgrade a PyPI-managed plugin.

        Local ZIP and Git installations should use their respective
        source-specific update mechanisms.
        """

        plugin = self.loader.discover_plugin(plugin_name)

        if not plugin:
            logger.error(
                "Plugin %s not found for upgrade.",
                plugin_name,
            )
            return None

        if not plugin.pip_name:
            logger.error(
                "Plugin %s does not have a pip package name.",
                plugin_name,
            )
            return None

        target = (
            f"{plugin.pip_name}{target_version or ''}"
        )

        try:
            pip_upgrade(target)

            new_version = pip_show_version(plugin.pip_name)

            if not new_version:
                logger.error(
                    "Could not determine the upgraded version "
                    "of %s.",
                    plugin_name,
                )
                return None

            plugin.version = new_version
            plugin.pin = f"=={new_version}"

            source_path = Path(plugin.source)

            if source_path.is_file():
                plugin.checksum = compute_file_checksum(
                    source_path
                )

            self.lock(plugin)

            logger.info(
                "Plugin %s upgraded to version %s.",
                plugin_name,
                new_version,
            )

            return plugin

        except subprocess.CalledProcessError as exc:
            logger.error(
                "Failed to upgrade plugin %s: %s",
                plugin_name,
                exc,
            )

        return None

    def upgrade_all(self) -> Dict[str, Optional[PluginMetadata]]:
        """Upgrade all plugins recorded in the lock file."""

        plugins = self.lock_file.get_plugins()
        results = {}

        for plugin_name in plugins:
            results[plugin_name] = self.upgrade(plugin_name)

        return results

    # ------------------------------------------------------------------
    # Uninstallation
    # ------------------------------------------------------------------

    def uninstall(self, plugin_name: str) -> bool:
        """
        Uninstall a plugin and remove its lock-file entry.

        Python packages are removed through pip.
        Locally installed ZIP/Git plugins are removed from .plugins/.
        """

        plugin = self.loader.discover_plugin(plugin_name)

        if not plugin:
            logger.warning(
                "Plugin %s was not discovered. "
                "Checking lock file for its installation record.",
                plugin_name,
            )

        try:
            if plugin:
                source_path = (
                    Path(plugin.source).resolve()
                    if plugin.source
                    else None
                )

                # Local plugin: remove only paths inside .plugins/.
                if (
                    source_path
                    and self._is_local_plugin(source_path)
                ):
                    self._remove_local_plugin(source_path)

                # Package-managed plugin: uninstall using pip.
                elif plugin.pip_name:
                    pip_uninstall(plugin.pip_name)

            # Remove lock-file record.
            removed = self.lock_file.delete_plugin(plugin_name)

            # Unload plugin from current process.
            self.loader.unload_plugin(plugin_name)

            if removed or plugin:
                logger.info(
                    "Plugin %s uninstalled successfully.",
                    plugin_name,
                )

            return bool(removed or plugin)

        except subprocess.CalledProcessError as exc:
            logger.error(
                "Failed to uninstall plugin %s: %s",
                plugin_name,
                exc,
            )
            return False

        except OSError as exc:
            logger.error(
                "Failed to remove plugin %s: %s",
                plugin_name,
                exc,
            )
            return False

    def _is_local_plugin(self, path: Path) -> bool:
        """Determine whether a plugin source is inside .plugins/."""

        try:
            path.relative_to(self.plugin_dir.resolve())
            return True
        except ValueError:
            return False

    def _remove_local_plugin(self, path: Path):
        """Remove a local plugin directory or file."""

        if not self._is_local_plugin(path):
            raise ValueError(
                "Refusing to remove a path outside the plugin directory."
            )

        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def check_plugins(self):
        """
        Validate installed packages against the lock file.

        Returns:
            (errors, warnings)
        """

        locked_plugins = self.lock_file.get_locked()

        try:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "list",
                    "--format=json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )

            installed_packages = {
                package["name"].lower(): package["version"]
                for package in json.loads(result.stdout)
            }

        except (
            subprocess.CalledProcessError,
            json.JSONDecodeError,
        ) as exc:
            raise RuntimeError(
                f"Failed to retrieve installed packages: {exc}"
            ) from exc

        errors = []
        warnings = []

        for plugin in locked_plugins:

            if not plugin.pip_name:
                continue

            package_name = plugin.pip_name.lower()
            installed_version = installed_packages.get(package_name)

            if not installed_version:
                errors.append(
                    f"Plugin '{plugin.name}' locked to "
                    f"{plugin.version} but not installed."
                )
                continue

            if (
                plugin.pin
                and not match_version(
                    installed_version,
                    plugin.pin,
                )
            ):
                errors.append(
                    f"Plugin '{plugin.name}': installed "
                    f"{installed_version} does not satisfy "
                    f"pin '{plugin.pin}'."
                )

            if (
                plugin.version != "unknown"
                and installed_version != plugin.version
            ):
                errors.append(
                    f"Plugin '{plugin.name}': installed "
                    f"{installed_version} != locked "
                    f"{plugin.version}."
                )

        # Detect installed but untracked Djangospice packages.
        locked_names = {
            plugin.pip_name.lower()
            for plugin in locked_plugins
            if plugin.pip_name
        }

        for package_name, version in installed_packages.items():

            if (
                package_name.startswith("djangospice-")
                or package_name.startswith("djangospice_")
            ) and package_name not in locked_names:

                warnings.append(
                    f"Package '{package_name}' version {version} "
                    f"is installed but not tracked in the lock file."
                )

        return errors, warnings

    # ------------------------------------------------------------------
    # Outdated packages
    # ------------------------------------------------------------------

    def list_outdated(self) -> dict:
        """Return installed packages with newer available versions."""

        try:
            outdated_json = pip_list_outdated_json()
            return json.loads(outdated_json)

        except Exception as exc:
            logger.error(
                "Failed to retrieve outdated plugin list: %s",
                exc,
            )
            return {}
