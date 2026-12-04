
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
    """
    Base class for all Djangospice scaffold generators.

    Subclasses define their own output paths and generation logic.
    """

    name = None
    aliases = ()
    description = ""
    templates_dir = None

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

        self.name = validate_name(name) if name else None
        self.generator_type = type(self).name
        self.app = app
        self.custom_path = path
        self.force = force
        self.dry_run = dry_run
        self.namespace = namespace
        self.template = template
        self.options = options

        if self.name:
            self.class_name = to_pascal_case(self.name)
            self.file_name = to_snake_case(self.name)
            self.kebab_name = to_kebab_case(self.name)
        else:
            self.class_name = None
            self.file_name = None
            self.kebab_name = None

    @abstractmethod
    def generate(self):
        """Generate the artifact."""
        raise NotImplementedError

    def output_directory(self) -> Path:
        """Return the directory where generated files should be written."""
        if self.custom_path:
            return safe_path(self.project_root, self.custom_path)

        if self.app:
            return safe_path(
                self.project_root,
                Path(self.app) / "generated",
            )

        return self.project_root / "generated"

    def output_file(self, filename: str) -> Path:
        """Resolve an output filename safely."""
        return safe_path(self.output_directory(), filename)

    def context(self) -> dict:
        """Common values available to templates."""
        return {
            "name": self.name,
            "class_name": self.class_name,
            "file_name": self.file_name,
            "kebab_name": self.kebab_name,
            "app": self.app,
            "namespace": self.namespace,
        }

    def render_string(self, source: str, **extra_context) -> str:
        """Render a string using Python's standard Template engine."""
        context = self.context()
        context.update(extra_context)

        return Template(source).substitute(context)

    def render_template(self, template_name: str, **extra_context) -> str:
        """Load and render a template from the generator's template directory."""
        if not self.templates_dir:
            raise NotImplementedError(
                f"{self.__class__.__name__} has no templates directory."
            )

        template_path = Path(self.templates_dir) / template_name

        if not template_path.is_file():
            raise FileNotFoundError(
                f"Generator template not found: {template_path}"
            )

        source = template_path.read_text(encoding="utf-8")
        return self.render_string(source, **extra_context)

    def write_file(self, filename: str, content: str) -> Path:
        """Write a generated file, respecting dry-run and force options."""
        target = self.output_file(filename)

        if target.exists() and not self.force:
            raise FileExistsError(
                f"{target} already exists. Use --force to overwrite it."
            )

        if self.dry_run:
            return target

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

        return target

    def result(self, files=None) -> dict:
        """Standardized generator result."""
        return {
            "generator": self.generator_type,
            "name": self.name,
            "class_name": self.class_name,
            "files": [str(path) for path in (files or [])],
            "dry_run": self.dry_run,
        }
