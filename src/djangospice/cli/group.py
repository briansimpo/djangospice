
import click

from .system import system


class DjangoGroup(click.Group):
    """
    Click group that forwards unknown commands to Django.
    """

    def get_command(self, ctx, cmd_name):
        command = super().get_command(ctx, cmd_name)

        if command is not None:
            return command

        return click.Command(
            name=cmd_name,
            context_settings={
                "ignore_unknown_options": True,
                "allow_extra_args": True,
            },
            callback=system,
            add_help_option=False,
        )