
from abc import ABC, abstractmethod
from pathlib import Path
from string import Template

from .utils import (
    safe_path,
    to_kebab_case,
    to_pascal_case,
    to_snake_case,
    validate_name,
)


class BaseGenerator(ABC):

    generator_name = None
    aliases = ()
    description = ""
    template_directory = None
    default_template = None

    def __init__(
        self,
        project_root=None,
        name=None,
        *,
        app=None,
        path=None,
        force=False,
        dry_run=False,
        namespace=None,
        template=None,
        **options,
    ):
        self.project_root = Path(
            project_root or Path.cwd()
        ).resolve()

        self.artifact_name = validate_name(name) if name else None

        self.generator_type = (
            self.generator_name or self.__class__.__name__
        )

        self.app = app
        self.custom_path = path
        self.force = force
        self.dry_run = dry_run
        self.namespace = namespace
        self.template = template
        self.options = options

        if self.artifact_name:
            self.class_name = to_pascal_case(self.artifact_name)
            self.file_name = to_snake_case(self.artifact_name)
            self.kebab_name = to_kebab_case(self.artifact_name)
        else:
            self.class_name = None
            self.file_name = None
            self.kebab_name = None

        self._prepared_artifacts = []

    @abstractmethod
    def generate(self):
        """
        Prepare generated artifacts.

        Implementations should render their content and register
        artifacts using prepare_file(). They should not write files.
        """
        raise NotImplementedError

    @property
    def builtin_templates_path(self):
        return Path(__file__).parent / "templates"

    def get_template_path(self, filename=None):
        """
        Resolve a template.

        Resolution order:
        1. Explicitly supplied template path.
        2. Project-level template override.
        3. Built-in template.
        """
        filename = filename or self.default_template

        if not filename:
            raise ValueError(
                f"No template specified for {self.generator_type}."
            )

        if self.template:
            template_path = Path(self.template)

            if not template_path.is_absolute():
                template_path = self.project_root / template_path

            if template_path.is_file():
                return template_path

            raise FileNotFoundError(
                f"Specified template not found: {template_path}"
            )

        if not self.template_directory:
            raise ValueError(
                f"No template directory configured for "
                f"{self.generator_type}."
            )

        override = (
            self.project_root
            / ".djangospice"
            / "templates"
            / self.template_directory
            / filename
        )

        if override.is_file():
            return override

        builtin = (
            self.builtin_templates_path
            / self.template_directory
            / filename
        )

        if builtin.is_file():
            return builtin

        raise FileNotFoundError(
            f"Template '{filename}' not found for "
            f"generator '{self.generator_type}'."
        )

    def context(self):
        return {
            "name": self.artifact_name,
            "class_name": self.class_name,
            "file_name": self.file_name,
            "kebab_name": self.kebab_name,
            "app": self.app or self.file_name,
            "namespace": self.namespace or "",
        }

    def render_template(self, filename=None, **extra_context):
        template_path = self.get_template_path(filename)

        source = template_path.read_text(encoding="utf-8")

        context = self.context()
        context.update(extra_context)

        return Template(source).substitute(context)

    def output_directory(self):
        if self.custom_path:
            return safe_path(self.project_root, self.custom_path)

        if self.app:
            return safe_path(
                self.project_root,
                Path("apps") / self.app,
            )

        return self.project_root / "apps"

    def output_file(self, filename):
        return safe_path(self.output_directory(), filename)

    def prepare_file(self, filename, content):
        target = self.output_file(filename)

        return self.prepare_artifact(target, content)


    def prepare_artifact(self, path, content):
        target = safe_path(self.project_root, path)

        for artifact in self._prepared_artifacts:
            if artifact["path"] == target:
                artifact["content"] = content
                return target

        self._prepared_artifacts.append({
            "path": target,
            "content": content,
        })

        return target

    def prepared_artifacts(self):
        """
        Return the artifacts prepared by this generator.
        """
        return list(self._prepared_artifacts)

    def commit(self, result=None):
        """
        Write prepared artifacts to disk.

        Existing files are overwritten only when force=True.
        """
        artifacts = self._prepared_artifacts

        if result is not None:
            artifacts = result.get(
                "artifacts",
                artifacts,
            )

        written = []

        for artifact in artifacts:
            target = Path(artifact["path"])
            content = artifact["content"]

            if target.exists() and not self.force:
                raise FileExistsError(
                    f"{target} already exists. "
                    "Use --force to overwrite."
                )

            target.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            target.write_text(
                content,
                encoding="utf-8",
            )

            written.append(target)

        return written

    def write_file(self, filename, content):
        """
        Backward-compatible direct file writing.

        Prefer prepare_file() for generators participating in
        coordinated generation.
        """
        target = self.output_file(filename)

        if target.exists() and not self.force:
            raise FileExistsError(
                f"{target} already exists. Use --force to overwrite."
            )

        if self.dry_run:
            return target

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

        return target

    def result(self, files=None):
        """
        Return the standardized generation result.
        """
        artifacts = self.prepared_artifacts()

        if files is None:
            files = [
                artifact["path"]
                for artifact in artifacts
            ]

        return {
            "generator": self.generator_type,
            "name": self.artifact_name,
            "class_name": self.class_name,
            "files": [str(path) for path in files],
            "artifacts": [
                {
                    "path": str(artifact["path"]),
                    "content": artifact["content"],
                }
                for artifact in artifacts
            ],
            "dry_run": self.dry_run,
        }
