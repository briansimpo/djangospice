"""Generator for scaffolding Djangospice applications."""

from .base import BaseGenerator
from .utils import safe_path


class PackageGenerator(BaseGenerator):
    """Generate the standard directory structure for a Djangospice application."""

    generator_name = "app"
    description = "Create a Djangospice application."

    template_directory = "app"
    default_template = "apps.py.tpl"

    def generate(self):
        """
        Prepare the application structure for generation.

        All files are staged as artifacts. No filesystem writes are
        performed here; the GeneratorManager handles committing them.
        """
        apps_root = safe_path(
            self.project_root,
            "apps",
        )

        app_path = safe_path(
            apps_root,
            self.file_name,
        )

        if app_path.exists() and not self.force:
            raise FileExistsError(
                f"Application already exists: {app_path}. "
                "Use --force to overwrite its generated files."
            )

        files = {
            "__init__.py": "",
            "apps.py": self.render_template("apps.py.tpl"),
            "models/__init__.py": "",
            "views/__init__.py": "",
            "forms/__init__.py": "",
            "tables/__init__.py": "",
            "filters/__init__.py": "",
            "widgets/__init__.py": "",
            "components/__init__.py": "",
            "events/__init__.py": "",
            "listeners/__init__.py": "",
            "jobs/__init__.py": "",
            "notifications/__init__.py": "",
            "scheduling/__init__.py": "",
            "mails/__init__.py": "",
        }

        targets = []

        # Ensure the apps package is initialized.
        apps_init = safe_path(
            apps_root,
            "__init__.py",
        )

        if not apps_init.exists():
            self.prepare_artifact(
                apps_init,
                "",
            )
            targets.append(apps_init)

        # Prepare the application files.
        for filename, content in files.items():
            target = safe_path(
                app_path,
                filename,
            )

            self.prepare_artifact(
                target,
                content,
            )

            targets.append(target)

        return self.result(targets)
