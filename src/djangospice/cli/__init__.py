import click

from .commands.django import Django
from .commands.plugin import plugin
from .commands.make import make
from .commands.queue import queue_work
from .commands.schedule import schedule_work
from .commands.scheduler import scheduler_work
from .commands.task import task_work
from .commands.server import app_serve 

@click.group(cls=Django)
def cli():
    """
    Djangospice command-line interface.
    """

# Register native commands.
cli.add_command(plugin)
cli.add_command(make)
cli.add_command(queue_work)
cli.add_command(schedule_work)
cli.add_command(scheduler_work)
cli.add_command(task_work)
cli.add_command(app_serve)

if __name__ == "__main__":
    cli()

