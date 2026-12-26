from __future__ import annotations

from typing import Annotated

import typer

from mailu_cli.commands._common import JsonOpt, compact_payload, get_state, run_api

app = typer.Typer(help="Manage Mailu email aliases.")

ALIAS_LIST_COLS = [
    ("email", "Alias"),
    ("destination", "Destination"),
    ("wildcard", "Wildcard"),
    ("disabled", "Disabled"),
    ("comment", "Comment"),
]

me_app = typer.Typer(help="Manage anonymous aliases owned by the current user.")
app.add_typer(me_app, name="me")


@app.command("list")
def list_aliases(ctx: typer.Context, as_json: JsonOpt = False) -> None:
    """List all aliases."""
    run_api(ctx, lambda c: c.list_aliases(), as_json=as_json, columns=ALIAS_LIST_COLS)


@app.command("get")
def get_alias(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="Alias email address.")],
    as_json: JsonOpt = False,
) -> None:
    """Get details for an alias."""
    run_api(ctx, lambda c: c.get_alias(email), as_json=as_json)


@app.command("create")
def create_alias(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="Alias email address.")],
    destinations: Annotated[
        list[str], typer.Argument(help="Destination email address(es).")
    ],
    comment: Annotated[str | None, typer.Option("--comment", help="Alias comment.")] = None,
    wildcard: Annotated[
        bool | None,
        typer.Option("--wildcard/--no-wildcard", help="Enable SQL LIKE wildcard syntax."),
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Create a new alias."""
    payload = compact_payload(
        email=email,
        destination=destinations,
        comment=comment,
        wildcard=wildcard,
    )
    run_api(ctx, lambda c: c.create_alias(payload), as_json=as_json)


@app.command("update")
def update_alias(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="Alias email address.")],
    destinations: Annotated[
        list[str] | None,
        typer.Option("--destination", "-d", help="Destination email address (repeatable)."),
    ] = None,
    comment: Annotated[str | None, typer.Option("--comment", help="Alias comment.")] = None,
    wildcard: Annotated[
        bool | None,
        typer.Option("--wildcard/--no-wildcard", help="Enable SQL LIKE wildcard syntax."),
    ] = None,
    hostname: Annotated[
        str | None, typer.Option("--hostname", help="Optional website hostname.")
    ] = None,
    disabled: Annotated[
        bool | None, typer.Option("--disabled/--enabled", help="Disable or enable the alias.")
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Update an alias."""
    payload = compact_payload(
        destination=destinations,
        comment=comment,
        wildcard=wildcard,
        hostname=hostname,
        disabled=disabled,
    )
    run_api(ctx, lambda c: c.update_alias(email, payload), as_json=as_json)


@app.command("delete")
def delete_alias(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="Alias email address.")],
    as_json: JsonOpt = False,
) -> None:
    """Delete an alias."""
    run_api(ctx, lambda c: c.delete_alias(email), as_json=as_json)


@app.command("by-domain")
def list_aliases_by_domain(
    ctx: typer.Context,
    domain: Annotated[str, typer.Argument(help="Domain FQDN.")],
    as_json: JsonOpt = False,
) -> None:
    """List aliases for a specific domain."""
    run_api(
        ctx,
        lambda c: c.list_aliases_by_domain(domain),
        as_json=as_json,
        columns=ALIAS_LIST_COLS,
    )


@app.command("available-domains")
def available_domains(ctx: typer.Context, as_json: JsonOpt = False) -> None:
    """List all available domains for aliases."""
    run_api(ctx, lambda c: c.list_available_alias_domains(), as_json=as_json)


@app.command("random")
def create_random_alias(
    ctx: typer.Context,
    hostname: Annotated[
        str | None, typer.Option("--hostname", help="Website hostname prefix.")
    ] = None,
    note: Annotated[str | None, typer.Option("--note", help="Alias note/comment.")] = None,
    user_auth: Annotated[
        str | None,
        typer.Option(
            "--user-auth",
            help="User auth 'email:token' (overrides global --user-auth / MAILU_USER_AUTH).",
        ),
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Create a random anonymous alias via the SimpleLogin-compatible endpoint."""
    if user_auth is not None:
        get_state(ctx).settings.user_auth = user_auth
    run_api(
        ctx,
        lambda c: c.create_random_alias(hostname=hostname, note=note),
        as_json=as_json,
    )


@me_app.command("list")
def list_my_aliases(ctx: typer.Context, as_json: JsonOpt = False) -> None:
    """List anonymous aliases created by the current user."""
    run_api(ctx, lambda c: c.list_my_aliases(), as_json=as_json, columns=ALIAS_LIST_COLS)


@me_app.command("update")
def update_my_alias(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="Alias email address.")],
    destinations: Annotated[
        list[str] | None,
        typer.Option("--destination", "-d", help="Destination email address (repeatable)."),
    ] = None,
    comment: Annotated[str | None, typer.Option("--comment", help="Alias comment.")] = None,
    wildcard: Annotated[
        bool | None,
        typer.Option("--wildcard/--no-wildcard", help="Enable SQL LIKE wildcard syntax."),
    ] = None,
    hostname: Annotated[
        str | None, typer.Option("--hostname", help="Optional website hostname.")
    ] = None,
    disabled: Annotated[
        bool | None, typer.Option("--disabled/--enabled", help="Disable or enable the alias.")
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Update an anonymous alias owned by the current user."""
    payload = compact_payload(
        destination=destinations,
        comment=comment,
        wildcard=wildcard,
        hostname=hostname,
        disabled=disabled,
    )
    run_api(ctx, lambda c: c.update_my_alias(email, payload), as_json=as_json)


@me_app.command("delete")
def delete_my_alias(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="Alias email address.")],
    as_json: JsonOpt = False,
) -> None:
    """Delete an anonymous alias owned by the current user."""
    run_api(ctx, lambda c: c.delete_my_alias(email), as_json=as_json)
