import click

from djangospice.cli.asgi import get_asgi_application


@click.command("dev:serve")
@click.option(
    "--host",
    default="127.0.0.1",
    show_default=True,
    help="Host address.",
)
@click.option(
    "--port",
    type=click.IntRange(min=1, max=65535),
    default=8000,
    show_default=True,
    help="Port number.",
)
@click.option(
    "--workers",
    type=click.IntRange(min=1),
    default=1,
    show_default=True,
    help="Number of worker processes.",
)
@click.option(
    "--reload",
    is_flag=True,
    help="Enable automatic reloading.",
)
@click.option(
    "--log-level",
    type=click.Choice(
        ["critical", "error", "warning", "info", "debug", "trace"],
        case_sensitive=False,
    ),
    default="info",
    show_default=True,
    help="Logging level.",
)
@click.option(
    "--access-log",
    is_flag=True,
    help="Enable HTTP access logging.",
)
@click.option(
    "--proxy-headers",
    is_flag=True,
    help="Trust proxy headers.",
)
@click.option(
    "--forwarded-allow-ips",
    default="127.0.0.1",
    show_default=True,
    help="Trusted proxy IP addresses.",
)
def dev_serve(
    host,
    port,
    workers,
    reload,
    log_level,
    access_log,
    proxy_headers,
    forwarded_allow_ips,
):
    """Start the Djangospice ASGI development server."""

    try:
        import uvicorn
    except ImportError as exc:
        raise click.ClickException(
            'Uvicorn is required. Install it with: pip install "uvicorn[standard]"'
        ) from exc

    if reload and workers > 1:
        raise click.ClickException(
            "--reload cannot be used with multiple workers."
        )

    try:
        application = get_asgi_application()
    except Exception as exc:
        raise click.ClickException(str(exc)) from exc

    click.echo(
        f"Starting Djangospice development server at "
        f"http://{host}:{port}"
    )

    uvicorn.run(
        application,
        host=host,
        port=port,
        workers=workers,
        reload=reload,
        log_level=log_level.lower(),
        access_log=access_log,
        proxy_headers=proxy_headers,
        forwarded_allow_ips=forwarded_allow_ips,
    )
