import click

from .plugin import plugin
from .group import DjangoGroup


@click.group(cls=DjangoGroup)
def cli():
    """
    Djangospice command-line interface.
    """

# Register native commands.
cli.add_command(plugin)

if __name__ == "__main__":
    cli()
