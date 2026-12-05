from pathlib import Path

from djangospice.generators.utils import safe_path, to_snake_case


class TemplateScaffoldMixin:
    """
    Adds optional companion-template generation to a module generator.

    Expected attributes:
        companion_template
        template_subdirectory

    Template output convention:
        apps/<app>/templates/<app>/<template_subdirectory>/<file_name>.html
    """

    companion_template = None
    template_subdirectory = None

    def generate(self):
        """Generate the source scaffold and optional companion template."""

        files = []

        template_only = self.options.get("generate_template", False)
        with_template = self.options.get("with_template", False)

        if not template_only:
            files.append(super().generate())

        if template_only or with_template:
            files.append(self.generate_companion_template())

        return self.result(files)

    def get_template_output_path(self):
        """Resolve the companion template output path."""

        if not self.app:
            raise ValueError(
                f"An application must be specified to generate the "
                f"{self.generator_name} template."
            )

        app_name = Path(self.app).name

        template_directory = (
            Path(self.options["template_path"])
            if self.options.get("template_path")
            else Path(self.template_subdirectory or "")
        )

        relative_path = (
            Path("apps")
            / app_name
            / "templates"
            / app_name
            / template_directory
            / f"{self.file_name}.html"
        )

        return safe_path(self.project_root, relative_path)

    def generate_companion_template(self):
        """Stage the companion template artifact."""

        if not self.companion_template:
            raise ValueError(
                f"{self.generator_name} does not support companion templates."
            )

        output_path = self.get_template_output_path()

        if output_path.exists() and not self.force:
            raise FileExistsError(
                f"Template already exists: {output_path}. "
                "Use --force to overwrite it."
            )

        content = self.render_template(
            self.companion_template,
            template_name=self.kebab_name,
        )

        self.prepare_artifact(
            output_path,
            content,
        )

        return output_path


class NamespacedTemplateMixin:
    """
    Adds app-namespaced template configuration to a generator.

    Expected attributes:
        module_directory

    Provides:
        template_import
        namespace_import
        template_configuration
    """

    def context(self):
        context = super().context()

        with_template = (
            self.options.get("with_template", False)
            or self.options.get("generate_template", False)
        )

        app_name = to_snake_case(self.app) if self.app else None

        namespace = self.namespace or (
            f"apps.{app_name}.apps"
            if app_name else None
        )

        context.update({
            "template_import": (
                "from djangospice.utils import get_template_name"
                if with_template else ""
            ),
            "namespace_import": (
                f"from {namespace} import namespace"
                if with_template and namespace else ""
            ),
            "template_configuration": (
                f'template_name = get_template_name('
                f'"{self.module_directory}/{self.file_name}.html", namespace)'
                if with_template else ""
            ),
        })

        return context

