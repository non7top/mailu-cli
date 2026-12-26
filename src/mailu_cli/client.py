from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from mailu_cli.config import normalize_api_root


class MailuApiError(Exception):
    """Raised when the Mailu REST API returns an error or transport fails."""

    def __init__(self, status_code: int, message: str, payload: Any = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.payload = payload


def _q(segment: str) -> str:
    return quote(str(segment), safe="")


def _extract_error_message(payload: Any, fallback: str) -> str:
    if isinstance(payload, dict):
        msg = payload.get("message")
        errors = payload.get("errors")
        if isinstance(errors, dict) and errors:
            detail = "; ".join(f"{k}: {v}" for k, v in errors.items())
            return f"{msg} ({detail})" if msg else detail
        if isinstance(msg, str) and msg:
            return msg
    if isinstance(payload, str) and payload.strip():
        return payload.strip()
    return fallback


class MailuClient:
    """Synchronous HTTP client for Mailu REST API v1 and SimpleLogin endpoints."""

    def __init__(
        self,
        base_url: str,
        *,
        token: str | None = None,
        user_auth: str | None = None,
        verify: bool | str = True,
        timeout: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.api_root = normalize_api_root(base_url)
        self.token = token
        self.user_auth = user_auth
        self._client = httpx.Client(
            base_url=self.api_root,
            verify=verify,
            timeout=timeout,
            transport=transport,
            headers={"Accept": "application/json"},
        )

    def __enter__(self) -> MailuClient:
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: Any = None,
        params: dict[str, Any] | None = None,
        auth_mode: str = "bearer",
    ) -> Any:
        headers: dict[str, str] = {}
        if auth_mode == "bearer":
            if not self.token:
                raise MailuApiError(
                    0,
                    "Missing API token. Provide --token, set MAILU_TOKEN, or run config set.",
                )
            headers["Authorization"] = f"Bearer {self.token}"
        elif auth_mode == "user":
            if not self.user_auth or ":" not in self.user_auth:
                raise MailuApiError(
                    0,
                    "Missing or invalid user auth. "
                    "Provide --user-auth email:token or set MAILU_USER_AUTH.",
                )
            headers["Authentication"] = self.user_auth

        try:
            response = self._client.request(
                method,
                path,
                json=json_body,
                params=params,
                headers=headers,
            )
        except httpx.HTTPError as exc:
            raise MailuApiError(0, f"HTTP request failed: {exc}") from exc

        payload: Any = None
        if response.content:
            try:
                payload = response.json()
            except ValueError:
                payload = response.text

        if response.status_code >= 400:
            msg = _extract_error_message(
                payload, f"HTTP {response.status_code} {response.reason_phrase}"
            )
            raise MailuApiError(response.status_code, msg, payload)

        # Mailu's GET /v1/domain/<invalid> returns HTTP 200 with {"code": 400, "message": ...}.
        if (
            isinstance(payload, dict)
            and isinstance(payload.get("code"), int)
            and payload["code"] >= 400
        ):
            msg = _extract_error_message(payload, f"API error {payload['code']}")
            raise MailuApiError(payload["code"], msg, payload)

        return payload

    # --- Domains ---

    def list_domains(self) -> list[dict[str, Any]]:
        return self._request("GET", "/v1/domain")

    def get_domain(self, domain: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/domain/{_q(domain)}")

    def create_domain(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/v1/domain", json_body=payload)

    def update_domain(self, domain: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/v1/domain/{_q(domain)}", json_body=payload)

    def delete_domain(self, domain: str) -> dict[str, Any]:
        return self._request("DELETE", f"/v1/domain/{_q(domain)}")

    def list_domain_users(self, domain: str) -> list[dict[str, Any]]:
        return self._request("GET", f"/v1/domain/{_q(domain)}/users")

    # --- Domain DKIM ---

    def list_domain_dkim(self, domain: str) -> list[dict[str, Any]]:
        return self._request("GET", f"/v1/domain/{_q(domain)}/dkim")

    def create_domain_dkim(
        self, domain: str, algorithm: str | None = None
    ) -> dict[str, Any]:
        body = {"algorithm": algorithm} if algorithm is not None else None
        return self._request("POST", f"/v1/domain/{_q(domain)}/dkim", json_body=body)

    def update_domain_dkim(
        self, domain: str, key_id: int, active: bool
    ) -> dict[str, Any]:
        return self._request(
            "PATCH",
            f"/v1/domain/{_q(domain)}/dkim/{key_id}",
            json_body={"active": active},
        )

    def delete_domain_dkim(self, domain: str, key_id: int) -> dict[str, Any]:
        return self._request("DELETE", f"/v1/domain/{_q(domain)}/dkim/{key_id}")

    # --- Domain Managers ---

    def list_domain_managers(self, domain: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/domain/{_q(domain)}/manager")

    def add_domain_manager(self, domain: str, user_email: str) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/v1/domain/{_q(domain)}/manager",
            json_body={"user_email": user_email},
        )

    def get_domain_manager(self, domain: str, email: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/domain/{_q(domain)}/manager/{_q(email)}")

    def remove_domain_manager(self, domain: str, email: str) -> dict[str, Any]:
        return self._request("DELETE", f"/v1/domain/{_q(domain)}/manager/{_q(email)}")

    # --- Alternatives ---

    def list_alternatives(self) -> list[dict[str, Any]]:
        return self._request("GET", "/v1/alternative")

    def get_alternative(self, name: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/alternative/{_q(name)}")

    def create_alternative(self, name: str, domain: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/v1/alternative",
            json_body={"name": name, "domain": domain},
        )

    def delete_alternative(self, name: str) -> dict[str, Any]:
        return self._request("DELETE", f"/v1/alternative/{_q(name)}")

    def list_alternative_dkim(self, alt: str) -> list[dict[str, Any]]:
        return self._request("GET", f"/v1/alternative/{_q(alt)}/dkim")

    def create_alternative_dkim(
        self, alt: str, algorithm: str | None = None
    ) -> dict[str, Any]:
        body = {"algorithm": algorithm} if algorithm is not None else {}
        return self._request("POST", f"/v1/alternative/{_q(alt)}/dkim", json_body=body)

    def update_alternative_dkim(
        self, alt: str, key_id: int, active: bool
    ) -> dict[str, Any]:
        return self._request(
            "PATCH",
            f"/v1/alternative/{_q(alt)}/dkim/{key_id}",
            json_body={"active": active},
        )

    def delete_alternative_dkim(self, alt: str, key_id: int) -> dict[str, Any]:
        return self._request("DELETE", f"/v1/alternative/{_q(alt)}/dkim/{key_id}")

    # --- Users ---

    def list_users(self) -> list[dict[str, Any]]:
        return self._request("GET", "/v1/user")

    def get_user(self, email: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/user/{_q(email)}")

    def create_user(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/v1/user", json_body=payload)

    def update_user(self, email: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/v1/user/{_q(email)}", json_body=payload)

    def delete_user(self, email: str) -> dict[str, Any]:
        return self._request("DELETE", f"/v1/user/{_q(email)}")

    def create_user_setup_link(self, email: str) -> dict[str, Any]:
        return self._request("POST", f"/v1/user/{_q(email)}/setup-link")

    # --- Aliases ---

    def list_aliases(self) -> list[dict[str, Any]]:
        return self._request("GET", "/v1/alias")

    def get_alias(self, alias_email: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/alias/{_q(alias_email)}")

    def create_alias(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/v1/alias", json_body=payload)

    def update_alias(self, alias_email: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/v1/alias/{_q(alias_email)}", json_body=payload)

    def delete_alias(self, alias_email: str) -> dict[str, Any]:
        return self._request("DELETE", f"/v1/alias/{_q(alias_email)}")

    def list_aliases_by_domain(self, domain: str) -> list[dict[str, Any]]:
        return self._request("GET", f"/v1/alias/destination/{_q(domain)}")

    def list_available_alias_domains(self) -> list[str]:
        return self._request("GET", "/v1/alias/domains/available")

    def list_my_aliases(self) -> list[dict[str, Any]]:
        return self._request("GET", "/v1/alias/me")

    def update_my_alias(self, alias_email: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/v1/alias/me/{_q(alias_email)}", json_body=payload)

    def delete_my_alias(self, alias_email: str) -> dict[str, Any]:
        return self._request("DELETE", f"/v1/alias/me/{_q(alias_email)}")

    def create_random_alias(
        self, *, hostname: str | None = None, note: str | None = None
    ) -> dict[str, Any]:
        params = {"hostname": hostname} if hostname else None
        body = {"note": note} if note is not None else {}
        return self._request(
            "POST",
            "/alias/random/new",
            json_body=body,
            params=params,
            auth_mode="user",
        )

    # --- Relays ---

    def list_relays(self) -> list[dict[str, Any]]:
        return self._request("GET", "/v1/relay")

    def get_relay(self, name: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/relay/{_q(name)}")

    def create_relay(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/v1/relay", json_body=payload)

    def update_relay(self, name: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/v1/relay/{_q(name)}", json_body=payload)

    def delete_relay(self, name: str) -> dict[str, Any]:
        return self._request("DELETE", f"/v1/relay/{_q(name)}")

    # --- Tokens ---

    def list_tokens(self) -> list[dict[str, Any]]:
        return self._request("GET", "/v1/token")

    def get_token(self, token_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/token/{_q(token_id)}")

    def create_token(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/v1/token", json_body=payload)

    def update_token(self, token_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/v1/token/{_q(token_id)}", json_body=payload)

    def delete_token(self, token_id: str) -> dict[str, Any]:
        return self._request("DELETE", f"/v1/token/{_q(token_id)}")

    def list_user_tokens(self, email: str) -> list[dict[str, Any]]:
        # Mailu v1/token.py uses 'user/<email>' without a leading slash -> /v1/tokenuser/<email>.
        return self._request("GET", f"/v1/tokenuser/{_q(email)}")

    def create_user_token(self, email: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/v1/tokenuser/{_q(email)}", json_body=payload)

    # --- Passkeys ---

    def list_user_passkeys(self, email: str) -> list[dict[str, Any]]:
        return self._request("GET", f"/v1/passkey/user/{_q(email)}")

    def create_passkey_registration_options(self, email: str) -> dict[str, Any]:
        return self._request("POST", f"/v1/passkey/user/{_q(email)}/registration-options")

    def register_passkey(self, email: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/v1/passkey/user/{_q(email)}", json_body=payload)

    def delete_passkey(self, email: str, credential_id: str) -> dict[str, Any]:
        return self._request(
            "DELETE", f"/v1/passkey/user/{_q(email)}/{_q(credential_id)}"
        )

    # --- Swagger ---

    def get_swagger(self) -> dict[str, Any]:
        return self._request("GET", "/v1/swagger.json", auth_mode="none")
