import json

from djangospice.core.formatting import safe_path

from .plugins import PluginConfig
from .plugins import PluginLayoutResolver
from .plugins import PluginNaming

from .generator import Generator



class PluginGenerator(Generator):
    """
    Generate a Djangospice plugin repository.

    The generator prepares plugin files as artifacts. Writing files
    and installing the generated package are handled separately.
    """

    generator_name = "plugin"
    description = "Create a Djangospice plugin."

    template_directory = "plugin"
    default_template = "plugin.json.tpl"

    PYTHON_VERSION = "3.12"

    def __init__(
        self,
        project_root=None,
        name=None,
        *,
        config: PluginConfig,
        force=False,
        dry_run=False,
        **options,
    ):
        if not isinstance(config, PluginConfig):
            raise TypeError("config must be an instance of PluginConfig.")

        super().__init__(
            project_root=project_root,
            name=None,
            force=force,
            dry_run=dry_run,
            **options,
        )

        self.config = config
        self.names = None
        self.layout = None

    def _resolve(self):
        self.names = PluginNaming.resolve(
            self.config.name,
            official=self.config.official,
        )

        self.config.pkg_name = self.names.pkg_name
        self.config.repo_name = self.names.repo_name

        self.layout = PluginLayoutResolver.resolve(
            project_root=self.project_root,
            output_dir=self.config.output_dir,
            names=self.names,
        )

    def context(self):
        context = super().context()

        if not self.names:
            return context

        package_directory = self.layout.package.relative_to(
            self.layout.repository
        ).as_posix()

        context.update({
            "plugin_name": self.config.name,
            "plugin_version": self.config.version,
            "plugin_description": self.config.description,
            "plugin_author": self.config.author,
            "plugin_author_email": self.config.author_email,
            "plugin_license": self.config.license,

            "module_name": self.names.module_name,
            "short_name": self.names.short_name,
            "package_name": self.names.pkg_name,
            "repository_name": self.names.repo_name,

            "plugin_class_name": self.names.class_name,
            "app_label": self.names.short_name,
            "verbose_name": self.config.verbose_name,

            "python_version": self.PYTHON_VERSION,
            "package_directory": package_directory,

            "official_json": json.dumps(self.config.official),
            "official_label": (
                "Yes" if self.config.official else "No"
            ),
        })

        return context

    def _prepare_package_file(self, filename, content):
        target = safe_path(
            self.project_root,
            self.layout.package / filename,
        )

        return self.prepare_artifact(target, content)

    def _prepare_repository_file(self, filename, content):
        target = safe_path(
            self.project_root,
            self.layout.repository / filename,
        )

        return self.prepare_artifact(target, content)

    def generate(self):
        self._resolve()

        if self.layout.repository.exists() and not self.force:
            raise FileExistsError(
                f"Plugin repository already exists: "
                f"{self.layout.repository}. "
                "Use --force to overwrite generated files."
            )

        package_files = {
            "__init__.py": self.render_template(
                "package/__init__.py.tpl"
            ),
            "apps.py": self.render_template(
                "package/apps.py.tpl"
            ),
            "templates/.gitkeep": "",
            "static/.gitkeep": "",
        }

        repository_files = {
            "plugin.json": self.render_template(
                "plugin.json.tpl"
            ),
            "pyproject.toml": self.render_template(
                "pyproject.toml.tpl"
            ),
            "README.md": self.render_template(
                "README.md.tpl"
            ),
        }

        targets = []

        for filename, content in package_files.items():
            targets.append(
                self._prepare_package_file(filename, content)
            )

        for filename, content in repository_files.items():
            targets.append(
                self._prepare_repository_file(filename, content)
            )

        return self.result(targets)
