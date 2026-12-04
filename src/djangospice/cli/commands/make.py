
import click

from djangospice.generators import GeneratorManager


@click.command("make")
@click.argument("parts", nargs=-1)
@click.option(
    "--app",
    "app_name",
    help="Target Django application.",
)
@click.option(
    "--path",
    "output_path",
    type=click.Path(file_okay=False),
    help="Custom output directory relative to the project root.",
)
@click.option(
    "--force",
    is_flag=True,
    help="Overwrite existing generated files.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Preview generation without writing files.",
)
@click.option(
    "--namespace",
    help="Namespace to use in generated code.",
)
@click.option(
    "--template",
    help="Select a generator template.",
)
@click.option(
    "--list",
    "list_generators",
    is_flag=True,
    help="List available generators.",
)
def make(
    parts,
    app_name,
    output_path,
    force,
    dry_run,
    namespace,
    template,
    list_generators,
):
    """Generate Djangospice application artifacts."""

    manager = GeneratorManager()

    if list_generators:
        generators = manager.available()

        if not generators:
            click.echo("No generators registered yet.")
            return

        click.echo("Available generators:")

        for name, generator in sorted(generators.items()):
            description = generator.description or "No description"
            click.echo(f"  {name:<16} {description}")

        return

    if len(parts) != 2:
        raise click.UsageError(
            "Expected a generator and a name.\n"
            "Example: djangospice make widget StudentProfile"
        )

    component, name = parts

    try:
        result = manager.make(
            component=component,
            name=name,
            app=app_name,
            path=output_path,
            force=force,
            dry_run=dry_run,
            namespace=namespace,
            template=template,
        )

    except (LookupError, ValueError, FileExistsError, FileNotFoundError) as exc:
        raise click.ClickException(str(exc)) from exc

    if isinstance(result, dict):
        files = result.get("files", [])

        if dry_run:
            click.echo("Generation preview:")

        for file_path in files:
            click.echo(f"  {file_path}")

        if not files:
            click.echo("Generation completed.")

    else:
        click.echo(str(result))
