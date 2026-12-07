"""Server-side client for the protected Supabase MFQ archive Edge Function.

The shared key is read only from the Render environment. It is never written to
logs, responses, repository files or browser code.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

TIMEOUT_SECONDS = 15
MAX_RESPONSE_BYTES = 64_000


class ArchiveClientError(RuntimeError):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


def archive_configured() -> bool:
    return bool(
        os.environ.get("MFQ_ARCHIVE_URL", "").strip()
        and os.environ.get("MFQ_ARCHIVE_KEY", "").strip()
    )


def archive_call(action: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    url = os.environ.get("MFQ_ARCHIVE_URL", "").strip()
    secret = os.environ.get("MFQ_ARCHIVE_KEY", "").strip()
    if not url or not secret:
        raise ArchiveClientError("Supabase archive is not configured on this service", 503)
    if action not in {"health", "prediction", "odds", "settlement", "validate_sources"}:
        raise ArchiveClientError("Unsupported archive action", 422)
    body = json.dumps(
        {"action": action, "payload": payload or {}},
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    ).encode("utf-8")
    if len(body) > 256_000:
        raise ArchiveClientError("Archive request exceeds 256 KB", 413)
    request = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-MFQ-Archive-Key": secret,
            "User-Agent": "MFQ-Sports-Intelligence/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise ArchiveClientError("Supabase archive response exceeded safety limit", 502)
            result = json.loads(raw.decode("utf-8"))
            if not isinstance(result, dict):
                raise ArchiveClientError("Unexpected Supabase archive response", 502)
            return result
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read(MAX_RESPONSE_BYTES).decode("utf-8")
            detail = json.loads(raw).get("error", "Supabase archive rejected the request")
        except Exception:
            detail = "Supabase archive rejected the request"
        status = exc.code if exc.code in {400, 401, 413, 422, 429} else 502
        raise ArchiveClientError(str(detail)[:500], status) from exc
    except urllib.error.URLError as exc:
        raise ArchiveClientError(f"Supabase archive connection failed: {exc.reason}", 502) from exc
    except (TimeoutError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ArchiveClientError("Supabase archive response could not be read", 502) from exc
