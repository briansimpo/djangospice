import importlib.util
import os
import shutil
from pathlib import Path

import click


@click.command("app:serve")
@click.option(
    "--bind",
    default=lambda: os.getenv("GUNICORN_BIND", "127.0.0.1:8000"),
    show_default="127.0.0.1:8000",
    help="Address and port on which the application server listens.",
)
@click.option(
    "--workers",
    type=click.IntRange(min=1),
    default=lambda: int(os.getenv("GUNICORN_WORKERS", "4")),
    show_default="4",
    help="Number of Gunicorn worker processes.",
)
@click.option(
    "--timeout",
    type=click.IntRange(min=1),
    default=lambda: int(os.getenv("GUNICORN_TIMEOUT", "300")),
    show_default="300",
    help="Worker timeout in seconds.",
)
@click.option(
    "--graceful-timeout",
    type=click.IntRange(min=1),
    default=lambda: int(os.getenv("GUNICORN_GRACEFUL_TIMEOUT", "30")),
    show_default="30",
    help="Graceful worker shutdown timeout in seconds.",
)
@click.option(
    "--keep-alive",
    type=click.IntRange(min=0),
    default=lambda: int(os.getenv("GUNICORN_KEEPALIVE", "5")),
    show_default="5",
    help="Keep-alive timeout in seconds.",
)
@click.option(
    "--log-level",
    type=click.Choice(
        ["debug", "info", "warning", "error", "critical"],
        case_sensitive=False,
    ),
    default=lambda: os.getenv("GUNICORN_LOG_LEVEL", "info").lower(),
    show_default="info",
    help="Gunicorn logging level.",
)
@click.option(
    "--asgi-app",
    "application",
    default="bootstrap.asgi:application",
    show_default=True,
    help="Django ASGI application import path.",
)
@click.option(
    "--chdir",
    "working_directory",
    type=click.Path(
        exists=True,
        file_okay=False,
        dir_okay=True,
        path_type=Path,
    ),
    default=".",
    show_default=".",
    help="Directory to change into before starting Gunicorn.",
)
def app_serve(
    bind,
    workers,
    timeout,
    graceful_timeout,
    keep_alive,
    log_level,
    application,
    working_directory,
):
    """Start the Djangospice ASGI application server."""

    # Resolve the project directory.
    project_root = working_directory.resolve()

    # Validate Gunicorn executable.
    gunicorn = shutil.which("gunicorn")

    if not gunicorn:
        raise click.ClickException(
            "Gunicorn is not installed or is not available in PATH."
        )

    # Validate Uvicorn Worker dependency.
    try:
        worker_spec = importlib.util.find_spec("uvicorn_worker")
    except (ImportError, ValueError):
        worker_spec = None

    if worker_spec is None:
        raise click.ClickException(
            "uvicorn-worker is not installed. "
            "Install it using: pip install uvicorn-worker"
        )

    # Validate Django settings.
    if not os.environ.get("DJANGO_SETTINGS_MODULE"):
        raise click.ClickException(
            "DJANGO_SETTINGS_MODULE is not configured."
        )

    # Build Gunicorn arguments.
    command = [
        gunicorn,
        application,
        "--chdir",
        str(project_root),
        "--bind",
        bind,
        "--worker-class",
        "uvicorn_worker.UvicornWorker",
        "--workers",
        str(workers),
        "--timeout",
        str(timeout),
        "--graceful-timeout",
        str(graceful_timeout),
        "--keep-alive",
        str(keep_alive),
        "--log-level",
        log_level.lower(),
        "--access-logfile",
        "-",
        "--error-logfile",
        "-",
    ]

    click.echo("Starting Djangospice Application...")
    click.echo(f"Project: {project_root}")
    click.echo(f"ASGI application: {application}")
    click.echo(f"Bind: {bind}")
    click.echo(f"Workers: {workers}")
    click.echo("Worker class: UvicornWorker")

    # Replace this process with Gunicorn.
    os.execvp(gunicorn, command)
