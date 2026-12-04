import click

from .commands.plugin import plugin
from .commands.django import Django
from .commands.make import make


@click.group(cls=Django)
def cli():
    """
    Djangospice command-line interface.
    """

# Register native commands.
cli.add_command(plugin)
cli.add_command(make)

if __name__ == "__main__":
    cli()

