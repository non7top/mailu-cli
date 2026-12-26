from __future__ import annotations

import json
from typing import Any

import httpx
from typer.testing import CliRunner

from mailu_cli.cli import app
from mailu_cli.client import MailuClient
from mailu_cli.commands import _common

runner = CliRunner()


def _install_mock(monkeypatch, handler) -> None:
    def fake_make_client(ctx) -> MailuClient:
        state = _common.get_state(ctx)
        return MailuClient(
            state.settings.url or "https://mail.example.com",
            token=state.settings.token or "test-token",
            user_auth=state.settings.user_auth,
            verify=state.settings.verify,
            timeout=state.settings.timeout,
            transport=httpx.MockTransport(handler),
        )

    monkeypatch.setattr(_common, "make_client", fake_make_client)


def test_version_and_help() -> None:
    res = runner.invoke(app, ["--version"])
    assert res.exit_code == 0
    assert "mailu-cli" in res.output

    help_res = runner.invoke(app, ["--help"])
    assert help_res.exit_code == 0
    expected_cmds = (
        "domain",
        "alternative",
        "user",
        "alias",
        "relay",
        "token",
        "passkey",
        "swagger",
        "config",
    )
    for cmd in expected_cmds:
        assert cmd in help_res.output


def test_domain_and_dkim_commands(monkeypatch) -> None:
    calls: list[tuple[str, str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode()) if request.content else None
        calls.append((request.method, request.url.raw_path.decode(), body))
        if request.method == "GET" and request.url.path == "/api/v1/domain":
            return httpx.Response(
                200,
                json=[{"name": "example.com", "max_users": -1, "signup_enabled": False}],
            )
        if request.method == "GET" and request.url.path == "/api/v1/domain/example.com":
            return httpx.Response(
                200,
                json={
                    "name": "example.com",
                    "dns_mx": "10 mail.example.com",
                    "dns_spf": "v=spf1 mx -all",
                },
            )
        return httpx.Response(200, json={"code": 200, "message": "ok"})

    _install_mock(monkeypatch, handler)

    res = runner.invoke(
        app,
        ["--url", "https://mail.example.com", "--token", "tok", "domain", "list", "--json"],
    )
    assert res.exit_code == 0
    assert json.loads(res.output)[0]["name"] == "example.com"

    res_create = runner.invoke(
        app,
        [
            "--url",
            "https://mail.example.com",
            "--token",
            "tok",
            "domain",
            "create",
            "example.com",
            "--max-users",
            "50",
            "--no-signup-enabled",
            "--alternative",
            "alt1.com",
            "--passkey-require-enrollment",
            "--passkey-resident-key",
            "required",
        ],
    )
    assert res_create.exit_code == 0
    assert calls[-1] == (
        "POST",
        "/api/v1/domain",
        {
            "name": "example.com",
            "max_users": 50,
            "signup_enabled": False,
            "alternatives": ["alt1.com"],
            "passkey_require_enrollment": True,
            "passkey_resident_key": "required",
        },
    )

    res_dns = runner.invoke(
        app,
        [
            "--url",
            "https://mail.example.com",
            "--token",
            "tok",
            "domain",
            "dns",
            "example.com",
            "--json",
        ],
    )
    assert res_dns.exit_code == 0
    assert json.loads(res_dns.output) == {
        "dns_mx": "10 mail.example.com",
        "dns_spf": "v=spf1 mx -all",
    }

    res_dkim = runner.invoke(
        app,
        [
            "--url",
            "https://mail.example.com",
            "--token",
            "tok",
            "domain",
            "dkim",
            "create",
            "example.com",
            "--algorithm",
            "ed25519",
        ],
    )
    assert res_dkim.exit_code == 0
    assert calls[-1] == ("POST", "/api/v1/domain/example.com/dkim", {"algorithm": "ed25519"})


def test_user_alias_token_and_passkey_commands(monkeypatch, tmp_path) -> None:
    calls: list[tuple[str, str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode()) if request.content else None
        calls.append((request.method, request.url.raw_path.decode(), body))
        return httpx.Response(200, json={"code": 200, "message": "done"})

    _install_mock(monkeypatch, handler)

    res_user = runner.invoke(
        app,
        [
            "--url",
            "https://mail.example.com",
            "--token",
            "tok",
            "user",
            "create",
            "alice@example.com",
            "--password-stdin",
            "--enable-imap",
            "--disable-pop",
            "--forward-destination",
            "bob@example.com",
        ],
        input="s3cr3t\n",
    )
    assert res_user.exit_code == 0
    assert calls[-1] == (
        "POST",
        "/api/v1/user",
        {
            "email": "alice@example.com",
            "raw_password": "s3cr3t",
            "enable_imap": True,
            "enable_pop": False,
            "forward_destination": ["bob@example.com"],
        },
    )

    res_clear = runner.invoke(
        app,
        [
            "--url",
            "https://mail.example.com",
            "--token",
            "tok",
            "user",
            "update",
            "alice@example.com",
            "--clear-forward-destination",
        ],
    )
    assert res_clear.exit_code == 0
    assert calls[-1] == ("PATCH", "/api/v1/user/alice%40example.com", {"forward_destination": []})

    res_alias = runner.invoke(
        app,
        [
            "--url",
            "https://mail.example.com",
            "--token",
            "tok",
            "alias",
            "create",
            "team@example.com",
            "alice@example.com",
            "bob@example.com",
            "--wildcard",
        ],
    )
    assert res_alias.exit_code == 0
    assert calls[-1] == (
        "POST",
        "/api/v1/alias",
        {
            "email": "team@example.com",
            "destination": ["alice@example.com", "bob@example.com"],
            "wildcard": True,
        },
    )

    res_tok = runner.invoke(
        app,
        [
            "--url",
            "https://mail.example.com",
            "--token",
            "tok",
            "token",
            "user",
            "create",
            "alice@example.com",
            "--authorized-ip",
            "192.0.2.0/24",
        ],
    )
    assert res_tok.exit_code == 0
    assert calls[-1] == (
        "POST",
        "/api/v1/tokenuser/alice%40example.com",
        {"AuthorizedIP": ["192.0.2.0/24"]},
    )

    cred_file = tmp_path / "cred.json"
    cred_file.write_text('{"id": "abc"}', encoding="utf-8")
    res_pk = runner.invoke(
        app,
        [
            "--url",
            "https://mail.example.com",
            "--token",
            "tok",
            "passkey",
            "register",
            "alice@example.com",
            "--request-id",
            "req-1",
            "--name",
            "YubiKey",
            "--credential-file",
            str(cred_file),
        ],
    )
    assert res_pk.exit_code == 0
    assert calls[-1] == (
        "POST",
        "/api/v1/passkey/user/alice%40example.com",
        {"request_id": "req-1", "name": "YubiKey", "credential": {"id": "abc"}},
    )


def test_config_commands(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))

    res_set = runner.invoke(
        app,
        ["config", "set", "--url", "https://mail.example.com", "--token", "supersecret99"],
    )
    assert res_set.exit_code == 0

    res_show = runner.invoke(app, ["config", "show", "--json"])
    assert res_show.exit_code == 0
    shown = json.loads(res_show.output)
    assert shown["url"] == "https://mail.example.com"
    assert shown["token"] == "*********et99"

    res_reveal = runner.invoke(app, ["config", "show", "--reveal", "--json"])
    assert res_reveal.exit_code == 0
    assert json.loads(res_reveal.output)["token"] == "supersecret99"

    res_unset = runner.invoke(app, ["config", "unset", "token"])
    assert res_unset.exit_code == 0
    res_show2 = runner.invoke(app, ["config", "show", "--json"])
    assert "token" not in json.loads(res_show2.output)


def test_cli_error_exit_codes(monkeypatch) -> None:
    def fail_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"code": 403, "message": "Invalid API token"})

    _install_mock(monkeypatch, fail_handler)
    res = runner.invoke(
        app,
        ["--url", "https://mail.example.com", "--token", "bad", "domain", "list"],
    )
    assert res.exit_code == 1
    assert "403" in res.output

    def quirk_200_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"code": 400, "message": "Domain bad is not a valid domain"}
        )

    _install_mock(monkeypatch, quirk_200_handler)
    res_200_err = runner.invoke(
        app,
        ["--url", "https://mail.example.com", "--token", "tok", "domain", "get", "bad"],
    )
    assert res_200_err.exit_code == 1
    assert "400" in res_200_err.output


def test_cli_missing_url_exit_code(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.delenv("MAILU_URL", raising=False)
    monkeypatch.delenv("MAILU_API_URL", raising=False)
    res_missing = runner.invoke(app, ["domain", "list"])
    assert res_missing.exit_code == 2


def test_alternative_relay_and_swagger_commands(monkeypatch) -> None:
    calls: list[tuple[str, str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode()) if request.content else None
        calls.append((request.method, request.url.raw_path.decode(), body))
        if request.url.path == "/api/v1/swagger.json":
            return httpx.Response(200, json={"swagger": "2.0", "info": {"title": "Mailu API"}})
        return httpx.Response(200, json={"code": 200, "message": "ok"})

    _install_mock(monkeypatch, handler)

    res_alt = runner.invoke(
        app,
        [
            "--url",
            "https://mail.example.com",
            "--token",
            "tok",
            "alternative",
            "create",
            "alt.example.com",
            "example.com",
        ],
    )
    assert res_alt.exit_code == 0
    assert calls[-1] == (
        "POST",
        "/api/v1/alternative",
        {"name": "alt.example.com", "domain": "example.com"},
    )

    res_relay = runner.invoke(
        app,
        [
            "--url",
            "https://mail.example.com",
            "--token",
            "tok",
            "relay",
            "create",
            "relay.example.com",
            "--smtp",
            "mx.example.org:25",
            "--comment",
            "backup",
        ],
    )
    assert res_relay.exit_code == 0
    assert calls[-1] == (
        "POST",
        "/api/v1/relay",
        {"name": "relay.example.com", "smtp": "mx.example.org:25", "comment": "backup"},
    )

    res_swagger = runner.invoke(app, ["--url", "https://mail.example.com", "swagger"])
    assert res_swagger.exit_code == 0
    assert json.loads(res_swagger.output)["swagger"] == "2.0"


def test_setup_link_random_alias_custom_prefix_and_completion(monkeypatch) -> None:
    seen: list[tuple[str, str, dict[str, str], Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode()) if request.content else None
        seen.append((request.method, str(request.url), dict(request.headers), body))
        if request.url.path.endswith("/setup-link"):
            return httpx.Response(
                200,
                json={
                    "code": 200,
                    "message": "ok",
                    "url": "https://mail.example.com/sso/setup/abc",
                    "expires_at": "2026-12-27T00:00:00Z",
                },
            )
        return httpx.Response(201, json={"email": "gh.word@example.com", "enabled": True})

    _install_mock(monkeypatch, handler)

    res_link = runner.invoke(
        app,
        [
            "--url",
            "https://mail.example.com/custom-api",
            "--token",
            "tok",
            "user",
            "setup-link",
            "alice@example.com",
            "--json",
        ],
    )
    assert res_link.exit_code == 0
    assert json.loads(res_link.output)["url"] == "https://mail.example.com/sso/setup/abc"
    assert seen[-1][1] == "https://mail.example.com/custom-api/v1/user/alice%40example.com/setup-link"

    res_rand = runner.invoke(
        app,
        [
            "--url",
            "https://mail.example.com/custom-api",
            "alias",
            "random",
            "--user-auth",
            "alice@example.com:utok",
            "--hostname",
            "github.com",
            "--note",
            "gh",
            "--json",
        ],
    )
    assert res_rand.exit_code == 0
    assert json.loads(res_rand.output)["email"] == "gh.word@example.com"
    assert seen[-1][1] == "https://mail.example.com/custom-api/alias/random/new?hostname=github.com"
    assert seen[-1][2].get("authentication") == "alice@example.com:utok"

    monkeypatch.setattr("typer.completion._get_shell_name", lambda: "bash")
    res_comp = runner.invoke(app, ["--show-completion"])
    assert res_comp.exit_code == 0
    assert "_mailu_cli_completion" in res_comp.output

    res_env_comp = runner.invoke(
        app,
        [],
        prog_name="mailu-cli",
        env={"_MAILU_CLI_COMPLETE": "source_bash"},
    )
    assert res_env_comp.exit_code == 0
    assert "_mailu_cli_completion" in res_env_comp.output
