import platform
import click
from celery.app.utils import find_app


def run_worker(
    *,
    queue_name,
    app_path="bootstrap.celery",
    concurrency=4,
    loglevel="INFO",
    without_gossip=True,
    without_mingle=True,
    worker_name=None,
):
    """
    Start a Celery worker with platform-specific configuration.

    Windows uses the solo pool. Other platforms use the configured
    concurrency value and Celery's default pool.

    Args:
        queue_name: Queue consumed by the worker.
        app_path: Celery application import path.
        concurrency: Worker concurrency on non-Windows platforms.
        loglevel: Celery logging level.
        without_gossip: Disable worker gossip.
        without_mingle: Disable worker mingle.
        worker_name: Optional descriptive worker name.
    """
    try:
        celery_app = find_app(app_path)

        worker_options = {
            "queues": [queue_name],
            "loglevel": loglevel.upper(),
            "without_gossip": without_gossip,
            "without_mingle": without_mingle,
        }

        if platform.system() == "Windows":
            worker_options["pool"] = "solo"
        else:
            worker_options["concurrency"] = concurrency

        description = worker_name or "Djangospice worker"

        click.echo(
            f"Starting {description} for queue: {queue_name}"
        )
        click.echo(f"Celery application: {app_path}")

        celery_app.Worker(**worker_options).start()

    except KeyboardInterrupt:
        click.echo(f"\n{description} stopped.")

    except click.ClickException:
        raise

    except Exception as exc:
        raise click.ClickException(
            f"Unable to start {description.lower()}: {exc}"
        ) from exc
