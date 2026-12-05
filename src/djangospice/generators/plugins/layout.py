
from dataclasses import dataclass
from pathlib import Path

from djangospice.core.formatting import safe_path

from .naming import PluginNames


@dataclass(frozen=True)
class PluginLayout:
    output_root: Path
    repository: Path
    package: Path


class PluginLayoutResolver:

    @staticmethod
    def resolve(
        project_root: Path,
        output_dir: Path,
        names: PluginNames,
    ) -> PluginLayout:
        project_root = Path(project_root).resolve()
        output_dir = Path(output_dir)

        # Resolve the output directory relative to the project root.
        if output_dir.is_absolute():
            try:
                relative_output = output_dir.resolve().relative_to(
                    project_root
                )
            except ValueError as exc:
                raise ValueError(
                    "Plugin output directory must be inside "
                    f"the project root: {project_root}"
                ) from exc
        else:
            relative_output = output_dir

        output_root = safe_path(
            project_root,
            relative_output,
        )

        repository = safe_path(
            project_root,
            output_root / names.repo_name,
        )

        # The package directory follows the Python module namespace.
        package_parts = names.module_name.split(".")
        package_relative = Path(*package_parts)

        package = safe_path(
            project_root,
            repository / package_relative,
        )

        return PluginLayout(
            output_root=output_root,
            repository=repository,
            package=package,
        )
