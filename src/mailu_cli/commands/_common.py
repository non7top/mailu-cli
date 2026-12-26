from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Annotated, Any

import httpx
import typer

from mailu_cli.client import MailuApiError, MailuClient
from mailu_cli.config import ConfigError, Settings
from mailu_cli.output import print_error, print_output

JsonOpt = Annotated[
    bool,
    typer.Option("--json", "-j", help="Output raw JSON."),
]


class DkimAlgorithm(StrEnum):
    RSA = "rsa"
    ED25519 = "ed25519"


@dataclass(slots=True)
class AppState:
    settings: Settings
    as_json: bool = False
    transport: httpx.BaseTransport | None = None


def get_state(ctx: typer.Context) -> AppState:
    state = ctx.obj
    if not isinstance(state, AppState):
        raise ConfigError("CLI context is not initialized.")
    return state


def make_client(ctx: typer.Context) -> MailuClient:
    state = get_state(ctx)
    if not state.settings.url:
        raise ConfigError(
            "Missing Mailu URL. Provide --url, set MAILU_URL, or run 'mailu-cli config set'."
        )
    return MailuClient(
        state.settings.url,
        token=state.settings.token,
        user_auth=state.settings.user_auth,
        verify=state.settings.verify,
        timeout=state.settings.timeout,
        transport=state.transport,
    )


def run_api(
    ctx: typer.Context,
    fn: Callable[[MailuClient], Any],
    *,
    as_json: bool = False,
    columns: list[tuple[str, str]] | None = None,
    title: str | None = None,
) -> None:
    try:
        state = get_state(ctx)
        use_json = as_json or state.as_json
        with make_client(ctx) as client:
            result = fn(client)
        print_output(result, as_json=use_json, columns=columns, title=title)
    except ConfigError as exc:
        print_error(str(exc))
        raise typer.Exit(code=2) from exc
    except MailuApiError as exc:
        prefix = f"[{exc.status_code}] " if exc.status_code else ""
        print_error(f"{prefix}{exc.message}")
        raise typer.Exit(code=1) from exc


def compact_payload(**kwargs: Any) -> dict[str, Any]:
    return {k: v for k, v in kwargs.items() if v is not None}


def build_dkim_app(
    *,
    target_name: str,
    list_fn: Callable[[MailuClient, str], Any],
    create_fn: Callable[[MailuClient, str, str], Any],
    update_fn: Callable[[MailuClient, str, int, bool], Any],
    delete_fn: Callable[[MailuClient, str, int], Any],
) -> typer.Typer:
    """Create a Typer sub-app for DKIM operations shared by domains and alternatives."""
    dkim_app = typer.Typer(help=f"Manage DKIM keys for a {target_name}.")
    dkim_cols = [
        ("id", "ID"),
        ("selector", "Selector"),
        ("algorithm", "Algorithm"),
        ("active", "Active"),
        ("retired", "Retired"),
        ("dns_record", "DNS Record"),
    ]

    @dkim_app.command("list")
    def list_keys(
        ctx: typer.Context,
        name: Annotated[str, typer.Argument(help="Domain or alternative FQDN.")],
        as_json: JsonOpt = False,
    ) -> None:
        """List DKIM keys."""
        run_api(
            ctx,
            lambda c: list_fn(c, name),
            as_json=as_json,
            columns=dkim_cols,
        )

    @dkim_app.command("create")
    def create_key(
        ctx: typer.Context,
        name: Annotated[str, typer.Argument(help="Domain or alternative FQDN.")],
        algorithm: Annotated[
            DkimAlgorithm,
            typer.Option("--algorithm", "-a", help="Key algorithm."),
        ] = DkimAlgorithm.RSA,
        as_json: JsonOpt = False,
    ) -> None:
        """Generate a new staged DKIM key."""
        run_api(
            ctx,
            lambda c: create_fn(c, name, algorithm.value),
            as_json=as_json,
        )

    @dkim_app.command("update")
    def update_key(
        ctx: typer.Context,
        name: Annotated[str, typer.Argument(help="Domain or alternative FQDN.")],
        key_id: Annotated[int, typer.Argument(help="DKIM key ID.")],
        active: Annotated[
            bool,
            typer.Option("--active/--inactive", help="Enable or retire signing with this key."),
        ],
        as_json: JsonOpt = False,
    ) -> None:
        """Promote a staged DKIM key or retire an active key."""
        run_api(
            ctx,
            lambda c: update_fn(c, name, key_id, active),
            as_json=as_json,
        )

    @dkim_app.command("delete")
    def delete_key(
        ctx: typer.Context,
        name: Annotated[str, typer.Argument(help="Domain or alternative FQDN.")],
        key_id: Annotated[int, typer.Argument(help="DKIM key ID.")],
        as_json: JsonOpt = False,
    ) -> None:
        """Delete an inactive DKIM key."""
        run_api(
            ctx,
            lambda c: delete_fn(c, name, key_id),
            as_json=as_json,
        )

    return dkim_app
