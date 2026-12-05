from pathlib import Path

from djangospice.generators.registry import registry


class PreparationMixin:
    """Resolve generators and prepare their output without writing to disk."""

    def _prepare_generator(self, generator, name, options):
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
                raise TypeError(f"Artifact content must be a string: {path}")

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
        path = Path(path)

        if not path.is_absolute():
            path = self.project_root / path

        path = path.resolve()

        if not path.is_relative_to(self.project_root):
            raise ValueError(
                "Generator attempted to write outside the project "
                f"directory: {path}"
            )

        return path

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
