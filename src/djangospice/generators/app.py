
from pathlib import Path

from djangospice.core.formatting import safe_path

from .generator import Generator


class AppGenerator(Generator):
    """Generate the standard directory structure for a Djangospice application."""

    generator_name = "app"
    description = "Create a Djangospice application."

    template_directory = "app"
    default_template = "apps.py.tpl"
    apps_directory = "apps"

    def generate(self):
        """
        Prepare the application structure for generation.

        All files are staged as artifacts. No filesystem writes are
        performed here; the GeneratorManager handles committing them.
        """

        apps_root = safe_path(
            self.project_root,
            self.apps_directory,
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

        # Application-specific template namespace.
        template_root = (
            Path("templates") / self.file_name
        )

        schedule_template = (
            self.builtin_templates_path
            / "schedule"
            / "schedule.py.tpl"
        )

        files = {
            "__init__.py": "",
            "apps.py": self.render_template("apps.py.tpl"),
            "schedule.py": self.render_template(schedule_template),
            "api/__init__.py": "",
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
            "mails/__init__.py": "",
            # Templates.
            "templates/__init__.py": "",
            f"{template_root}/views/.gitkeep": "",
            f"{template_root}/widgets/.gitkeep": "",
            f"{template_root}/components/.gitkeep": "",
            f"{template_root}/mails/.gitkeep": "",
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

        # Prepare the application files and directories.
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
