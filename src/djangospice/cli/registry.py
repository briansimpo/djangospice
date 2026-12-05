import click

from .commands.app import run_app
from .commands.deploy import deploy
from .commands.dev import dev_serve
from .commands.django import Django
from .commands.make import make
from .commands.manage import manage_app
from .commands.plugin import plugin
from .commands.queue import queue_work
from .commands.schedule import schedule_work
from .commands.scheduler import scheduler_work
from .commands.task import task_work


@click.group(cls=Django)
def cli():
    """
    Djangospice command-line interface.
    """


manage_app(cli)

commands = [
    deploy,
    dev_serve,
    make,
    plugin,
    queue_work,
    schedule_work,
    scheduler_work,
    task_work,
    run_app,
]

for command in commands:
    cli.add_command(command)

