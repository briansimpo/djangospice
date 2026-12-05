import shutil
import subprocess

from pathlib import Path

import click


def get_project_root():
    return Path.cwd()


def get_framework_bin():
    return Path(__file__).resolve().parents[1] / "bin"


@click.command("deploy")
@click.argument("args", nargs=-1, type=click.UNPROCESSED)
def deploy(args):
    """Deploy the current Django project."""

    project_root = get_project_root()
    project_bin = project_root / "bin"
    framework_bin = get_framework_bin()

    # Bootstrap project bin directory.
    if not project_bin.exists():
        click.echo("Initializing Djangospice deployment files...")

        shutil.copytree(
            framework_bin,
            project_bin,
        )

    deploy_script = project_bin / "deploy.sh"

    if not deploy_script.exists():
        raise click.ClickException(
            "Deployment script not found: bin/deploy.sh"
        )

    click.echo("Starting deployment...")

    try:
        subprocess.run(
            ["bash", str(deploy_script), *args],
            cwd=project_root,
            check=True,
        )
    except subprocess.CalledProcessError as exc:
        raise click.ClickException(
            f"Deployment failed with exit code {exc.returncode}."
        ) from exc


