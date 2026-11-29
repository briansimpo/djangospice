
import click
import subprocess
import sys

from .helpers import find_project_root


@click.pass_context
def system(ctx):
    """Execute Django management commands."""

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

    except FileNotFoundError:
        raise click.ClickException(
            f"Python executable not found: {sys.executable}"
        )
