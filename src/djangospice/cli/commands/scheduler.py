import click

from celery.app.utils import find_app
from celery.apps.beat import Beat


@click.command("scheduler:work")
@click.option(
    "--app",
    "app_path",
    default="bootstrap.celery",
    show_default=True,
    help="Celery application import path.",
)
@click.option(
    "--loglevel",
    default="INFO",
    show_default=True,
    type=click.Choice(
        ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        case_sensitive=False,
    ),
)
def scheduler_work(app_path, loglevel):
    """Start the Djangospice scheduling service."""

    try:
        celery_app = find_app(app_path)

        click.echo("Starting Djangospice scheduler service.")
        click.echo(f"Celery application: {app_path}")

        Beat(
            app=celery_app,
            loglevel=loglevel.upper(),
        ).run()

    except KeyboardInterrupt:
        click.echo("\nDjangospice scheduler stopped.")

    except Exception as exc:
        raise click.ClickException(
            f"Unable to start Djangospice scheduler: {exc}"
        ) from exc