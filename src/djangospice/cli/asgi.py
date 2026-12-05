import os
import re
import sys

from pathlib import Path

import click


def configure_django_settings():
    """Discover the Django project and configure its Python environment."""

    for directory in (Path.cwd(), *Path.cwd().parents):
        manage_py = directory / "manage.py"

        if not manage_py.is_file():
            continue

        # Add project root to Python import path.
        project_root = str(directory)

        if project_root not in sys.path:
            sys.path.insert(0, project_root)

        # Respect an explicitly configured settings module.
        if os.environ.get("DJANGO_SETTINGS_MODULE"):
            return os.environ["DJANGO_SETTINGS_MODULE"]

        # Discover settings module from manage.py.
        content = manage_py.read_text(encoding="utf-8")

        match = re.search(
            r"""DJANGO_SETTINGS_MODULE['"]\s*,\s*['"]([^'"]+)['"]""",
            content,
        )

        if match:
            settings_module = match.group(1)

            os.environ.setdefault(
                "DJANGO_SETTINGS_MODULE",
                settings_module,
            )

            return settings_module

        raise click.ClickException(
            "Unable to determine DJANGO_SETTINGS_MODULE from manage.py."
        )

    raise click.ClickException(
        "Unable to locate Django project. "
        "Run this command inside a Django project."
    )



def get_asgi_application():
    settings_module = configure_django_settings()

    import django
    django.setup()

    from django.conf import settings

    application = getattr(settings, "ASGI_APPLICATION", None)

    if application:
        if ":" in application:
            return application

        module, attribute = application.rsplit(".", 1)
        return f"{module}:{attribute}"

    parts = settings_module.split(".")

    if "settings" in parts:
        project_module = ".".join(
            parts[:parts.index("settings")]
        )
    elif len(parts) > 1:
        project_module = ".".join(parts[:-1])
    else:
        project_module = parts[0]

    return f"{project_module}.asgi:application"