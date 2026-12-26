from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Annotated, Any

import typer

from mailu_cli.commands._common import JsonOpt, run_api
from mailu_cli.output import print_error

app = typer.Typer(help="Manage user WebAuthn passkeys.")

PASSKEY_LIST_COLS = [
    ("credential_id", "Credential ID"),
    ("name", "Name"),
    ("aaguid", "AAGUID"),
    ("device_bound", "Device Bound"),
    ("backed_up", "Backed Up"),
    ("last_used_at", "Last Used"),
]


def _load_credential(credential_json: str | None, credential_file: str | None) -> Any:
    if bool(credential_json) == bool(credential_file):
        print_error("Specify exactly one of --credential-json or --credential-file.")
        raise typer.Exit(code=2)
    raw = credential_json
    if credential_file:
        if credential_file == "-":
            raw = sys.stdin.read()
        else:
            try:
                raw = Path(credential_file).read_text(encoding="utf-8")
            except OSError as exc:
                print_error(f"Failed to read credential file: {exc}")
                raise typer.Exit(code=2) from exc
    try:
        return json.loads(raw or "")
    except ValueError as exc:
        print_error(f"Invalid credential JSON: {exc}")
        raise typer.Exit(code=2) from exc


@app.command("list")
def list_passkeys(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="User email address.")],
    as_json: JsonOpt = False,
) -> None:
    """List passkeys registered for a user."""
    run_api(
        ctx,
        lambda c: c.list_user_passkeys(email),
        as_json=as_json,
        columns=PASSKEY_LIST_COLS,
    )


@app.command("registration-options")
def registration_options(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="User email address.")],
    as_json: JsonOpt = False,
) -> None:
    """Create a short-lived WebAuthn registration challenge for a user."""
    run_api(
        ctx,
        lambda c: c.create_passkey_registration_options(email),
        as_json=as_json,
    )


@app.command("register")
def register_passkey(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="User email address.")],
    request_id: Annotated[
        str, typer.Option("--request-id", help="Request ID from registration-options.")
    ],
    name: Annotated[str, typer.Option("--name", help="Device name for the passkey.")],
    credential_json: Annotated[
        str | None, typer.Option("--credential-json", help="Raw JSON credential object.")
    ] = None,
    credential_file: Annotated[
        str | None,
        typer.Option("--credential-file", help="Path to JSON credential file (or '-' for stdin)."),
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Verify and store a user's WebAuthn passkey registration response."""
    credential = _load_credential(credential_json, credential_file)
    payload = {
        "request_id": request_id,
        "name": name,
        "credential": credential,
    }
    run_api(ctx, lambda c: c.register_passkey(email, payload), as_json=as_json)


@app.command("delete")
def delete_passkey(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="User email address.")],
    credential_id: Annotated[str, typer.Argument(help="Base64url passkey credential ID.")],
    as_json: JsonOpt = False,
) -> None:
    """Delete a user's passkey."""
    run_api(ctx, lambda c: c.delete_passkey(email, credential_id), as_json=as_json)
