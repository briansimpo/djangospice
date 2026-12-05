from dataclasses import dataclass

from djangospice.core.formatting import pascal_case



@dataclass(frozen=True)
class PluginNames:
    module_name: str
    short_name: str
    pkg_name: str
    repo_name: str
    class_name: str


class PluginNaming:
    DEFAULT_NAMESPACE = "djangospice"

    @classmethod
    def resolve(cls, name: str, official: bool = False) -> PluginNames:
        if not name or not name.strip():
            raise ValueError("Plugin name cannot be empty.")

        normalized = name.strip().lower().replace("-", "_")
        parts = normalized.split(".")

        if any(not part or not part.isidentifier() for part in parts):
            raise ValueError(
                f"Invalid plugin name: '{name}'. "
                "Use valid Python identifiers separated by dots."
            )

        if official:
            parts = cls._apply_official_namespace(parts)

        module_name = ".".join(parts)
        short_name = parts[-1]
        pkg_name = "_".join(parts)
        repo_name = pkg_name.replace("_", "-")

        return PluginNames(
            module_name=module_name,
            short_name=short_name,
            pkg_name=pkg_name,
            repo_name=repo_name,
            class_name=pascal_case(short_name),
        )

    @classmethod
    def _apply_official_namespace(cls, parts: list[str]) -> list[str]:
        namespace = cls.DEFAULT_NAMESPACE
        first = parts[0]

        if first == namespace:
            return parts

        if first.startswith(f"{namespace}_"):
            suffix = first[len(namespace) + 1:]

            return (
                [namespace, suffix]
                + parts[1:]
            )

        return [namespace] + parts
