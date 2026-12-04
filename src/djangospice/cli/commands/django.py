import click
import subprocess
import sys

from djangospice.cli.helpers import find_project_root


class Django(click.Group):
    """
    Click group that supports Django management command passthrough.

    Registered Djangospice commands take precedence. Unknown commands
    are forwarded directly to Django's manage.py.
    """

    def get_command(self, ctx, cmd_name):
        # Resolve native Djangospice commands first.
        command = super().get_command(ctx, cmd_name)

        if command is not None:
            return command

        # Forward unknown commands to Django.
        return click.Command(
            name=cmd_name,
            callback=self.execute_django_command,
            context_settings={
                "ignore_unknown_options": True,
                "allow_extra_args": True,
            },
            add_help_option=False,
        )

    @staticmethod
    @click.pass_context
    def execute_django_command(ctx):
        project_root = find_project_root()

        if project_root is None:
            raise click.ClickException(
                "No manage.py file found in this directory "
                "or any parent directories."
            )

        manage_path = project_root / "manage.py"

        if not manage_path.is_file():
            raise click.ClickException(
                f"Invalid manage.py path: {manage_path}"
            )

        command = [
            sys.executable,
            str(manage_path),
            ctx.info_name,
            *ctx.args,
        ]

        try:
            subprocess.run(
                command,
                cwd=project_root,
                check=True,
            )

        except subprocess.CalledProcessError as exc:
            raise click.exceptions.Exit(exc.returncode)
