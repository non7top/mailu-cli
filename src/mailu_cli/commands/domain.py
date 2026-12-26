from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Any

import typer

from mailu_cli.commands._common import JsonOpt, build_dkim_app, compact_payload, run_api

app = typer.Typer(help="Manage Mailu domains, DNS records, DKIM keys, and managers.")

DOMAIN_LIST_COLS = [
    ("name", "Domain"),
    ("max_users", "Max Users"),
    ("max_aliases", "Max Aliases"),
    ("max_quota_bytes", "Max Quota"),
    ("signup_enabled", "Signup"),
    ("alternatives", "Alternatives"),
    ("comment", "Comment"),
]

USER_LIST_COLS = [
    ("email", "Email"),
    ("displayed_name", "Name"),
    ("enabled", "Enabled"),
    ("global_admin", "Admin"),
    ("quota_bytes_used", "Used"),
    ("quota_bytes", "Quota"),
]


class AaguidMode(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"


class TriStatePolicy(StrEnum):
    OPTIONAL = "optional"
    REQUIRE = "require"
    DENY = "deny"


class ResidentKey(StrEnum):
    DISCOURAGED = "discouraged"
    PREFERRED = "preferred"
    REQUIRED = "required"


dkim_app = build_dkim_app(
    target_name="domain",
    list_fn=lambda c, n: c.list_domain_dkim(n),
    create_fn=lambda c, n, alg: c.create_domain_dkim(n, algorithm=alg),
    update_fn=lambda c, n, kid, act: c.update_domain_dkim(n, kid, act),
    delete_fn=lambda c, n, kid: c.delete_domain_dkim(n, kid),
)
app.add_typer(dkim_app, name="dkim")

manager_app = typer.Typer(help="Manage domain managers.")
app.add_typer(manager_app, name="manager")


@app.command("list")
def list_domains(ctx: typer.Context, as_json: JsonOpt = False) -> None:
    """List all domains."""
    run_api(ctx, lambda c: c.list_domains(), as_json=as_json, columns=DOMAIN_LIST_COLS)


@app.command("get")
def get_domain(
    ctx: typer.Context,
    domain: Annotated[str, typer.Argument(help="Domain FQDN.")],
    as_json: JsonOpt = False,
) -> None:
    """Get details for a domain."""
    run_api(ctx, lambda c: c.get_domain(domain), as_json=as_json)


@app.command("dns")
def domain_dns(
    ctx: typer.Context,
    domain: Annotated[str, typer.Argument(help="Domain FQDN.")],
    as_json: JsonOpt = False,
) -> None:
    """Show recommended DNS records for a domain."""
    dns_keys = (
        "dns_mx",
        "dns_spf",
        "dns_dkim",
        "dns_dmarc",
        "dns_dmarc_report",
        "dns_tlsa",
        "dns_autoconfig",
    )
    run_api(
        ctx,
        lambda c: {k: v for k, v in c.get_domain(domain).items() if k in dns_keys},
        as_json=as_json,
    )


@app.command("users")
def domain_users(
    ctx: typer.Context,
    domain: Annotated[str, typer.Argument(help="Domain FQDN.")],
    as_json: JsonOpt = False,
) -> None:
    """List users belonging to a domain."""
    run_api(
        ctx,
        lambda c: c.list_domain_users(domain),
        as_json=as_json,
        columns=USER_LIST_COLS,
    )


def _build_domain_payload(
    *,
    name: str | None = None,
    comment: str | None = None,
    max_users: int | None = None,
    max_aliases: int | None = None,
    max_quota_bytes: int | None = None,
    max_domain_quota_bytes: int | None = None,
    signup_enabled: bool | None = None,
    alternatives: list[str] | None = None,
    passkey_require_enrollment: bool | None = None,
    passkey_enforce_aaguid: bool | None = None,
    passkey_aaguid_mode: AaguidMode | None = None,
    passkey_aaguids: str | None = None,
    passkey_require_uv: bool | None = None,
    passkey_backup_eligible_policy: TriStatePolicy | None = None,
    passkey_backup_state_policy: TriStatePolicy | None = None,
    passkey_require_sign_count_increase: bool | None = None,
    passkey_attestation_policy: TriStatePolicy | None = None,
    passkey_device_bound: bool | None = None,
    passkey_resident_key: ResidentKey | None = None,
) -> dict[str, Any]:
    return compact_payload(
        name=name,
        comment=comment,
        max_users=max_users,
        max_aliases=max_aliases,
        max_quota_bytes=max_quota_bytes,
        max_domain_quota_bytes=max_domain_quota_bytes,
        signup_enabled=signup_enabled,
        alternatives=alternatives,
        passkey_require_enrollment=passkey_require_enrollment,
        passkey_enforce_aaguid=passkey_enforce_aaguid,
        passkey_aaguid_mode=passkey_aaguid_mode.value if passkey_aaguid_mode else None,
        passkey_aaguids=passkey_aaguids,
        passkey_require_uv=passkey_require_uv,
        passkey_backup_eligible_policy=(
            passkey_backup_eligible_policy.value if passkey_backup_eligible_policy else None
        ),
        passkey_backup_state_policy=(
            passkey_backup_state_policy.value if passkey_backup_state_policy else None
        ),
        passkey_require_sign_count_increase=passkey_require_sign_count_increase,
        passkey_attestation_policy=(
            passkey_attestation_policy.value if passkey_attestation_policy else None
        ),
        passkey_device_bound=passkey_device_bound,
        passkey_resident_key=passkey_resident_key.value if passkey_resident_key else None,
    )


@app.command("create")
def create_domain(
    ctx: typer.Context,
    domain: Annotated[str, typer.Argument(help="Domain FQDN (e.g. example.com).")],
    comment: Annotated[str | None, typer.Option("--comment", help="Domain comment.")] = None,
    max_users: Annotated[
        int | None, typer.Option("--max-users", min=-1, help="Maximum users (-1 unlimited).")
    ] = None,
    max_aliases: Annotated[
        int | None, typer.Option("--max-aliases", min=-1, help="Maximum aliases (-1 unlimited).")
    ] = None,
    max_quota_bytes: Annotated[
        int | None,
        typer.Option("--max-quota-bytes", min=0, help="Max mailbox quota in bytes."),
    ] = None,
    max_domain_quota_bytes: Annotated[
        int | None,
        typer.Option("--max-domain-quota-bytes", min=0, help="Aggregate domain storage limit."),
    ] = None,
    signup_enabled: Annotated[
        bool | None,
        typer.Option("--signup-enabled/--no-signup-enabled", help="Allow public signup."),
    ] = None,
    alternatives: Annotated[
        list[str] | None,
        typer.Option("--alternative", "-a", help="Alternative domain name (repeatable)."),
    ] = None,
    passkey_require_enrollment: Annotated[
        bool | None,
        typer.Option(
            "--passkey-require-enrollment/--no-passkey-require-enrollment",
            help="Require passkey enrollment for domain users.",
        ),
    ] = None,
    passkey_enforce_aaguid: Annotated[
        bool | None,
        typer.Option(
            "--passkey-enforce-aaguid/--no-passkey-enforce-aaguid",
            help="Enforce domain AAGUID policy.",
        ),
    ] = None,
    passkey_aaguid_mode: Annotated[
        AaguidMode | None,
        typer.Option("--passkey-aaguid-mode", help="AAGUID list mode."),
    ] = None,
    passkey_aaguids: Annotated[
        str | None,
        typer.Option("--passkey-aaguids", help="Comma or newline separated AAGUID UUIDs."),
    ] = None,
    passkey_require_uv: Annotated[
        bool | None,
        typer.Option(
            "--passkey-require-uv/--no-passkey-require-uv",
            help="Require user verification for passkeys.",
        ),
    ] = None,
    passkey_backup_eligible_policy: Annotated[
        TriStatePolicy | None,
        typer.Option("--passkey-backup-eligible-policy", help="Backup eligibility policy."),
    ] = None,
    passkey_backup_state_policy: Annotated[
        TriStatePolicy | None,
        typer.Option("--passkey-backup-state-policy", help="Backup state policy."),
    ] = None,
    passkey_require_sign_count_increase: Annotated[
        bool | None,
        typer.Option(
            "--passkey-require-sign-count-increase/--no-passkey-require-sign-count-increase",
            help="Require strictly increasing sign count.",
        ),
    ] = None,
    passkey_attestation_policy: Annotated[
        TriStatePolicy | None,
        typer.Option("--passkey-attestation-policy", help="Authenticator attestation policy."),
    ] = None,
    passkey_device_bound: Annotated[
        bool | None,
        typer.Option(
            "--passkey-device-bound/--no-passkey-device-bound",
            help="Require device-bound passkeys.",
        ),
    ] = None,
    passkey_resident_key: Annotated[
        ResidentKey | None,
        typer.Option("--passkey-resident-key", help="Resident passkey preference."),
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Create a new domain."""
    payload = _build_domain_payload(
        name=domain,
        comment=comment,
        max_users=max_users,
        max_aliases=max_aliases,
        max_quota_bytes=max_quota_bytes,
        max_domain_quota_bytes=max_domain_quota_bytes,
        signup_enabled=signup_enabled,
        alternatives=alternatives,
        passkey_require_enrollment=passkey_require_enrollment,
        passkey_enforce_aaguid=passkey_enforce_aaguid,
        passkey_aaguid_mode=passkey_aaguid_mode,
        passkey_aaguids=passkey_aaguids,
        passkey_require_uv=passkey_require_uv,
        passkey_backup_eligible_policy=passkey_backup_eligible_policy,
        passkey_backup_state_policy=passkey_backup_state_policy,
        passkey_require_sign_count_increase=passkey_require_sign_count_increase,
        passkey_attestation_policy=passkey_attestation_policy,
        passkey_device_bound=passkey_device_bound,
        passkey_resident_key=passkey_resident_key,
    )
    run_api(ctx, lambda c: c.create_domain(payload), as_json=as_json)


@app.command("update")
def update_domain(
    ctx: typer.Context,
    domain: Annotated[str, typer.Argument(help="Domain FQDN.")],
    comment: Annotated[str | None, typer.Option("--comment", help="Domain comment.")] = None,
    max_users: Annotated[
        int | None, typer.Option("--max-users", min=-1, help="Maximum users (-1 unlimited).")
    ] = None,
    max_aliases: Annotated[
        int | None, typer.Option("--max-aliases", min=-1, help="Maximum aliases (-1 unlimited).")
    ] = None,
    max_quota_bytes: Annotated[
        int | None,
        typer.Option("--max-quota-bytes", min=0, help="Max mailbox quota in bytes."),
    ] = None,
    max_domain_quota_bytes: Annotated[
        int | None,
        typer.Option("--max-domain-quota-bytes", min=0, help="Aggregate domain storage limit."),
    ] = None,
    signup_enabled: Annotated[
        bool | None,
        typer.Option("--signup-enabled/--no-signup-enabled", help="Allow public signup."),
    ] = None,
    alternatives: Annotated[
        list[str] | None,
        typer.Option("--alternative", "-a", help="Add alternative domain name (repeatable)."),
    ] = None,
    passkey_require_enrollment: Annotated[
        bool | None,
        typer.Option(
            "--passkey-require-enrollment/--no-passkey-require-enrollment",
            help="Require passkey enrollment for domain users.",
        ),
    ] = None,
    passkey_enforce_aaguid: Annotated[
        bool | None,
        typer.Option(
            "--passkey-enforce-aaguid/--no-passkey-enforce-aaguid",
            help="Enforce domain AAGUID policy.",
        ),
    ] = None,
    passkey_aaguid_mode: Annotated[
        AaguidMode | None,
        typer.Option("--passkey-aaguid-mode", help="AAGUID list mode."),
    ] = None,
    passkey_aaguids: Annotated[
        str | None,
        typer.Option("--passkey-aaguids", help="Comma or newline separated AAGUID UUIDs."),
    ] = None,
    passkey_require_uv: Annotated[
        bool | None,
        typer.Option(
            "--passkey-require-uv/--no-passkey-require-uv",
            help="Require user verification for passkeys.",
        ),
    ] = None,
    passkey_backup_eligible_policy: Annotated[
        TriStatePolicy | None,
        typer.Option("--passkey-backup-eligible-policy", help="Backup eligibility policy."),
    ] = None,
    passkey_backup_state_policy: Annotated[
        TriStatePolicy | None,
        typer.Option("--passkey-backup-state-policy", help="Backup state policy."),
    ] = None,
    passkey_require_sign_count_increase: Annotated[
        bool | None,
        typer.Option(
            "--passkey-require-sign-count-increase/--no-passkey-require-sign-count-increase",
            help="Require strictly increasing sign count.",
        ),
    ] = None,
    passkey_attestation_policy: Annotated[
        TriStatePolicy | None,
        typer.Option("--passkey-attestation-policy", help="Authenticator attestation policy."),
    ] = None,
    passkey_device_bound: Annotated[
        bool | None,
        typer.Option(
            "--passkey-device-bound/--no-passkey-device-bound",
            help="Require device-bound passkeys.",
        ),
    ] = None,
    passkey_resident_key: Annotated[
        ResidentKey | None,
        typer.Option("--passkey-resident-key", help="Resident passkey preference."),
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Update settings for an existing domain."""
    payload = _build_domain_payload(
        comment=comment,
        max_users=max_users,
        max_aliases=max_aliases,
        max_quota_bytes=max_quota_bytes,
        max_domain_quota_bytes=max_domain_quota_bytes,
        signup_enabled=signup_enabled,
        alternatives=alternatives,
        passkey_require_enrollment=passkey_require_enrollment,
        passkey_enforce_aaguid=passkey_enforce_aaguid,
        passkey_aaguid_mode=passkey_aaguid_mode,
        passkey_aaguids=passkey_aaguids,
        passkey_require_uv=passkey_require_uv,
        passkey_backup_eligible_policy=passkey_backup_eligible_policy,
        passkey_backup_state_policy=passkey_backup_state_policy,
        passkey_require_sign_count_increase=passkey_require_sign_count_increase,
        passkey_attestation_policy=passkey_attestation_policy,
        passkey_device_bound=passkey_device_bound,
        passkey_resident_key=passkey_resident_key,
    )
    run_api(ctx, lambda c: c.update_domain(domain, payload), as_json=as_json)


@app.command("delete")
def delete_domain(
    ctx: typer.Context,
    domain: Annotated[str, typer.Argument(help="Domain FQDN.")],
    as_json: JsonOpt = False,
) -> None:
    """Delete a domain."""
    run_api(ctx, lambda c: c.delete_domain(domain), as_json=as_json)


@manager_app.command("list")
def list_managers(
    ctx: typer.Context,
    domain: Annotated[str, typer.Argument(help="Domain FQDN.")],
    as_json: JsonOpt = False,
) -> None:
    """List managers of a domain."""
    run_api(ctx, lambda c: c.list_domain_managers(domain), as_json=as_json)


@manager_app.command("add")
def add_manager(
    ctx: typer.Context,
    domain: Annotated[str, typer.Argument(help="Domain FQDN.")],
    email: Annotated[str, typer.Argument(help="User email address.")],
    as_json: JsonOpt = False,
) -> None:
    """Add a manager to a domain."""
    run_api(ctx, lambda c: c.add_domain_manager(domain, email), as_json=as_json)


@manager_app.command("get")
def get_manager(
    ctx: typer.Context,
    domain: Annotated[str, typer.Argument(help="Domain FQDN.")],
    email: Annotated[str, typer.Argument(help="User email address.")],
    as_json: JsonOpt = False,
) -> None:
    """Check if a user manages a domain."""
    run_api(ctx, lambda c: c.get_domain_manager(domain, email), as_json=as_json)


@manager_app.command("remove")
def remove_manager(
    ctx: typer.Context,
    domain: Annotated[str, typer.Argument(help="Domain FQDN.")],
    email: Annotated[str, typer.Argument(help="User email address.")],
    as_json: JsonOpt = False,
) -> None:
    """Remove a manager from a domain."""
    run_api(ctx, lambda c: c.remove_domain_manager(domain, email), as_json=as_json)
