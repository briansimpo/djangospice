import os
import stat
import tempfile
from pathlib import Path


class TransactionMixin:
    """Validate and atomically commit all prepared generator artifacts."""

    def _validate_prepared(self, prepared, options):
        seen = set()
        force = options.get("force", False)

        for item in prepared:
            for artifact in item["artifacts"]:
                path = artifact["path"]

                if path in seen:
                    raise ValueError(
                        f"Multiple generators target the same file: {path}"
                    )

                seen.add(path)

                if path.exists() and path.is_dir():
                    raise IsADirectoryError(f"Output path is a directory: {path}")

                if path.exists() and not force:
                    raise FileExistsError(
                        f"File already exists: {path}. "
                        "Use --force to overwrite it."
                    )

    def _commit_all(self, prepared):
        journal = []
        created_directories = []
        temporary_files = []

        try:
            for item in prepared:
                for artifact in item["artifacts"]:
                    path = artifact["path"]
                    content = artifact["content"]

                    self._create_parent_directories(
                        path.parent,
                        created_directories,
                    )

                    existed = path.exists()
                    original_content = None
                    original_mode = None

                    if existed:
                        original_content = path.read_bytes()
                        original_mode = stat.S_IMODE(path.stat().st_mode)

                    journal.append({
                        "path": path,
                        "existed": existed,
                        "content": original_content,
                        "mode": original_mode,
                    })

                    temporary_path = self._write_temporary_file(
                        path,
                        content,
                        original_mode,
                    )
                    temporary_files.append(temporary_path)

                    os.replace(temporary_path, path)
                    temporary_files.remove(temporary_path)

        except Exception:
            self._rollback(journal, created_directories)
            raise

        finally:
            self._cleanup_temporary_files(temporary_files)

    def _create_parent_directories(self, directory, created_directories):
        missing = []
        current = directory

        while current != self.project_root and not current.exists():
            missing.append(current)
            current = current.parent

        if current != self.project_root and not current.is_dir():
            raise NotADirectoryError(f"Parent path is not a directory: {current}")

        for path in reversed(missing):
            path.mkdir()
            created_directories.append(path)

    @staticmethod
    def _write_temporary_file(target, content, mode=None):
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{target.name}.",
            suffix=".tmp",
            dir=target.parent,
        )
        temporary_path = Path(temporary_name)

        try:
            with os.fdopen(
                descriptor,
                "w",
                encoding="utf-8",
                newline="",
            ) as temporary_file:
                temporary_file.write(content)
                temporary_file.flush()
                os.fsync(temporary_file.fileno())

            if mode is not None:
                temporary_path.chmod(mode)

            return temporary_path

        except Exception:
            try:
                os.close(descriptor)
            except OSError:
                pass

            temporary_path.unlink(missing_ok=True)
            raise

    def _rollback(self, journal, created_directories):
        for entry in reversed(journal):
            path = entry["path"]

            try:
                if entry["existed"]:
                    self._restore_file(
                        path,
                        entry["content"],
                        entry["mode"],
                    )
                else:
                    path.unlink(missing_ok=True)
            except OSError:
                # Continue restoring the remaining files.
                pass

        for directory in reversed(created_directories):
            try:
                directory.rmdir()
            except OSError:
                # Preserve directories that are no longer empty.
                pass

    @staticmethod
    def _restore_file(path, content, mode):
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{path.name}.",
            suffix=".rollback",
            dir=path.parent,
        )
        temporary_path = Path(temporary_name)

        try:
            with os.fdopen(descriptor, "wb") as temporary_file:
                temporary_file.write(content)
                temporary_file.flush()
                os.fsync(temporary_file.fileno())

            if mode is not None:
                temporary_path.chmod(mode)

            os.replace(temporary_path, path)

        except Exception:
            try:
                os.close(descriptor)
            except OSError:
                pass

            temporary_path.unlink(missing_ok=True)
            raise

    @staticmethod
    def _cleanup_temporary_files(paths):
        for path in paths:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
