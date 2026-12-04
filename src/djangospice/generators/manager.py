
from pathlib import Path

from .registry import registry


class GeneratorManager:
    """
    Resolves and executes registered generators.

    Supports related scaffold generation:

        event EventName --listener ListenerName
        listener ListenerName --event EventName

    Related generators are prepared and validated before any files
    are written.
    """

    def __init__(self, project_root=None):
        self.project_root = Path(project_root or Path.cwd()).resolve()

    def generate(self, generator, name, **options):
        """
        Generate an artifact, optionally with a related artifact.
        """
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

    def _generate_pair(
        self,
        first_generator,
        first_name,
        second_generator,
        second_name,
        second_options,
        options,
    ):
        """
        Prepare, validate and commit two related generators.
        """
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

        committed = []

        try:
            for item in prepared:
                committed.extend(
                    self._commit(item)
                )

        except Exception:
            self._rollback(committed)
            raise

        return self._combine_results(
            *(item["result"] for item in prepared)
        )

    def _prepare_generator(self, generator, name, options):
        """
        Instantiate and execute a generator in dry-run mode.

        Generators must respect dry_run and return their planned
        output paths without writing files.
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

        files = []

        for file_path in result["files"]:
            path = Path(file_path)

            if not path.is_absolute():
                path = self.project_root / path

            path = path.resolve()

            if not path.is_relative_to(self.project_root):
                raise ValueError(
                    f"Generator '{generator}' attempted to write "
                    f"outside the project directory: {path}"
                )

            files.append(path)

        result["files"] = [str(path) for path in files]

        return {
            "generator": generator,
            "name": name,
            "instance": instance,
            "result": result,
            "files": files,
        }

    def _validate_prepared(self, prepared, options):
        """
        Validate all planned output paths before committing.
        """
        seen = set()
        force = options.get("force", False)

        for item in prepared:
            for path in item["files"]:
                if path in seen:
                    raise ValueError(
                        f"Multiple generators target the same file: {path}"
                    )

                seen.add(path)

                if path.exists() and not force:
                    raise FileExistsError(
                        f"File already exists: {path}. "
                        "Use --force to overwrite it."
                    )

                if path.exists() and path.is_dir():
                    raise IsADirectoryError(
                        f"Output path is a directory: {path}"
                    )

    def _commit(self, item):
        """
        Commit one prepared generator.

        Returns paths that were newly created, for rollback.
        """
        instance = item["instance"]
        result = item["result"]

        # The generator has already rendered its output during
        # preparation. It must support committing that prepared
        # result without changing its planned paths.
        if hasattr(instance, "commit"):
            instance.commit(result)
        else:
            raise TypeError(
                f"Generator '{item['generator']}' must implement "
                "commit(result) to support related generation."
            )

        return item["files"]

    @staticmethod
    def _rollback(paths):
        """
        Remove files created during a failed paired operation.
        """
        for path in reversed(paths):
            try:
                if path.is_file():
                    path.unlink()
            except OSError:
                pass

    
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

        committed = []

        try:
            committed.extend(
                self._commit(prepared)
            )
        except Exception:
            self._rollback(committed)
            raise

        return prepared["result"]


    @staticmethod
    def _resolve(generator):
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
        """
        Normalize generator output into a consistent result.
        """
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
        """
        Combine the results of multiple generators.
        """
        files = []

        for result in results:
            files.extend(result.get("files", []))

        return {
            "files": files,
            "results": list(results),
        }
