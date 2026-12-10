from __future__ import annotations

from dataclasses import dataclass
import json
import os
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class SellerAsset:
    sku: str
    title: str


@dataclass(frozen=True)
class BuyerUpdate:
    order_id: str
    note: str


@dataclass(frozen=True)
class OrderHandoff:
    order_id: str
    destination: str


@dataclass(frozen=True)
class Session:
    session_id: str
    device: str
    last_seen: str


@dataclass(frozen=True)
class SessionInventory:
    user_id: str
    asset: SellerAsset
    buyer_update: BuyerUpdate
    handoff: OrderHandoff
    sessions: tuple[Session, ...]


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiSessionClient:
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc/v1") -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        headers = {"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        for attempt in range(3):
            request = Request(self.base_url + path, data=payload, headers=headers, method=method)
            try:
                with urlopen(request, timeout=15) as response:
                    status = response.status
                    raw = response.read()
            except HTTPError as exc:
                status = exc.code
                raw = exc.read()
                if status >= 500:
                    raise InfraiError("HTTP_ERROR", {"status": status}, status) from exc
                if status == 429 and attempt < 2:
                    retry_after = exc.headers.get("Retry-After")
                    time.sleep(float(retry_after) if retry_after else 2**attempt)
                    continue
            except URLError as exc:
                raise InfraiError("TRANSPORT_ERROR", str(exc.reason), 0) from exc
            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            return envelope
        raise InfraiError("RATE_LIMITED", {"status": 429}, 429)

    def list_sessions(self, user_id: str) -> tuple[Session, ...]:
        envelope = self._request("GET", f"/auth/session/list_for_user/{user_id}")
        sessions = envelope["data"]["items"]
        return tuple(Session(str(item["session_id"]), str(item.get("device", "unknown")), str(item.get("last_seen", ""))) for item in sessions)

    def revoke_session(self, session_id: str) -> None:
        self._request("POST", f"/auth/session/revoke/{session_id}", {"session_id": session_id})


def select_other_sessions(inventory: SessionInventory, current_session_id: str) -> tuple[Session, ...]:
    return tuple(session for session in inventory.sessions if session.session_id != current_session_id)


def api_key_from_environment() -> str:
    value = os.environ.get("INFRAI_API_KEY")
    if not value:
        raise RuntimeError("Set INFRAI_API_KEY before running the storefront script")
    return value
