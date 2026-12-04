import os
import stat
import tempfile

from pathlib import Path

from .registry import registry


class GeneratorManager:
    """
    Resolve and execute registered generators.

    All generators prepare artifacts without writing to disk.
    The manager validates and commits those artifacts as a single
    filesystem transaction.

    Supports related generation:

        event EventName --listener ListenerName
        listener ListenerName --event EventName
    """

    def __init__(self, project_root=None):
        """Initialize the manager with the project root."""
        self.project_root = Path(project_root or Path.cwd()).resolve()

    def generate(self, generator, name, **options):
        """Generate an artifact, optionally with a related artifact."""
        generator = generator.lower()

        listener_name = options.pop("listener", None)
        event_name = options.pop("event", None)

        self._validate_related_options(
            generator,
            listener_name,
            event_name,
        )

        if generator == "event" and listener_name:
            return self._generate_pair(
                first_generator="event",
                first_name=name,
                second_generator="listener",
                second_name=listener_name,
                second_options={"event": name},
                options=options,
            )

        if generator == "listener" and event_name:
            return self._generate_pair(
                first_generator="event",
                first_name=event_name,
                second_generator="listener",
                second_name=name,
                second_options={"event": event_name},
                options=options,
            )

        return self._generate_one(
            generator=generator,
            name=name,
            options=options,
        )

    def _validate_related_options(
        self,
        generator,
        listener_name,
        event_name,
    ):
        """Validate options for related event and listener generation."""
        if listener_name and generator != "event":
            raise ValueError(
                "--listener can only be used with the event generator."
            )

        if event_name and generator != "listener":
            raise ValueError(
                "--event can only be used with the listener generator."
            )

        if listener_name and event_name:
            raise ValueError(
                "Use either --listener or --event, not both."
            )

        if listener_name and not listener_name.strip():
            raise ValueError("Listener name cannot be empty.")

        if event_name and not event_name.strip():
            raise ValueError("Event name cannot be empty.")

    def _generate_one(self, generator, name, options):
        """Prepare, validate and commit a single generator."""
        prepared = self._prepare_generator(
            generator,
            name,
            options,
        )

        if options.get("dry_run"):
            return prepared["result"]

        self._validate_prepared(
            [prepared],
            options,
        )

        self._commit_all([prepared])

        return prepared["result"]

    def _generate_pair(
        self,
        first_generator,
        first_name,
        second_generator,
        second_name,
        second_options,
        options,
    ):
        """Prepare and commit two related generators transactionally."""
        first = self._prepare_generator(
            first_generator,
            first_name,
            options,
        )

        second = self._prepare_generator(
            second_generator,
            second_name,
            {
                **options,
                **second_options,
            },
        )

        prepared = [first, second]

        if options.get("dry_run"):
            return self._combine_results(
                *(item["result"] for item in prepared)
            )

        self._validate_prepared(prepared, options)
        self._commit_all(prepared)

        return self._combine_results(
            *(item["result"] for item in prepared)
        )

    def _prepare_generator(self, generator, name, options):
        """
        Instantiate a generator and prepare its output artifacts.

        Preparation always runs in dry-run mode. Generators must not
        perform filesystem writes from their generate() methods.
        """
        generator_class = self._resolve(generator)

        instance_options = {
            **options,
            "dry_run": True,
        }

        instance = generator_class(
            project_root=self.project_root,
            name=name,
            **instance_options,
        )

        result = self._normalize_result(
            generator,
            instance.generate(),
        )

        if hasattr(instance, "prepared_artifacts"):
            artifacts = instance.prepared_artifacts()
        else:
            artifacts = result.get("artifacts", [])

        if not artifacts:
            raise ValueError(
                f"Generator '{generator}' did not prepare any artifacts. "
                "Generators must use prepare_file() or "
                "prepare_artifact() instead of writing files directly."
            )

        normalized_artifacts = []

        for artifact in artifacts:
            if not isinstance(artifact, dict):
                raise TypeError(
                    f"Generator '{generator}' returned an invalid artifact."
                )

            if "path" not in artifact or "content" not in artifact:
                raise ValueError(
                    f"Generator '{generator}' returned an artifact "
                    "without a path or content."
                )

            path = self._normalize_path(artifact["path"])
            content = artifact["content"]

            if not isinstance(content, str):
                raise TypeError(
                    f"Artifact content must be a string: {path}"
                )

            normalized_artifacts.append({
                "path": path,
                "content": content,
            })

        files = [str(item["path"]) for item in normalized_artifacts]

        result["files"] = files
        result["artifacts"] = normalized_artifacts

        return {
            "generator": generator,
            "name": name,
            "instance": instance,
            "result": result,
            "artifacts": normalized_artifacts,
            "files": [item["path"] for item in normalized_artifacts],
        }

    def _normalize_path(self, path):
        """Resolve an artifact path and prevent project-root escape."""
        path = Path(path)

        if not path.is_absolute():
            path = self.project_root / path

        path = path.resolve()

        if not path.is_relative_to(self.project_root):
            raise ValueError(
                f"Generator attempted to write outside the project "
                f"directory: {path}"
            )

        return path

    def _validate_prepared(self, prepared, options):
        """Validate every artifact before any filesystem writes occur."""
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
                    raise IsADirectoryError(
                        f"Output path is a directory: {path}"
                    )

                if path.exists() and not force:
                    raise FileExistsError(
                        f"File already exists: {path}. "
                        "Use --force to overwrite it."
                    )

    def _commit_all(self, prepared):
        """
        Commit all prepared artifacts as one filesystem transaction.

        Existing files are backed up in memory before replacement.
        If any operation fails, changes are rolled back in reverse order.
        """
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
                        original_mode = stat.S_IMODE(
                            path.stat().st_mode
                        )

                    entry = {
                        "path": path,
                        "existed": existed,
                        "content": original_content,
                        "mode": original_mode,
                    }

                    # Record the operation before replacement so that
                    # rollback can recover from a failed replacement.
                    journal.append(entry)

                    temporary_path = self._write_temporary_file(
                        path,
                        content,
                        original_mode,
                    )

                    temporary_files.append(temporary_path)

                    os.replace(
                        temporary_path,
                        path,
                    )

                    temporary_files.remove(temporary_path)

        except Exception:
            self._rollback(
                journal,
                created_directories,
            )
            raise

        finally:
            self._cleanup_temporary_files(temporary_files)

    def _create_parent_directories(self, directory, created_directories):
        """Create missing parent directories and record them for rollback."""
        missing = []

        current = directory

        while (
            current != self.project_root
            and not current.exists()
        ):
            missing.append(current)
            current = current.parent

        if current != self.project_root and not current.is_dir():
            raise NotADirectoryError(
                f"Parent path is not a directory: {current}"
            )

        for path in reversed(missing):
            path.mkdir()
            created_directories.append(path)

    @staticmethod
    def _write_temporary_file(target, content, mode=None):
        """Write content to a temporary file beside its destination."""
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
        """Restore overwritten files and remove newly created files."""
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
                # Continue attempting to restore the remaining files.
                pass

        for directory in reversed(created_directories):
            try:
                directory.rmdir()
            except OSError:
                # Non-empty directories are deliberately preserved.
                pass

    @staticmethod
    def _restore_file(path, content, mode):
        """Atomically restore a previously overwritten file."""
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
        """Remove any temporary files left after a failed operation."""
        for path in paths:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass

    @staticmethod
    def _resolve(generator):
        """Resolve a generator name to its registered generator class."""
        generator_class = registry.get(generator)

        if generator_class is None:
            available = ", ".join(registry.names())

            raise ValueError(
                f"Unknown generator '{generator}'. "
                f"Available generators: {available}"
            )

        return generator_class

    @staticmethod
    def _normalize_result(generator, result):
        """Normalize generator output into a consistent result dictionary."""
        if isinstance(result, dict):
            if "files" not in result:
                raise ValueError(
                    f"Generator '{generator}' did not return a 'files' key."
                )

            return result

        if isinstance(result, (str, Path)):
            return {"files": [str(result)]}

        if isinstance(result, (list, tuple)):
            return {
                "files": [str(path) for path in result]
            }

        raise TypeError(
            f"Generator '{generator}' returned an unsupported result: "
            f"{type(result).__name__}"
        )

    @staticmethod
    def _combine_results(*results):
        """Combine the results of multiple generators."""
        files = []

        for result in results:
            files.extend(result.get("files", []))

        return {
            "files": files,
            "results": list(results),
        }
