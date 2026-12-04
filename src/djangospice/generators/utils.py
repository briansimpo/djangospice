
import re
from pathlib import Path


def to_snake_case(value: str) -> str:
    """Convert a class or arbitrary name to snake_case."""
    value = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", value)
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", value)
    value = re.sub(r"[^a-zA-Z0-9]+", "_", value)
    return value.strip("_").lower()


def to_pascal_case(value: str) -> str:
    """Convert a name to PascalCase."""
    parts = re.split(r"[^a-zA-Z0-9]+", value)
    return "".join(part[:1].upper() + part[1:] for part in parts if part)


def to_kebab_case(value: str) -> str:
    """Convert a name to kebab-case."""
    return to_snake_case(value).replace("_", "-")


def validate_name(value: str) -> str:
    """Validate a generated artifact name."""
    if not value or not value.strip():
        raise ValueError("A name is required.")

    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", value):
        raise ValueError(
            "Names must start with a letter and contain only "
            "letters, numbers and underscores."
        )

    return value


def safe_path(base: Path, path: str | Path) -> Path:
    """Resolve a path and prevent it escaping the base directory."""
    base = base.resolve()
    target = (base / path).resolve()

    if target != base and base not in target.parents:
        raise ValueError("The requested path is outside the project directory.")

    return target
