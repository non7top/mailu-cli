from __future__ import annotations

import json
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

DEFAULT_TIMEOUT = 30.0
DEFAULT_PROFILE = "default"


class ConfigError(Exception):
    """Raised when configuration or connection settings are invalid."""


@dataclass(slots=True)
class Settings:
    url: str | None = None
    token: str | None = None
    user_auth: str | None = None
    insecure: bool = False
    cacert: str | None = None
    timeout: float = DEFAULT_TIMEOUT
    profile: str = DEFAULT_PROFILE

    @property
    def verify(self) -> bool | str:
        if self.insecure:
            return False
        if self.cacert:
            return self.cacert
        return True


def get_config_path() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "mailu-cli" / "config.toml"


def load_config_file(path: Path | None = None) -> dict[str, Any]:
    target = path or get_config_path()
    if not target.exists():
        return {}
    try:
        with target.open("rb") as fh:
            data = tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"Failed to read config file {target}: {exc}") from exc
    if not isinstance(data, dict):
        return {}
    return data


def _format_toml_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return json.dumps(str(value))


def save_config_file(data: dict[str, Any], path: Path | None = None) -> Path:
    target = path or get_config_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []

    top_scalars = {k: v for k, v in data.items() if k != "profiles" and v is not None}
    for key, value in sorted(top_scalars.items()):
        lines.append(f"{key} = {_format_toml_value(value)}")

    profiles = data.get("profiles")
    if isinstance(profiles, dict):
        for name, values in sorted(profiles.items()):
            if not isinstance(values, dict) or not values:
                continue
            if lines:
                lines.append("")
            lines.append(f"[profiles.{name}]")
            for key, value in sorted(values.items()):
                if value is not None:
                    lines.append(f"{key} = {_format_toml_value(value)}")

    content = "\n".join(lines) + ("\n" if lines else "")
    target.write_text(content, encoding="utf-8")
    os.chmod(target, 0o600)
    return target


def _parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def _get_profile_section(data: dict[str, Any], profile: str) -> dict[str, Any]:
    profiles = data.get("profiles")
    if isinstance(profiles, dict):
        section = profiles.get(profile)
        if isinstance(section, dict):
            return section
    if profile == DEFAULT_PROFILE and isinstance(data.get("default"), dict):
        return data["default"]
    return {}


def resolve_settings(
    *,
    url: str | None = None,
    token: str | None = None,
    user_auth: str | None = None,
    insecure: bool | None = None,
    cacert: str | None = None,
    timeout: float | None = None,
    profile: str | None = None,
    config_path: Path | None = None,
) -> Settings:
    data = load_config_file(config_path)
    chosen_profile = (
        profile
        or os.environ.get("MAILU_PROFILE")
        or (data.get("default_profile") if isinstance(data.get("default_profile"), str) else None)
        or DEFAULT_PROFILE
    )
    prof = _get_profile_section(data, chosen_profile)

    resolved_url = (
        url
        or os.environ.get("MAILU_URL")
        or os.environ.get("MAILU_API_URL")
        or prof.get("url")
    )
    resolved_token = (
        token
        or os.environ.get("MAILU_TOKEN")
        or os.environ.get("MAILU_API_TOKEN")
        or prof.get("token")
    )
    resolved_user_auth = (
        user_auth
        or os.environ.get("MAILU_USER_AUTH")
        or prof.get("user_auth")
    )

    if insecure is not None:
        resolved_insecure = insecure
    elif "MAILU_INSECURE" in os.environ:
        resolved_insecure = _parse_bool(os.environ["MAILU_INSECURE"])
    elif "insecure" in prof:
        resolved_insecure = _parse_bool(prof["insecure"])
    else:
        resolved_insecure = False

    resolved_cacert = (
        cacert
        or os.environ.get("MAILU_CACERT")
        or prof.get("cacert")
    )

    if timeout is not None:
        resolved_timeout = timeout
    elif "MAILU_TIMEOUT" in os.environ:
        try:
            resolved_timeout = float(os.environ["MAILU_TIMEOUT"])
        except ValueError as exc:
            raise ConfigError("MAILU_TIMEOUT must be a number") from exc
    elif "timeout" in prof:
        resolved_timeout = float(prof["timeout"])
    else:
        resolved_timeout = DEFAULT_TIMEOUT

    return Settings(
        url=resolved_url,
        token=resolved_token,
        user_auth=resolved_user_auth,
        insecure=resolved_insecure,
        cacert=resolved_cacert,
        timeout=resolved_timeout,
        profile=chosen_profile,
    )


def normalize_api_root(url: str) -> str:
    """Normalize a Mailu base URL to the API root (defaulting to /api)."""
    raw = url.strip()
    if not raw:
        raise ConfigError("Mailu URL cannot be empty")
    parsed = urlsplit(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ConfigError(f"Invalid Mailu URL {url!r}: expected http:// or https:// URL")

    path = parsed.path.rstrip("/")
    if not path:
        path = "/api"
    elif path.endswith("/v1"):
        path = path[:-3] or "/api"

    return urlunsplit((parsed.scheme, parsed.netloc, path, "", ""))


def mask_secret(secret: str | None) -> str:
    if not secret:
        return "-"
    if len(secret) <= 4:
        return "*" * len(secret)
    return "*" * (len(secret) - 4) + secret[-4:]
