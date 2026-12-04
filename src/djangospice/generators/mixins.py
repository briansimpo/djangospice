from pathlib import Path

from .utils import safe_path


class TemplateScaffoldMixin:
    """
    Adds optional companion-template generation to a module generator.

    Expected attributes:
        template_directory
        default_template
        companion_template
        template_subdirectory
    """

    companion_template = None
    template_subdirectory = None

    def generate(self):
        files = []

        template_only = self.options.get("generate_template", False)
        with_template = self.options.get("with_template", False)

        if not template_only:
            files.append(super().generate())

        if template_only or with_template:
            files.append(self.generate_companion_template())

        return self.result(files)

    def generate_companion_template(self):
        if not self.companion_template:
            raise ValueError(
                f"{self.generator_name} does not support companion templates."
            )

        filename = f"{self.file_name}.html"

        custom_directory = self.options.get("template_path")

        if custom_directory:
            output_directory = Path(custom_directory)
        else:
            output_directory = (
                Path("templates") / (self.template_subdirectory or "")
            )

        if self.app:
            output_directory = Path("apps") / self.app / output_directory

        output_path = safe_path(
            self.project_root,
            output_directory / filename,
        )

        if output_path.exists() and not self.force:
            raise FileExistsError(
                f"Template already exists: {output_path}. "
                "Use --force to overwrite it."
            )

        content = self.render_template(
            self.companion_template,
            template_name=self.kebab_name,
        )

        if not self.dry_run:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(content, encoding="utf-8")

        return output_path