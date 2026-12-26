from __future__ import annotations

from typing import Annotated

import typer

from mailu_cli import __version__
from mailu_cli.commands import (
    alias,
    alternative,
    config_cmd,
    domain,
    passkey,
    relay,
    token,
    user,
)
from mailu_cli.commands._common import AppState, JsonOpt, run_api
from mailu_cli.config import ConfigError, resolve_settings
from mailu_cli.output import print_error

app = typer.Typer(
    name="mailu-cli",
    help="CLI for the Mailu REST API, ready for uvx.",
    no_args_is_help=True,
)

app.add_typer(domain.app, name="domain")
app.add_typer(alternative.app, name="alternative")
app.add_typer(user.app, name="user")
app.add_typer(alias.app, name="alias")
app.add_typer(relay.app, name="relay")
app.add_typer(token.app, name="token")
app.add_typer(passkey.app, name="passkey")
app.add_typer(config_cmd.app, name="config")


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"mailu-cli {__version__}")
        raise typer.Exit()


@app.callback()
def main_callback(
    ctx: typer.Context,
    url: Annotated[
        str | None,
        typer.Option(
            "--url",
            "-u",
            help="Mailu server or API URL (env: MAILU_URL).",
        ),
    ] = None,
    token_value: Annotated[
        str | None,
        typer.Option(
            "--token",
            "-t",
            help="Mailu admin API token (env: MAILU_TOKEN).",
        ),
    ] = None,
    user_auth: Annotated[
        str | None,
        typer.Option(
            "--user-auth",
            help="User auth 'email:token' for SimpleLogin endpoint (env: MAILU_USER_AUTH).",
        ),
    ] = None,
    profile: Annotated[
        str | None,
        typer.Option(
            "--profile",
            "-p",
            help="Config profile name (env: MAILU_PROFILE).",
        ),
    ] = None,
    insecure: Annotated[
        bool | None,
        typer.Option(
            "--insecure/--verify-tls",
            "-k",
            help="Disable TLS certificate verification (env: MAILU_INSECURE).",
        ),
    ] = None,
    cacert: Annotated[
        str | None,
        typer.Option(
            "--cacert",
            help="Path to custom CA bundle (env: MAILU_CACERT).",
        ),
    ] = None,
    timeout: Annotated[
        float | None,
        typer.Option(
            "--timeout",
            help="HTTP request timeout in seconds (env: MAILU_TIMEOUT).",
        ),
    ] = None,
    as_json: JsonOpt = False,
    _version: Annotated[
        bool,
        typer.Option(
            "--version",
            "-V",
            callback=_version_callback,
            is_eager=True,
            help="Show version and exit.",
        ),
    ] = False,
) -> None:
    """Configure global connection options for Mailu API requests."""
    try:
        settings = resolve_settings(
            url=url,
            token=token_value,
            user_auth=user_auth,
            insecure=insecure,
            cacert=cacert,
            timeout=timeout,
            profile=profile,
        )
    except ConfigError as exc:
        print_error(str(exc))
        raise typer.Exit(code=2) from exc
    ctx.obj = AppState(settings=settings, as_json=as_json)


@app.command("swagger")
def swagger(ctx: typer.Context) -> None:
    """Fetch the raw OpenAPI/Swagger JSON specification from the Mailu server."""
    run_api(ctx, lambda c: c.get_swagger(), as_json=True)


def main() -> None:
    """CLI entrypoint."""
    app()
