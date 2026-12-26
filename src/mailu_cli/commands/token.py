from __future__ import annotations

from typing import Annotated

import typer

from mailu_cli.commands._common import JsonOpt, compact_payload, run_api
from mailu_cli.output import print_error

app = typer.Typer(help="Manage Mailu user authentication tokens.")

TOKEN_LIST_COLS = [
    ("id", "ID"),
    ("email", "Email"),
    ("comment", "Comment"),
    ("AuthorizedIP", "Authorized IP"),
    ("Created", "Created"),
    ("Last edit", "Last Edit"),
]

user_app = typer.Typer(help="Manage authentication tokens scoped to a user.")
app.add_typer(user_app, name="user")


@app.command("list")
def list_tokens(ctx: typer.Context, as_json: JsonOpt = False) -> None:
    """List all authentication tokens."""
    run_api(ctx, lambda c: c.list_tokens(), as_json=as_json, columns=TOKEN_LIST_COLS)


@app.command("get")
def get_token(
    ctx: typer.Context,
    token_id: Annotated[str, typer.Argument(help="Token ID.")],
    as_json: JsonOpt = False,
) -> None:
    """Get details for a token."""
    run_api(ctx, lambda c: c.get_token(token_id), as_json=as_json)


@app.command("create")
def create_token(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="User email address.")],
    comment: Annotated[str | None, typer.Option("--comment", help="Token description.")] = None,
    authorized_ip: Annotated[
        list[str] | None,
        typer.Option("--authorized-ip", help="Allowed IP or CIDR (repeatable)."),
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Create a new authentication token for a user."""
    payload = compact_payload(
        email=email,
        comment=comment,
        AuthorizedIP=authorized_ip,
    )
    run_api(ctx, lambda c: c.create_token(payload), as_json=as_json)


@app.command("update")
def update_token(
    ctx: typer.Context,
    token_id: Annotated[str, typer.Argument(help="Token ID.")],
    comment: Annotated[str | None, typer.Option("--comment", help="Token description.")] = None,
    authorized_ip: Annotated[
        list[str] | None,
        typer.Option("--authorized-ip", help="Allowed IP or CIDR (repeatable)."),
    ] = None,
    clear_authorized_ip: Annotated[
        bool,
        typer.Option("--clear-authorized-ip", help="Clear authorized IP restrictions."),
    ] = False,
    as_json: JsonOpt = False,
) -> None:
    """Update a token's comment or authorized IPs."""
    if authorized_ip and clear_authorized_ip:
        print_error("Specify either --authorized-ip or --clear-authorized-ip.")
        raise typer.Exit(code=2)
    ips = [] if clear_authorized_ip else authorized_ip
    payload = compact_payload(comment=comment, AuthorizedIP=ips)
    run_api(ctx, lambda c: c.update_token(token_id, payload), as_json=as_json)


@app.command("delete")
def delete_token(
    ctx: typer.Context,
    token_id: Annotated[str, typer.Argument(help="Token ID.")],
    as_json: JsonOpt = False,
) -> None:
    """Delete an authentication token."""
    run_api(ctx, lambda c: c.delete_token(token_id), as_json=as_json)


@user_app.command("list")
def list_user_tokens(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="User email address.")],
    as_json: JsonOpt = False,
) -> None:
    """List all tokens belonging to a user."""
    run_api(
        ctx,
        lambda c: c.list_user_tokens(email),
        as_json=as_json,
        columns=TOKEN_LIST_COLS,
    )


@user_app.command("create")
def create_user_token(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="User email address.")],
    comment: Annotated[str | None, typer.Option("--comment", help="Token description.")] = None,
    authorized_ip: Annotated[
        list[str] | None,
        typer.Option("--authorized-ip", help="Allowed IP or CIDR (repeatable)."),
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Create a token for a specific user via the user-scoped endpoint."""
    payload = compact_payload(comment=comment, AuthorizedIP=authorized_ip)
    run_api(ctx, lambda c: c.create_user_token(email, payload), as_json=as_json)
