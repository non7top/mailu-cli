from __future__ import annotations

from typing import Annotated, Any

import typer

from mailu_cli.commands._common import JsonOpt, get_state
from mailu_cli.config import (
    DEFAULT_PROFILE,
    ConfigError,
    get_config_path,
    load_config_file,
    mask_secret,
    save_config_file,
)
from mailu_cli.output import print_error, print_output

app = typer.Typer(help="Manage local mailu-cli configuration profiles.")


@app.command("path")
def config_path() -> None:
    """Print the configuration file path."""
    print_output(str(get_config_path()))


@app.command("show")
def config_show(
    ctx: typer.Context,
    profile: Annotated[
        str | None,
        typer.Option("--profile", "-p", help="Profile name to display (defaults to active)."),
    ] = None,
    reveal: Annotated[
        bool,
        typer.Option("--reveal", help="Show full secrets instead of masking."),
    ] = False,
    as_json: JsonOpt = False,
) -> None:
    """Show saved profile settings."""
    try:
        state = get_state(ctx)
        use_json = as_json or state.as_json
        data = load_config_file()
        target = profile or state.settings.profile or DEFAULT_PROFILE
        profiles = data.get("profiles") if isinstance(data.get("profiles"), dict) else {}
        section = dict(profiles.get(target, {})) if isinstance(profiles.get(target), dict) else {}
        if not reveal:
            if "token" in section:
                section["token"] = mask_secret(section["token"])
            if "user_auth" in section:
                section["user_auth"] = mask_secret(section["user_auth"])
        out: dict[str, Any] = {
            "config_file": str(get_config_path()),
            "profile": target,
            **section,
        }
        print_output(out, as_json=use_json)
    except ConfigError as exc:
        print_error(str(exc))
        raise typer.Exit(code=2) from exc


@app.command("set")
def config_set(
    ctx: typer.Context,
    url: Annotated[str | None, typer.Option("--url", "-u", help="Mailu server or API URL.")] = None,
    token: Annotated[str | None, typer.Option("--token", "-t", help="Mailu API token.")] = None,
    user_auth: Annotated[
        str | None,
        typer.Option("--user-auth", help="User auth credentials (email:token)."),
    ] = None,
    insecure: Annotated[
        bool | None,
        typer.Option("--insecure/--verify-tls", help="Disable TLS certificate verification."),
    ] = None,
    cacert: Annotated[
        str | None,
        typer.Option("--cacert", help="Path to custom CA certificate bundle."),
    ] = None,
    timeout: Annotated[
        float | None,
        typer.Option("--timeout", help="HTTP request timeout in seconds."),
    ] = None,
    profile: Annotated[
        str | None,
        typer.Option("--profile", "-p", help="Profile name to update."),
    ] = None,
    make_default: Annotated[
        bool,
        typer.Option("--default", help="Set this profile as default_profile."),
    ] = False,
) -> None:
    """Save settings into a configuration profile."""
    try:
        state = get_state(ctx)
        target_profile = profile or state.settings.profile or DEFAULT_PROFILE
        data = load_config_file()
        profiles = data.setdefault("profiles", {})
        if not isinstance(profiles, dict):
            profiles = {}
            data["profiles"] = profiles
        section = profiles.setdefault(target_profile, {})
        if not isinstance(section, dict):
            section = {}
            profiles[target_profile] = section

        updates = {
            "url": url,
            "token": token,
            "user_auth": user_auth,
            "insecure": insecure,
            "cacert": cacert,
            "timeout": timeout,
        }
        changed = False
        for key, value in updates.items():
            if value is not None:
                section[key] = value
                changed = True
        if make_default:
            data["default_profile"] = target_profile
            changed = True

        if not changed:
            print_error("No settings provided to update.")
            raise typer.Exit(code=2)

        saved = save_config_file(data)
        print_output(f"Saved profile '{target_profile}' to {saved}")
    except ConfigError as exc:
        print_error(str(exc))
        raise typer.Exit(code=2) from exc


@app.command("unset")
def config_unset(
    ctx: typer.Context,
    keys: Annotated[list[str], typer.Argument(help="Keys to remove from the profile.")],
    profile: Annotated[
        str | None,
        typer.Option("--profile", "-p", help="Profile name to modify."),
    ] = None,
) -> None:
    """Remove keys from a configuration profile."""
    try:
        state = get_state(ctx)
        target_profile = profile or state.settings.profile or DEFAULT_PROFILE
        data = load_config_file()
        profiles = data.get("profiles")
        if not isinstance(profiles, dict) or not isinstance(profiles.get(target_profile), dict):
            print_error(f"Profile '{target_profile}' does not exist.")
            raise typer.Exit(code=1)

        section = profiles[target_profile]
        for key in keys:
            section.pop(key, None)
        if not section:
            profiles.pop(target_profile, None)
        saved = save_config_file(data)
        print_output(f"Updated profile '{target_profile}' in {saved}")
    except ConfigError as exc:
        print_error(str(exc))
        raise typer.Exit(code=2) from exc
