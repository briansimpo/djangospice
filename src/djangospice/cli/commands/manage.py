
import subprocess
from pathlib import Path

import click


SERVICES = (
    "app",
    "queue",
    "schedule",
    "scheduler",
    "task",
)

COMMANDS = {
    "start": "Start application services.",
    "stop": "Stop application services.",
    "restart": "Restart application services.",
    "status": "Display the status of application services.",
    "reload": "Reload application service configurations.",
}


def get_app_directory():
    """Locate the Djangospice application directory."""

    for directory in (Path.cwd(), *Path.cwd().parents):
        manager = directory / "bin" / "manage.sh"

        if manager.is_file():
            return directory

    raise click.ClickException(
        "Unable to locate Djangospice application directory."
    )


def manage_service(action, service="all"):
    """Execute the application service manager."""

    app_dir = get_app_directory()
    manager = app_dir / "bin" / "manage.sh"

    command = ["bash", str(manager), action]

    if action != "reload":
        command.append(service)

    result = subprocess.run(
        command,
        cwd=app_dir,
        check=False,
    )

    if result.returncode != 0:
        raise click.exceptions.Exit(result.returncode)


def manage_app(cli):
    """Register application service management commands."""

    def create_command(action):
        @click.command(
            name=f"app:{action}",
            help=COMMANDS[action],
        )
        @click.argument(
            "service",
            required=False,
            type=click.Choice(SERVICES, case_sensitive=False),
        )
        def command(service=None):
            manage_service(action, service or "all")

        return command

    for action in COMMANDS:
        cli.add_command(create_command(action))
