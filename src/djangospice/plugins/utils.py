import os
import re
import shutil
import subprocess
import sys
import hashlib
import semver
from pathlib import Path
from typing import Optional


def ensure_django_installed():
    """Ensure Django is installed, install if missing."""
    try:
        import django  # type: ignore # noqa: F401
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "django"])


def copy_file(src_path, dest_path):
    """
    Copies a file from src_path to dest_path.
    Ensures that the destination directory exists.
    """
    src_path = Path(src_path)
    dest_path = Path(dest_path)

    if not src_path.exists():
        raise FileNotFoundError(f"Source file not found: {src_path}")

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src_path, dest_path)
    return dest_path


def match_version(version: str, constraint: Optional[str]) -> bool:
    """
    Checks if a version string satisfies a semantic versioning constraint.
    """
    if not constraint:
        return True
    try:
        return semver.match(version, constraint)
    except Exception:
        return version == constraint        


def compare_version(a: str, b: str) -> int:
    """
    Compares two semantic version strings.
    """
    try:
        return semver.compare(a, b)
    except Exception:
        return (a > b) - (a < b)


def compute_file_checksum(file_path: Path) -> str:
    """Compute SHA256 of a file."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return f"sha256:{hasher.hexdigest()}"


def get_distribution_checksum(dist) -> Optional[str]:
    """
    Extract a checksum from RECORD if available.
    Returns the first sha256 entry found, else None.
    """
    dist_info_path = Path(dist.locate_file(""))
    record_file = dist_info_path / "RECORD"

    if not record_file.exists():
        return None

    try:
        with open(record_file, "r", encoding="utf-8") as f:
            for line in f:
                parts = line.strip().split(",")
                if len(parts) >= 2 and parts[1].startswith("sha256="):
                    return parts[1]
    except Exception:
        return None

    return None

