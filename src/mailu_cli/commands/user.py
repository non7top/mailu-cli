from __future__ import annotations

import sys
from typing import Annotated, Any

import typer

from mailu_cli.commands._common import JsonOpt, compact_payload, run_api
from mailu_cli.output import print_error

app = typer.Typer(help="Manage Mailu users and account setup links.")

USER_LIST_COLS = [
    ("email", "Email"),
    ("displayed_name", "Name"),
    ("enabled", "Enabled"),
    ("global_admin", "Admin"),
    ("quota_bytes_used", "Used"),
    ("quota_bytes", "Quota"),
    ("comment", "Comment"),
]


def _resolve_password(password: str | None, password_stdin: bool) -> str | None:
    if password is not None and password_stdin:
        print_error("Specify either --password or --password-stdin, not both.")
        raise typer.Exit(code=2)
    if password_stdin:
        return sys.stdin.read().rstrip("\r\n")
    return password


def _build_user_payload(
    *,
    email: str | None = None,
    raw_password: str | None = None,
    comment: str | None = None,
    quota_bytes: int | None = None,
    global_admin: bool | None = None,
    enabled: bool | None = None,
    change_pw_next_login: bool | None = None,
    passkey_enroll_next_login: bool | None = None,
    enable_imap: bool | None = None,
    enable_pop: bool | None = None,
    allow_spoofing: bool | None = None,
    forward_enabled: bool | None = None,
    forward_destination: list[str] | None = None,
    clear_forward_destination: bool = False,
    forward_keep: bool | None = None,
    reply_enabled: bool | None = None,
    reply_subject: str | None = None,
    reply_body: str | None = None,
    reply_startdate: str | None = None,
    reply_enddate: str | None = None,
    displayed_name: str | None = None,
    spam_enabled: bool | None = None,
    spam_mark_as_read: bool | None = None,
    spam_threshold: int | None = None,
) -> dict[str, Any]:
    resolved_forward_dest = [] if clear_forward_destination else forward_destination
    return compact_payload(
        email=email,
        raw_password=raw_password,
        comment=comment,
        quota_bytes=quota_bytes,
        global_admin=global_admin,
        enabled=enabled,
        change_pw_next_login=change_pw_next_login,
        passkey_enroll_next_login=passkey_enroll_next_login,
        enable_imap=enable_imap,
        enable_pop=enable_pop,
        allow_spoofing=allow_spoofing,
        forward_enabled=forward_enabled,
        forward_destination=resolved_forward_dest,
        forward_keep=forward_keep,
        reply_enabled=reply_enabled,
        reply_subject=reply_subject,
        reply_body=reply_body,
        reply_startdate=reply_startdate,
        reply_enddate=reply_enddate,
        displayed_name=displayed_name,
        spam_enabled=spam_enabled,
        spam_mark_as_read=spam_mark_as_read,
        spam_threshold=spam_threshold,
    )


@app.command("list")
def list_users(ctx: typer.Context, as_json: JsonOpt = False) -> None:
    """List all users."""
    run_api(ctx, lambda c: c.list_users(), as_json=as_json, columns=USER_LIST_COLS)


@app.command("get")
def get_user(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="User email address.")],
    as_json: JsonOpt = False,
) -> None:
    """Get details for a user."""
    run_api(ctx, lambda c: c.get_user(email), as_json=as_json)


@app.command("create")
def create_user(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="User email address.")],
    password: Annotated[str | None, typer.Option("--password", help="Raw password.")] = None,
    password_stdin: Annotated[
        bool,
        typer.Option("--password-stdin", help="Read raw password from stdin."),
    ] = False,
    comment: Annotated[str | None, typer.Option("--comment", help="User comment.")] = None,
    displayed_name: Annotated[
        str | None, typer.Option("--displayed-name", help="Display name.")
    ] = None,
    quota_bytes: Annotated[
        int | None, typer.Option("--quota-bytes", min=0, help="Mailbox quota in bytes.")
    ] = None,
    global_admin: Annotated[
        bool | None, typer.Option("--global-admin/--no-global-admin", help="Global admin flag.")
    ] = None,
    enabled: Annotated[
        bool | None, typer.Option("--enabled/--disabled", help="Enable or disable user.")
    ] = None,
    change_pw_next_login: Annotated[
        bool | None,
        typer.Option(
            "--change-pw-next-login/--no-change-pw-next-login",
            help="Force password change at next login.",
        ),
    ] = None,
    passkey_enroll_next_login: Annotated[
        bool | None,
        typer.Option(
            "--passkey-enroll-next-login/--no-passkey-enroll-next-login",
            help="Require passkey enrollment at next login.",
        ),
    ] = None,
    enable_imap: Annotated[
        bool | None, typer.Option("--enable-imap/--disable-imap", help="Allow IMAP.")
    ] = None,
    enable_pop: Annotated[
        bool | None, typer.Option("--enable-pop/--disable-pop", help="Allow POP3.")
    ] = None,
    allow_spoofing: Annotated[
        bool | None,
        typer.Option("--allow-spoofing/--no-allow-spoofing", help="Allow sender spoofing."),
    ] = None,
    forward_enabled: Annotated[
        bool | None,
        typer.Option("--forward-enabled/--no-forward-enabled", help="Enable auto-forwarding."),
    ] = None,
    forward_destination: Annotated[
        list[str] | None,
        typer.Option("--forward-destination", "-d", help="Forwarding destination (repeatable)."),
    ] = None,
    forward_keep: Annotated[
        bool | None,
        typer.Option("--forward-keep/--no-forward-keep", help="Keep copy of forwarded mail."),
    ] = None,
    reply_enabled: Annotated[
        bool | None,
        typer.Option("--reply-enabled/--no-reply-enabled", help="Enable out-of-office reply."),
    ] = None,
    reply_subject: Annotated[
        str | None, typer.Option("--reply-subject", help="Auto-reply subject.")
    ] = None,
    reply_body: Annotated[
        str | None, typer.Option("--reply-body", help="Auto-reply body.")
    ] = None,
    reply_startdate: Annotated[
        str | None, typer.Option("--reply-startdate", help="Auto-reply start date (YYYY-MM-DD).")
    ] = None,
    reply_enddate: Annotated[
        str | None, typer.Option("--reply-enddate", help="Auto-reply end date (YYYY-MM-DD).")
    ] = None,
    spam_enabled: Annotated[
        bool | None,
        typer.Option("--spam-enabled/--no-spam-enabled", help="Enable spam filter."),
    ] = None,
    spam_mark_as_read: Annotated[
        bool | None,
        typer.Option("--spam-mark-as-read/--no-spam-mark-as-read", help="Mark spam as read."),
    ] = None,
    spam_threshold: Annotated[
        int | None, typer.Option("--spam-threshold", help="Spam filter threshold.")
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Create a new user."""
    raw_password = _resolve_password(password, password_stdin)
    payload = _build_user_payload(
        email=email,
        raw_password=raw_password,
        comment=comment,
        quota_bytes=quota_bytes,
        global_admin=global_admin,
        enabled=enabled,
        change_pw_next_login=change_pw_next_login,
        passkey_enroll_next_login=passkey_enroll_next_login,
        enable_imap=enable_imap,
        enable_pop=enable_pop,
        allow_spoofing=allow_spoofing,
        forward_enabled=forward_enabled,
        forward_destination=forward_destination,
        forward_keep=forward_keep,
        reply_enabled=reply_enabled,
        reply_subject=reply_subject,
        reply_body=reply_body,
        reply_startdate=reply_startdate,
        reply_enddate=reply_enddate,
        displayed_name=displayed_name,
        spam_enabled=spam_enabled,
        spam_mark_as_read=spam_mark_as_read,
        spam_threshold=spam_threshold,
    )
    run_api(ctx, lambda c: c.create_user(payload), as_json=as_json)


@app.command("update")
def update_user(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="User email address.")],
    password: Annotated[str | None, typer.Option("--password", help="New raw password.")] = None,
    password_stdin: Annotated[
        bool,
        typer.Option("--password-stdin", help="Read new raw password from stdin."),
    ] = False,
    comment: Annotated[str | None, typer.Option("--comment", help="User comment.")] = None,
    displayed_name: Annotated[
        str | None, typer.Option("--displayed-name", help="Display name.")
    ] = None,
    quota_bytes: Annotated[
        int | None, typer.Option("--quota-bytes", min=0, help="Mailbox quota in bytes.")
    ] = None,
    global_admin: Annotated[
        bool | None, typer.Option("--global-admin/--no-global-admin", help="Global admin flag.")
    ] = None,
    enabled: Annotated[
        bool | None, typer.Option("--enabled/--disabled", help="Enable or disable user.")
    ] = None,
    change_pw_next_login: Annotated[
        bool | None,
        typer.Option(
            "--change-pw-next-login/--no-change-pw-next-login",
            help="Force password change at next login.",
        ),
    ] = None,
    passkey_enroll_next_login: Annotated[
        bool | None,
        typer.Option(
            "--passkey-enroll-next-login/--no-passkey-enroll-next-login",
            help="Require passkey enrollment at next login.",
        ),
    ] = None,
    enable_imap: Annotated[
        bool | None, typer.Option("--enable-imap/--disable-imap", help="Allow IMAP.")
    ] = None,
    enable_pop: Annotated[
        bool | None, typer.Option("--enable-pop/--disable-pop", help="Allow POP3.")
    ] = None,
    allow_spoofing: Annotated[
        bool | None,
        typer.Option("--allow-spoofing/--no-allow-spoofing", help="Allow sender spoofing."),
    ] = None,
    forward_enabled: Annotated[
        bool | None,
        typer.Option("--forward-enabled/--no-forward-enabled", help="Enable auto-forwarding."),
    ] = None,
    forward_destination: Annotated[
        list[str] | None,
        typer.Option("--forward-destination", "-d", help="Forwarding destination (repeatable)."),
    ] = None,
    clear_forward_destination: Annotated[
        bool,
        typer.Option("--clear-forward-destination", help="Clear all forwarding destinations."),
    ] = False,
    forward_keep: Annotated[
        bool | None,
        typer.Option("--forward-keep/--no-forward-keep", help="Keep copy of forwarded mail."),
    ] = None,
    reply_enabled: Annotated[
        bool | None,
        typer.Option("--reply-enabled/--no-reply-enabled", help="Enable out-of-office reply."),
    ] = None,
    reply_subject: Annotated[
        str | None, typer.Option("--reply-subject", help="Auto-reply subject.")
    ] = None,
    reply_body: Annotated[
        str | None, typer.Option("--reply-body", help="Auto-reply body.")
    ] = None,
    reply_startdate: Annotated[
        str | None, typer.Option("--reply-startdate", help="Auto-reply start date (YYYY-MM-DD).")
    ] = None,
    reply_enddate: Annotated[
        str | None, typer.Option("--reply-enddate", help="Auto-reply end date (YYYY-MM-DD).")
    ] = None,
    spam_enabled: Annotated[
        bool | None,
        typer.Option("--spam-enabled/--no-spam-enabled", help="Enable spam filter."),
    ] = None,
    spam_mark_as_read: Annotated[
        bool | None,
        typer.Option("--spam-mark-as-read/--no-spam-mark-as-read", help="Mark spam as read."),
    ] = None,
    spam_threshold: Annotated[
        int | None, typer.Option("--spam-threshold", help="Spam filter threshold.")
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Update an existing user."""
    if forward_destination and clear_forward_destination:
        print_error("Specify either --forward-destination or --clear-forward-destination.")
        raise typer.Exit(code=2)
    raw_password = _resolve_password(password, password_stdin)
    payload = _build_user_payload(
        raw_password=raw_password,
        comment=comment,
        quota_bytes=quota_bytes,
        global_admin=global_admin,
        enabled=enabled,
        change_pw_next_login=change_pw_next_login,
        passkey_enroll_next_login=passkey_enroll_next_login,
        enable_imap=enable_imap,
        enable_pop=enable_pop,
        allow_spoofing=allow_spoofing,
        forward_enabled=forward_enabled,
        forward_destination=forward_destination,
        clear_forward_destination=clear_forward_destination,
        forward_keep=forward_keep,
        reply_enabled=reply_enabled,
        reply_subject=reply_subject,
        reply_body=reply_body,
        reply_startdate=reply_startdate,
        reply_enddate=reply_enddate,
        displayed_name=displayed_name,
        spam_enabled=spam_enabled,
        spam_mark_as_read=spam_mark_as_read,
        spam_threshold=spam_threshold,
    )
    run_api(ctx, lambda c: c.update_user(email, payload), as_json=as_json)


@app.command("delete")
def delete_user(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="User email address.")],
    as_json: JsonOpt = False,
) -> None:
    """Delete a user."""
    run_api(ctx, lambda c: c.delete_user(email), as_json=as_json)


@app.command("setup-link")
def setup_link(
    ctx: typer.Context,
    email: Annotated[str, typer.Argument(help="User email address.")],
    as_json: JsonOpt = False,
) -> None:
    """Generate a single-use account setup or recovery link for a user."""
    run_api(ctx, lambda c: c.create_user_setup_link(email), as_json=as_json)
