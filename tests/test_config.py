from __future__ import annotations

import stat

import pytest

from mailu_cli.config import (
    ConfigError,
    mask_secret,
    normalize_api_root,
    resolve_settings,
    save_config_file,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("https://mail.example.com", "https://mail.example.com/api"),
        ("https://mail.example.com/", "https://mail.example.com/api"),
        ("https://mail.example.com/api", "https://mail.example.com/api"),
        ("https://mail.example.com/api/", "https://mail.example.com/api"),
        ("https://mail.example.com/api/v1", "https://mail.example.com/api"),
        ("https://mail.example.com/api/v1/", "https://mail.example.com/api"),
        ("https://mail.example.com/custom-api", "https://mail.example.com/custom-api"),
        ("https://mail.example.com/custom-api/v1", "https://mail.example.com/custom-api"),
        ("http://localhost:8080", "http://localhost:8080/api"),
    ],
)
def test_normalize_api_root(raw: str, expected: str) -> None:
    assert normalize_api_root(raw) == expected


@pytest.mark.parametrize("bad", ["", "   ", "mail.example.com", "ftp://mail.example.com"])
def test_normalize_api_root_invalid(bad: str) -> None:
    with pytest.raises(ConfigError):
        normalize_api_root(bad)


def test_config_precedence_and_permissions(tmp_path, monkeypatch) -> None:
    cfg_path = tmp_path / "mailu-cli" / "config.toml"
    save_config_file(
        {
            "default_profile": "prod",
            "profiles": {
                "prod": {
                    "url": "https://prod.example.com",
                    "token": "prod-token-1234",
                    "insecure": False,
                    "timeout": 15.0,
                },
                "staging": {
                    "url": "https://staging.example.com",
                    "token": "staging-token",
                    "insecure": True,
                },
            },
        },
        path=cfg_path,
    )
    mode = stat.S_IMODE(cfg_path.stat().st_mode)
    assert mode == 0o600

    # Profile resolution
    s1 = resolve_settings(config_path=cfg_path)
    assert s1.profile == "prod"
    assert s1.url == "https://prod.example.com"
    assert s1.token == "prod-token-1234"
    assert s1.timeout == 15.0
    assert s1.verify is True

    # Named profile
    s2 = resolve_settings(profile="staging", config_path=cfg_path)
    assert s2.url == "https://staging.example.com"
    assert s2.verify is False

    # Env overrides profile, CLI overrides env
    monkeypatch.setenv("MAILU_URL", "https://env.example.com")
    monkeypatch.setenv("MAILU_TOKEN", "env-token")
    monkeypatch.setenv("MAILU_INSECURE", "true")
    s3 = resolve_settings(config_path=cfg_path)
    assert s3.url == "https://env.example.com"
    assert s3.token == "env-token"
    assert s3.insecure is True

    s4 = resolve_settings(
        url="https://cli.example.com",
        token="cli-token",
        insecure=False,
        cacert="/etc/ssl/custom.pem",
        config_path=cfg_path,
    )
    assert s4.url == "https://cli.example.com"
    assert s4.token == "cli-token"
    assert s4.verify == "/etc/ssl/custom.pem"


def test_mask_secret() -> None:
    assert mask_secret(None) == "-"
    assert mask_secret("abc") == "***"
    assert mask_secret("secret-token-9876") == "*************9876"
