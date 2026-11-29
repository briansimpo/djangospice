import click

from .commands.plugin import plugin
from .commands.django import Django


@click.group(cls=Django)
def cli():
    """
    Djangospice command-line interface.
    """

# Register native commands.
cli.add_command(plugin)

if __name__ == "__main__":
    cli()
