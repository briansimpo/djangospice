
import click
import traceback

from djangospice.generators.manager import GeneratorManager
from djangospice.generators.registry import registry
from djangospice.generators.conf import MODEL_GENERATORS, TEMPLATE_GENERATORS



@click.command()
@click.argument("generator", required=False)
@click.argument("name", required=False)
@click.option("--app", "app_name", help="Target application.")
@click.option(
    "--path",
    type=click.Path(file_okay=False),
    help="Custom output directory.",
)
@click.option("--force", is_flag=True, help="Overwrite existing files.")
@click.option(
    "--dry-run",
    is_flag=True,
    help="Preview generated files without writing.",
)
@click.option("--namespace", help="Optional namespace.")
@click.option(
    "--source-template",
    type=click.Path(exists=True, dir_okay=False),
    help="Custom source scaffold template file.",
)
@click.option(
    "--template",
    "generate_template",
    is_flag=True,
    help="Generate only the companion template.",
)
@click.option(
    "--with-template",
    is_flag=True,
    help="Generate the artifact and its companion template.",
)
@click.option(
    "--template-path",
    type=click.Path(file_okay=False),
    help="Output directory for the companion template.",
)
@click.option(
    "--listener",
    "listener_name",
    help="Also generate a listener for this event.",
)
@click.option(
    "--event",
    "event_name",
    help="Also generate the associated event for this listener.",
)
@click.option(
    "--model",
    help="Model associated with the generated form, table or filter.",
)
@click.option(
    "--list",
    "list_generators",
    is_flag=True,
    help="List available generators.",
)
def make(
    generator,
    name,
    app_name,
    path,
    force,
    dry_run,
    namespace,
    source_template,
    generate_template,
    with_template,
    template_path,
    listener_name,
    event_name,
    model,
    list_generators,
):
    """Generate Djangospice application components."""

    if list_generators:
        click.echo("Available generators:")

        generators = registry.all()

        for generator_name, generator_class in sorted(generators.items()):
            description = (
                generator_class.description or "No description"
            )

            click.echo(f"  {generator_name:<16} {description}")

        return

    if not generator or not name:
        raise click.UsageError(
            "Provide a generator and name. "
            "Example: djangospice make widget StudentProfile"
        )

    generator = generator.lower()

    # Template generation validation.
    if generate_template and with_template:
        raise click.UsageError(
            "Use either --template or --with-template, not both."
        )

    if (
        generate_template or with_template or template_path
    ) and generator not in TEMPLATE_GENERATORS:
        raise click.UsageError(
            "Template generation is supported by views, widgets, "
            "components and mailables."
        )

    # Model binding validation.
    if model and generator not in MODEL_GENERATORS:
        raise click.UsageError(
            "--model can only be used with form, table and filter generators."
        )

    if generator in MODEL_GENERATORS and not model:
        raise click.UsageError(
            f"The {generator} generator requires --model. "
            f"Example: djangospice make {generator} My{generator.title()} "
            "--app myapp --model MyModel"
        )

    # Event and listener generation validation.
    if listener_name and generator != "event":
        raise click.UsageError(
            "--listener can only be used with the event generator."
        )

    if event_name and generator != "listener":
        raise click.UsageError(
            "--event can only be used with the listener generator."
        )

    if listener_name and event_name:
        raise click.UsageError(
            "Use either --listener or --event, not both."
        )

    manager = GeneratorManager()

    try:
        result = manager.generate(
            generator,
            name,
            app=app_name,
            path=path,
            force=force,
            dry_run=dry_run,
            namespace=namespace,
            template=source_template,
            generate_template=generate_template,
            with_template=with_template,
            template_path=template_path,
            listener=listener_name,
            event=event_name,
            model=model,
        )

    except Exception:
        traceback.print_exc()

        raise click.ClickException(
            "Generator execution failed. See traceback above."
        )

    if dry_run:
        click.echo("Files that would be generated:")

    for file_path in result.get("files", []):
        click.echo(f"  {file_path}")

    if not dry_run:
        click.secho("Generation completed.", fg="green")
