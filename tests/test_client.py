from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from mailu_cli.client import MailuApiError, MailuClient

BASE = "https://mail.example.com/api"


def make_mock_client(
    handler,
    *,
    base_url: str = "https://mail.example.com",
    token: str | None = "secret-token",
    user_auth: str | None = "user@example.com:user-tok",
) -> MailuClient:
    return MailuClient(
        base_url,
        token=token,
        user_auth=user_auth,
        transport=httpx.MockTransport(handler),
    )


def test_all_endpoints_routing_and_auth() -> None:
    recorded: list[tuple[str, str, dict[str, str], Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode()) if request.content else None
        recorded.append((request.method, str(request.url), dict(request.headers), body))
        return httpx.Response(200, json={"ok": True})

    with make_mock_client(handler) as client:
        client.list_domains()
        client.get_domain("example.com")
        client.create_domain({"name": "example.com"})
        client.update_domain("example.com", {"comment": "hi"})
        client.delete_domain("example.com")
        client.list_domain_users("example.com")
        client.list_domain_dkim("example.com")
        client.create_domain_dkim("example.com", algorithm="ed25519")
        client.update_domain_dkim("example.com", 7, True)
        client.delete_domain_dkim("example.com", 7)
        client.list_domain_managers("example.com")
        client.add_domain_manager("example.com", "admin@example.com")
        client.get_domain_manager("example.com", "admin@example.com")
        client.remove_domain_manager("example.com", "admin@example.com")

        client.list_alternatives()
        client.get_alternative("alt.example.com")
        client.create_alternative("alt.example.com", "example.com")
        client.delete_alternative("alt.example.com")
        client.list_alternative_dkim("alt.example.com")
        client.create_alternative_dkim("alt.example.com", algorithm="rsa")
        client.update_alternative_dkim("alt.example.com", 3, False)
        client.delete_alternative_dkim("alt.example.com", 3)

        client.list_users()
        client.get_user("alice@example.com")
        client.create_user({"email": "alice@example.com"})
        client.update_user("alice@example.com", {"comment": "updated"})
        client.delete_user("alice@example.com")
        client.create_user_setup_link("alice@example.com")

        client.list_aliases()
        client.get_alias("info@example.com")
        client.create_alias({"email": "info@example.com", "destination": ["alice@example.com"]})
        client.update_alias("info@example.com", {"wildcard": True})
        client.delete_alias("info@example.com")
        client.list_aliases_by_domain("example.com")
        client.list_available_alias_domains()
        client.list_my_aliases()
        client.update_my_alias("anon@example.com", {"disabled": True})
        client.delete_my_alias("anon@example.com")
        client.create_random_alias(hostname="github.com", note="gh")

        client.list_relays()
        client.get_relay("relay.example.com")
        client.create_relay({"name": "relay.example.com", "smtp": "mx.upstream:25"})
        client.update_relay("relay.example.com", {"comment": "c"})
        client.delete_relay("relay.example.com")

        client.list_tokens()
        client.get_token("12")
        client.create_token({"email": "alice@example.com"})
        client.update_token("12", {"AuthorizedIP": ["10.0.0.0/8"]})
        client.delete_token("12")
        client.list_user_tokens("alice@example.com")
        client.create_user_token("alice@example.com", {"comment": "ci"})

        client.list_user_passkeys("alice@example.com")
        client.create_passkey_registration_options("alice@example.com")
        client.register_passkey(
            "alice@example.com", {"request_id": "r1", "name": "key", "credential": {}}
        )
        client.delete_passkey("alice@example.com", "cred_id_1")

        client.get_swagger()

    expected = [
        ("GET", f"{BASE}/v1/domain", None),
        ("GET", f"{BASE}/v1/domain/example.com", None),
        ("POST", f"{BASE}/v1/domain", {"name": "example.com"}),
        ("PATCH", f"{BASE}/v1/domain/example.com", {"comment": "hi"}),
        ("DELETE", f"{BASE}/v1/domain/example.com", None),
        ("GET", f"{BASE}/v1/domain/example.com/users", None),
        ("GET", f"{BASE}/v1/domain/example.com/dkim", None),
        ("POST", f"{BASE}/v1/domain/example.com/dkim", {"algorithm": "ed25519"}),
        ("PATCH", f"{BASE}/v1/domain/example.com/dkim/7", {"active": True}),
        ("DELETE", f"{BASE}/v1/domain/example.com/dkim/7", None),
        ("GET", f"{BASE}/v1/domain/example.com/manager", None),
        ("POST", f"{BASE}/v1/domain/example.com/manager", {"user_email": "admin@example.com"}),
        ("GET", f"{BASE}/v1/domain/example.com/manager/admin%40example.com", None),
        ("DELETE", f"{BASE}/v1/domain/example.com/manager/admin%40example.com", None),
        ("GET", f"{BASE}/v1/alternative", None),
        ("GET", f"{BASE}/v1/alternative/alt.example.com", None),
        ("POST", f"{BASE}/v1/alternative", {"name": "alt.example.com", "domain": "example.com"}),
        ("DELETE", f"{BASE}/v1/alternative/alt.example.com", None),
        ("GET", f"{BASE}/v1/alternative/alt.example.com/dkim", None),
        ("POST", f"{BASE}/v1/alternative/alt.example.com/dkim", {"algorithm": "rsa"}),
        ("PATCH", f"{BASE}/v1/alternative/alt.example.com/dkim/3", {"active": False}),
        ("DELETE", f"{BASE}/v1/alternative/alt.example.com/dkim/3", None),
        ("GET", f"{BASE}/v1/user", None),
        ("GET", f"{BASE}/v1/user/alice%40example.com", None),
        ("POST", f"{BASE}/v1/user", {"email": "alice@example.com"}),
        ("PATCH", f"{BASE}/v1/user/alice%40example.com", {"comment": "updated"}),
        ("DELETE", f"{BASE}/v1/user/alice%40example.com", None),
        ("POST", f"{BASE}/v1/user/alice%40example.com/setup-link", None),
        ("GET", f"{BASE}/v1/alias", None),
        ("GET", f"{BASE}/v1/alias/info%40example.com", None),
        (
            "POST",
            f"{BASE}/v1/alias",
            {"email": "info@example.com", "destination": ["alice@example.com"]},
        ),
        ("PATCH", f"{BASE}/v1/alias/info%40example.com", {"wildcard": True}),
        ("DELETE", f"{BASE}/v1/alias/info%40example.com", None),
        ("GET", f"{BASE}/v1/alias/destination/example.com", None),
        ("GET", f"{BASE}/v1/alias/domains/available", None),
        ("GET", f"{BASE}/v1/alias/me", None),
        ("PATCH", f"{BASE}/v1/alias/me/anon%40example.com", {"disabled": True}),
        ("DELETE", f"{BASE}/v1/alias/me/anon%40example.com", None),
        ("POST", f"{BASE}/alias/random/new?hostname=github.com", {"note": "gh"}),
        ("GET", f"{BASE}/v1/relay", None),
        ("GET", f"{BASE}/v1/relay/relay.example.com", None),
        ("POST", f"{BASE}/v1/relay", {"name": "relay.example.com", "smtp": "mx.upstream:25"}),
        ("PATCH", f"{BASE}/v1/relay/relay.example.com", {"comment": "c"}),
        ("DELETE", f"{BASE}/v1/relay/relay.example.com", None),
        ("GET", f"{BASE}/v1/token", None),
        ("GET", f"{BASE}/v1/token/12", None),
        ("POST", f"{BASE}/v1/token", {"email": "alice@example.com"}),
        ("PATCH", f"{BASE}/v1/token/12", {"AuthorizedIP": ["10.0.0.0/8"]}),
        ("DELETE", f"{BASE}/v1/token/12", None),
        ("GET", f"{BASE}/v1/tokenuser/alice%40example.com", None),
        ("POST", f"{BASE}/v1/tokenuser/alice%40example.com", {"comment": "ci"}),
        ("GET", f"{BASE}/v1/passkey/user/alice%40example.com", None),
        ("POST", f"{BASE}/v1/passkey/user/alice%40example.com/registration-options", None),
        (
            "POST",
            f"{BASE}/v1/passkey/user/alice%40example.com",
            {"request_id": "r1", "name": "key", "credential": {}},
        ),
        ("DELETE", f"{BASE}/v1/passkey/user/alice%40example.com/cred_id_1", None),
        ("GET", f"{BASE}/v1/swagger.json", None),
    ]

    assert len(recorded) == len(expected)
    pairs = zip(recorded, expected, strict=True)
    for (method, url, headers, body), (exp_method, exp_url, exp_body) in pairs:
        assert method == exp_method
        assert url == exp_url
        assert body == exp_body
        if exp_url.endswith("/alias/random/new?hostname=github.com"):
            assert headers.get("authentication") == "user@example.com:user-tok"
            assert "authorization" not in headers
        elif exp_url.endswith("/swagger.json"):
            assert "authorization" not in headers
        else:
            assert headers.get("authorization") == "Bearer secret-token"


def test_api_error_handling_including_mailu_200_error_quirk() -> None:
    def err_404(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"code": 404, "message": "User not found"})

    with make_mock_client(err_404) as client:
        with pytest.raises(MailuApiError) as exc_info:
            client.get_user("missing@example.com")
        assert exc_info.value.status_code == 404
        assert "User not found" in exc_info.value.message

    def quirk_200(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"code": 400, "message": "Domain bad is not a valid domain"}
        )

    with make_mock_client(quirk_200) as client:
        with pytest.raises(MailuApiError) as exc_info:
            client.get_domain("bad")
        assert exc_info.value.status_code == 400
        assert "not a valid domain" in exc_info.value.message


def test_missing_credentials_raise_before_http() -> None:
    def should_not_run(request: httpx.Request) -> httpx.Response:
        raise AssertionError("HTTP transport should not be called")

    with make_mock_client(should_not_run, token=None, user_auth=None) as client:
        with pytest.raises(MailuApiError, match="Missing API token"):
            client.list_domains()
        with pytest.raises(MailuApiError, match="user auth"):
            client.create_random_alias()
