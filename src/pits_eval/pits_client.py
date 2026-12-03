"""Minimal client for the existing PITS API (standard library only)."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid


def _send(request: urllib.request.Request, timeout: float) -> dict:
    started = time.perf_counter()
    status, body = None, b""
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status, body = response.status, response.read()
    except urllib.error.HTTPError as exc:
        status, body = exc.code, exc.read()
    except (urllib.error.URLError, TimeoutError) as exc:
        return {"http_status": None, "error": str(exc), "json": None,
                "latency_s": round(time.perf_counter() - started, 3)}
    try:
        parsed = json.loads(body)
    except json.JSONDecodeError:
        parsed = None
    return {"http_status": status, "error": None, "json": parsed,
            "latency_s": round(time.perf_counter() - started, 3)}


def _multipart(field: str, filename: str, content: bytes) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    head = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{filename}\"\r\n"
            f"Content-Type: application/octet-stream\r\n\r\n").encode()
    return head + content + f"\r\n--{boundary}--\r\n".encode(), f"multipart/form-data; boundary={boundary}"


def verify_by_hash(base_url: str, sha256_hex: str, timeout: float = 60.0) -> dict:
    return _send(urllib.request.Request(f"{base_url.rstrip('/')}/verify/{sha256_hex}",
                                        headers={"User-Agent": "pits-eval/0.1"}), timeout)


def verify_by_file(base_url: str, filename: str, content: bytes, timeout: float = 60.0) -> dict:
    body, content_type = _multipart("file", filename, content)
    request = urllib.request.Request(f"{base_url.rstrip('/')}/verify", data=body, method="POST",
                                     headers={"Content-Type": content_type, "User-Agent": "pits-eval/0.1"})
    return _send(request, timeout)


def keycloak_token(token_url: str, client_id: str, client_secret: str, username: str, password: str,
                   timeout: float = 30.0) -> str:
    data = urllib.parse.urlencode({"grant_type": "password", "client_id": client_id,
                                   "client_secret": client_secret, "username": username,
                                   "password": password}).encode()
    result = _send(urllib.request.Request(token_url, data=data, method="POST"), timeout)
    if not result["json"] or "access_token" not in result["json"]:
        raise RuntimeError(f"token request failed: HTTP {result['http_status']} {result['error']}")
    return result["json"]["access_token"]


def register(base_url: str, token: str, filename: str, content: bytes, timeout: float = 120.0) -> dict:
    body, content_type = _multipart("file", filename, content)
    request = urllib.request.Request(f"{base_url.rstrip('/')}/register", data=body, method="POST",
                                     headers={"Content-Type": content_type, "Authorization": f"Bearer {token}",
                                              "User-Agent": "pits-eval/0.1"})
    return _send(request, timeout)