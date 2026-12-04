import tempfile
import zipfile
import click

from pathlib import Path

from djangospice.plugins import plugin_installer
from djangospice.plugins.generator import PluginGenerator, PluginConfig
from djangospice.cli.exceptions import WizardExit, WizardRestart
from djangospice.cli.prompts import ask, choose
from djangospice.cli.validate import validate_email, validate_name, validate_version


@click.group("plugin")
def plugin():
    """
    Manage Djangospice plugins.
    """


@plugin.command("create")
@click.argument("name", required=False)
@click.argument("path", required=False)
@click.option("--official", is_flag=True, help="Mark this as an official plugin.")
@click.option(
    "--editable/--no-editable",
    default=None,
    help="Editable mode (default: ask).",
)
def create(name, path, official, editable):
    """
    Create a new Djangospice plugin.
    """
    while True:
        try:
            click.secho(
                "\nDjangospice Plugin Generator",
                fg="cyan",
                bold=True,
            )
            click.echo(
                "Type 'exit' at any prompt to cancel "
                "or 'restart' to start over.\n"
            )

            if not name:
                name = ask("1 Enter plugin name", validator=validate_name)

            if not path:
                path = ask("2 Enter output path", default="packages")

            path = Path(path)

            version = ask(
                "3 Enter version",
                default="0.1.0",
                validator=validate_version,
            )

            author = ask(
                "4 Enter author name",
                default="djangospice Team",
            )

            author_email = ask(
                "5 Enter author email",
                default="dev@djangospice.com",
                validator=validate_email,
            )

            licenses = [
                "MIT",
                "Apache-2.0",
                "GPL-3.0",
                "BSD-3-Clause",
                "Proprietary",
                "Other",
            ]

            license_name = choose("6 Choose license", licenses, 1)

            if editable is None:
                editable = click.confirm(
                    "7 Do you want the plugin in editable mode?",
                    default=True,
                )

            if not official:
                official = click.confirm(
                    "8 Is this an official plugin?",
                    default=False,
                )

            config = PluginConfig(
                name=name,
                version=version,
                author=author,
                author_email=author_email,
                license=license_name,
                official=official,
                editable=editable,
                output_dir=path,
            )

            click.secho("\nPlugin Summary", fg="yellow", bold=True)

            for field, value in config.__dict__.items():
                click.echo(f"   {field.capitalize()}: {value}")

            if not click.confirm(
                "\nConfirm and generate plugin?",
                default=True,
            ):
                click.secho("Plugin generation cancelled.", fg="red")
                return

            stubs_dir = Path(__file__).parent / "stubs" / "plugin"

            generator = PluginGenerator(config, stubs_dir)

            click.echo(
                f"Generating plugin '{config.name}' "
                f"(v{config.version})..."
            )

            generator.generate()

            click.secho(
                "Plugin created successfully!",
                fg="green",
                bold=True,
            )
            return

        except WizardRestart:
            click.secho("\nRestarting wizard...\n", fg="yellow")
            name = None
            path = None
            continue

        except WizardExit:
            click.secho("Wizard cancelled. Goodbye!", fg="red")
            return

        except Exception as exc:
            raise click.ClickException(
                f"An unexpected error occurred: {exc}"
            )


@plugin.command("install")
@click.argument("source", required=True)
@click.argument("name", required=False)
def install(source, name):
    """
    Install a plugin from PyPI, Git, or a URL.
    """
    try:
        plugin_installer.install(source, name)
    except Exception as exc:
        raise click.ClickException(
            f"Plugin installation failed: {exc}"
        )


@plugin.command("remove")
@click.argument("name", required=True)
def remove(name):
    """
    Remove an installed plugin.
    """
    try:
        if plugin_installer.uninstall(name):
            click.echo(f"Removed {name}")
    except Exception as exc:
        raise click.ClickException(
            f"Plugin removal failed: {exc}"
        )


@plugin.command("upgrade")
@click.argument("name", required=False)
@click.option(
    "--all",
    "all_",
    is_flag=True,
    help="Upgrade all pinned plugins.",
)
def upgrade(name, all_):
    """
    Upgrade one or all installed plugins.
    """
    try:
        if all_:
            plugin_installer.upgrade_all()
        elif name:
            plugin_installer.upgrade(name)
        else:
            raise click.ClickException(
                "Provide a plugin name or use --all."
            )

    except click.ClickException:
        raise

    except Exception as exc:
        raise click.ClickException(
            f"Plugin upgrade failed: {exc}"
        )


@plugin.command("publish")
@click.argument("path", type=click.Path(exists=True, file_okay=False))
def publish(path):
    """
    Package a plugin for marketplace publishing.
    """
    plugin_path = Path(path)

    try:
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = Path(tmp) / f"{plugin_path.name}.zip"

            with zipfile.ZipFile(
                zip_path,
                "w",
                zipfile.ZIP_DEFLATED,
            ) as archive:

                for file in plugin_path.rglob("*"):
                    if file.is_file():
                        archive.write(
                            file,
                            file.relative_to(plugin_path),
                        )

            click.echo(
                f"Plugin packaged successfully: {zip_path}"
            )

            click.echo(
                "Marketplace upload is not yet implemented."
            )

    except Exception as exc:
        raise click.ClickException(
            f"Plugin packaging failed: {exc}"
        )


@plugin.command("check")
def check():
    """
    Validate installed plugins against plugins.lock.
    """
    try:
        errors, warnings = plugin_installer.check_plugins()

        if not errors and not warnings:
            click.secho(
                "Djangospice Doctor: environment matches plugins.lock",
                fg="green",
            )
            return

        if errors:
            click.secho("\nErrors:", fg="red", bold=True)

            for error in errors:
                click.echo(f"  - {error}")

        if warnings:
            click.secho("\nWarnings:", fg="yellow", bold=True)

            for warning in warnings:
                click.echo(f"  - {warning}")

        raise click.ClickException(
            "Djangospice Doctor found issues."
        )

    except click.ClickException:
        raise

    except Exception as exc:
        raise click.ClickException(
            f"Plugin validation failed: {exc}"
        )
