import click

from .workers import run_worker


@click.command("schedule:work")
@click.option(
    "--queue",
    "queue_name",
    default="djangospice_schedule",
    show_default=True,
    help="Name of the scheduling queue to consume.",
)
@click.option(
    "--concurrency",
    type=click.IntRange(min=1),
    default=4,
    show_default=True,
    help="Number of worker processes on Linux.",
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
@click.option(
    "--app",
    "app_path",
    default="bootstrap.celery",
    show_default=True,
    help="Celery application import path.",
)
def schedule_work(queue_name, concurrency, loglevel, app_path):
    """Start the Djangospice scheduling worker."""
    run_worker(
        queue_name=queue_name,
        app_path=app_path,
        concurrency=concurrency,
        loglevel=loglevel,
        worker_name="Djangospice scheduler worker",
    )
