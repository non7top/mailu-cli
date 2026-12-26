from __future__ import annotations

from typing import Annotated

import typer

from mailu_cli.commands._common import JsonOpt, build_dkim_app, run_api

app = typer.Typer(help="Manage alternative domains and their DKIM keys.")

ALT_LIST_COLS = [
    ("name", "Alternative"),
    ("domain", "Domain"),
]

dkim_app = build_dkim_app(
    target_name="alternative",
    list_fn=lambda c, n: c.list_alternative_dkim(n),
    create_fn=lambda c, n, alg: c.create_alternative_dkim(n, algorithm=alg),
    update_fn=lambda c, n, kid, act: c.update_alternative_dkim(n, kid, act),
    delete_fn=lambda c, n, kid: c.delete_alternative_dkim(n, kid),
)
app.add_typer(dkim_app, name="dkim")


@app.command("list")
def list_alternatives(ctx: typer.Context, as_json: JsonOpt = False) -> None:
    """List all alternative domains."""
    run_api(ctx, lambda c: c.list_alternatives(), as_json=as_json, columns=ALT_LIST_COLS)


@app.command("get")
def get_alternative(
    ctx: typer.Context,
    name: Annotated[str, typer.Argument(help="Alternative domain FQDN.")],
    as_json: JsonOpt = False,
) -> None:
    """Get details for an alternative domain."""
    run_api(ctx, lambda c: c.get_alternative(name), as_json=as_json)


@app.command("create")
def create_alternative(
    ctx: typer.Context,
    name: Annotated[str, typer.Argument(help="Alternative domain FQDN.")],
    domain: Annotated[str, typer.Argument(help="Target parent domain FQDN.")],
    as_json: JsonOpt = False,
) -> None:
    """Create an alternative domain."""
    run_api(ctx, lambda c: c.create_alternative(name, domain), as_json=as_json)


@app.command("delete")
def delete_alternative(
    ctx: typer.Context,
    name: Annotated[str, typer.Argument(help="Alternative domain FQDN.")],
    as_json: JsonOpt = False,
) -> None:
    """Delete an alternative domain."""
    run_api(ctx, lambda c: c.delete_alternative(name), as_json=as_json)
