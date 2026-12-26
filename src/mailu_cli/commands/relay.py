from __future__ import annotations

from typing import Annotated

import typer

from mailu_cli.commands._common import JsonOpt, compact_payload, run_api

app = typer.Typer(help="Manage Mailu relayed domains.")

RELAY_LIST_COLS = [
    ("name", "Relay Domain"),
    ("smtp", "SMTP Host"),
    ("comment", "Comment"),
]


@app.command("list")
def list_relays(ctx: typer.Context, as_json: JsonOpt = False) -> None:
    """List all relays."""
    run_api(ctx, lambda c: c.list_relays(), as_json=as_json, columns=RELAY_LIST_COLS)


@app.command("get")
def get_relay(
    ctx: typer.Context,
    name: Annotated[str, typer.Argument(help="Relayed domain FQDN.")],
    as_json: JsonOpt = False,
) -> None:
    """Get details for a relay."""
    run_api(ctx, lambda c: c.get_relay(name), as_json=as_json)


@app.command("create")
def create_relay(
    ctx: typer.Context,
    name: Annotated[str, typer.Argument(help="Relayed domain FQDN.")],
    smtp: Annotated[str | None, typer.Option("--smtp", help="Remote SMTP host.")] = None,
    comment: Annotated[str | None, typer.Option("--comment", help="Relay comment.")] = None,
    as_json: JsonOpt = False,
) -> None:
    """Create a relayed domain."""
    payload = compact_payload(name=name, smtp=smtp, comment=comment)
    run_api(ctx, lambda c: c.create_relay(payload), as_json=as_json)


@app.command("update")
def update_relay(
    ctx: typer.Context,
    name: Annotated[str, typer.Argument(help="Relayed domain FQDN.")],
    smtp: Annotated[str | None, typer.Option("--smtp", help="Remote SMTP host.")] = None,
    comment: Annotated[str | None, typer.Option("--comment", help="Relay comment.")] = None,
    as_json: JsonOpt = False,
) -> None:
    """Update a relayed domain."""
    payload = compact_payload(smtp=smtp, comment=comment)
    run_api(ctx, lambda c: c.update_relay(name, payload), as_json=as_json)


@app.command("delete")
def delete_relay(
    ctx: typer.Context,
    name: Annotated[str, typer.Argument(help="Relayed domain FQDN.")],
    as_json: JsonOpt = False,
) -> None:
    """Delete a relayed domain."""
    run_api(ctx, lambda c: c.delete_relay(name), as_json=as_json)
