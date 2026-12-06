"""Dry-run validation for source-specific participant-history payload pairs.

This module never connects to Supabase and never writes data. It validates the
shape and agreement of two source payloads, then emits a sanitized preflight
report. Database rights, assignments, QC freshness and as-of eligibility must
still be rechecked by the server-side insert trigger.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


DIRECTIONS = (
    "NHL",
    "NBA",
    "KHL",
    "FOOTBALL",
    "TENNIS",
    "AMERICAN_FOOTBALL",
    "VOLLEYBALL",
    "MLB",
)
DIRECTION_BY_SPORT_CODE = {
    "NHL": "NHL",
    "NBA": "NBA",
    "KHL": "KHL",
    "FOOTBALL": "FOOTBALL",
    "TENNIS": "TENNIS",
    "AMERICAN_FOOTBALL": "AMERICAN_FOOTBALL",
    "NFL": "AMERICAN_FOOTBALL",
    "NCAA_FOOTBALL": "AMERICAN_FOOTBALL",
    "VOLLEYBALL": "VOLLEYBALL",
    "MLB": "MLB",
}
SUPPORTED_SPORT_CODES = frozenset(DIRECTION_BY_SPORT_CODE)
MAX_PAYLOAD_BYTES = 10 * 1024 * 1024
MAX_FIELD_PATHS = 64
_POINTER_TOKEN_RE = re.compile(r"~(?:0|1)")


class ParticipantIngestPreflightError(ValueError):
    """Raised when a source pair cannot safely proceed to database validation."""


def _uuid(value: Any, label: str) -> str:
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ParticipantIngestPreflightError(f"{label} must be a UUID.") from exc


def _timestamp(value: Any, label: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ParticipantIngestPreflightError(f"{label} must be an ISO-8601 timestamp.") from exc
    if parsed.tzinfo is None:
        raise ParticipantIngestPreflightError(f"{label} must include a timezone.")
    return parsed.astimezone(timezone.utc)


def _https_url(value: Any, label: str) -> str:
    url = str(value or "").strip()
    try:
        parts = urlsplit(url)
        hostname = parts.hostname
        _ = parts.port
    except ValueError as exc:
        raise ParticipantIngestPreflightError(f"{label} must be a valid HTTPS URL.") from exc
    if parts.scheme != "https" or not hostname or parts.username or parts.password:
        raise ParticipantIngestPreflightError(f"{label} must be an HTTPS URL without embedded credentials.")
    return url


def _source_url_origin(value: str) -> str:
    """Expose only the publisher origin; paths and query strings may contain private tokens."""
    parts = urlsplit(value)
    hostname = (parts.hostname or "").lower()
    if ":" in hostname and not hostname.startswith("["):
        hostname = f"[{hostname}]"
    port = f":{parts.port}" if parts.port is not None else ""
    return f"https://{hostname}{port}"


def _pointer_tokens(pointer: str) -> list[str]:
    if not isinstance(pointer, str) or not pointer or not pointer.startswith("/"):
        raise ParticipantIngestPreflightError("Feature and payload paths must be non-root RFC 6901 JSON Pointers.")
    tokens = pointer[1:].split("/")
    for token in tokens:
        if "~" in token and not _POINTER_TOKEN_RE.search(token):
            raise ParticipantIngestPreflightError(f"Malformed JSON Pointer escape in {pointer}.")
        # Every tilde must begin one valid RFC 6901 escape.
        if re.search(r"~(?![01])", token):
            raise ParticipantIngestPreflightError(f"Malformed JSON Pointer escape in {pointer}.")
    return [token.replace("~1", "/").replace("~0", "~") for token in tokens]


def _resolve_pointer(document: Any, pointer: str) -> Any:
    current = document
    for token in _pointer_tokens(pointer):
        if isinstance(current, dict):
            if token not in current:
                raise ParticipantIngestPreflightError(f"Payload is missing pointer {pointer}.")
            current = current[token]
        elif isinstance(current, list):
            if not token.isdigit() or (len(token) > 1 and token.startswith("0")):
                raise ParticipantIngestPreflightError(f"Invalid array index in JSON Pointer {pointer}.")
            index = int(token)
            if index >= len(current):
                raise ParticipantIngestPreflightError(f"Array index is out of range in JSON Pointer {pointer}.")
            current = current[index]
        else:
            raise ParticipantIngestPreflightError(f"JSON Pointer {pointer} traverses a scalar value.")
    return current


def _jsonb_equal(left: Any, right: Any) -> bool:
    """Compare JSON values with PostgreSQL JSONB-like numeric and type semantics."""
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    numeric_types = (int, float, Decimal)
    if isinstance(left, numeric_types) and isinstance(right, numeric_types):
        return Decimal(str(left)) == Decimal(str(right))
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(_jsonb_equal(left[key], right[key]) for key in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(_jsonb_equal(a, b) for a, b in zip(left, right))
    return left == right


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject duplicate keys instead of silently accepting the last provider value."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ParticipantIngestPreflightError(f"Duplicate JSON object key {key!r} is not allowed.")
        result[key] = value
    return result


def _decode_json_document(raw: bytes, label: str) -> Any:
    if not isinstance(raw, bytes) or not raw:
        raise ParticipantIngestPreflightError(f"{label} must be non-empty raw UTF-8 JSON bytes.")
    if len(raw) > MAX_PAYLOAD_BYTES:
        raise ParticipantIngestPreflightError(f"{label} exceeds the 10 MiB preflight limit.")
    try:
        return json.loads(
            raw.decode("utf-8"),
            parse_float=Decimal,
            object_pairs_hook=_unique_json_object,
            parse_constant=lambda constant: (_ for _ in ()).throw(
                ParticipantIngestPreflightError(f"Non-standard JSON numeric constant {constant} is not allowed.")
            ),
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ParticipantIngestPreflightError(f"{label} must be valid UTF-8 JSON.") from exc


def _decode_payload(raw: bytes, label: str) -> dict[str, Any]:
    value = _decode_json_document(raw, f"{label} payload")
    if not isinstance(value, dict):
        raise ParticipantIngestPreflightError(f"{label} payload root must be a JSON object.")
    return value


def preflight_participant_history_pair(
    primary_payload: bytes,
    control_payload: bytes,
    manifest: dict[str, Any],
    field_paths: list[str],
) -> dict[str, Any]:
    """Validate a Primary/Control payload pair and return a sanitized dry-run report."""
    if not isinstance(manifest, dict):
        raise ParticipantIngestPreflightError("manifest must be a JSON object.")

    sport = str(manifest.get("sport") or "").strip().upper()
    if sport not in SUPPORTED_SPORT_CODES:
        raise ParticipantIngestPreflightError(f"Unsupported Match-Factor sport code: {sport}.")
    competition = str(manifest.get("competition") or "").strip()
    if not competition:
        raise ParticipantIngestPreflightError("competition is required.")

    history_id = _uuid(manifest.get("history_id"), "history_id")
    qc_audit_id = _uuid(manifest.get("qc_audit_id"), "qc_audit_id")
    canonical_event_key = str(manifest.get("canonical_event_key") or "").strip()
    canonical_entity_key = str(manifest.get("canonical_entity_key") or "").strip()
    if not canonical_event_key or not canonical_entity_key:
        raise ParticipantIngestPreflightError("canonical event and entity keys are mandatory.")
    as_of = _timestamp(manifest.get("as_of_utc"), "as_of_utc")

    if not isinstance(field_paths, list) or not 1 <= len(field_paths) <= MAX_FIELD_PATHS:
        raise ParticipantIngestPreflightError("field_paths must contain 1-64 feature paths.")
    if any(not isinstance(path, str) for path in field_paths) or len(set(field_paths)) != len(field_paths):
        raise ParticipantIngestPreflightError("field_paths must be unique strings.")
    for path in field_paths:
        _pointer_tokens(path)

    primary_meta = manifest.get("primary")
    control_meta = manifest.get("control")
    if not isinstance(primary_meta, dict) or not isinstance(control_meta, dict):
        raise ParticipantIngestPreflightError("primary and control source metadata are mandatory.")

    normalized: dict[str, dict[str, Any]] = {}
    for role, metadata in (("primary", primary_meta), ("control", control_meta)):
        normalized[role] = {
            "source_id": _uuid(metadata.get("source_id"), f"{role}.source_id"),
            "upstream_owner_id": _uuid(metadata.get("upstream_owner_id"), f"{role}.upstream_owner_id"),
            "assignment_id": _uuid(metadata.get("assignment_id"), f"{role}.assignment_id"),
            "rights_review_id": metadata.get("rights_review_id"),
            "source_url": _https_url(metadata.get("source_url"), f"{role}.source_url"),
            "source_event_id": str(metadata.get("source_event_id") or "").strip(),
            "source_participant_id": str(metadata.get("source_participant_id") or "").strip(),
            "source_published_at_utc": _timestamp(
                metadata.get("source_published_at_utc"), f"{role}.source_published_at_utc"
            ),
            "source_updated_at_utc": _timestamp(
                metadata.get("source_updated_at_utc"), f"{role}.source_updated_at_utc"
            ),
            "field_pointers": metadata.get("field_pointers") or {},
        }
        review_id = normalized[role]["rights_review_id"]
        if not isinstance(review_id, int) or isinstance(review_id, bool) or review_id <= 0:
            raise ParticipantIngestPreflightError(f"{role}.rights_review_id must be a positive integer.")
        if not normalized[role]["source_event_id"] or not normalized[role]["source_participant_id"]:
            raise ParticipantIngestPreflightError(f"{role} source event and participant IDs are required.")
        if normalized[role]["source_updated_at_utc"] < normalized[role]["source_published_at_utc"]:
            raise ParticipantIngestPreflightError(f"{role} update timestamp precedes its publication timestamp.")
        if normalized[role]["source_published_at_utc"] > as_of or normalized[role]["source_updated_at_utc"] > as_of:
            raise ParticipantIngestPreflightError(f"{role} publisher timestamps are later than the as-of cutoff.")
        if not isinstance(normalized[role]["field_pointers"], dict):
            raise ParticipantIngestPreflightError(f"{role}.field_pointers must be an object.")

    for identity in ("source_id", "upstream_owner_id", "assignment_id"):
        if normalized["primary"][identity] == normalized["control"][identity]:
            raise ParticipantIngestPreflightError(f"Primary and Control must have distinct {identity} values.")
    if normalized["primary"]["rights_review_id"] == normalized["control"]["rights_review_id"]:
        raise ParticipantIngestPreflightError("Primary and Control must reference separate rights reviews.")

    primary_doc = _decode_payload(primary_payload, "Primary")
    control_doc = _decode_payload(control_payload, "Control")
    primary_hash = hashlib.sha256(primary_payload).hexdigest()
    control_hash = hashlib.sha256(control_payload).hexdigest()

    checked_fields: list[dict[str, Any]] = []
    for field_path in field_paths:
        primary_pointer = normalized["primary"]["field_pointers"].get(field_path, field_path)
        control_pointer = normalized["control"]["field_pointers"].get(field_path, field_path)
        if not isinstance(primary_pointer, str) or not isinstance(control_pointer, str):
            raise ParticipantIngestPreflightError(f"Payload pointers for {field_path} must be strings.")
        primary_value = _resolve_pointer(primary_doc, primary_pointer)
        control_value = _resolve_pointer(control_doc, control_pointer)
        if not _jsonb_equal(primary_value, control_value):
            raise ParticipantIngestPreflightError(
                f"Primary/Control values disagree for feature path {field_path}."
            )
        checked_fields.append({
            "field_path": field_path,
            "field_group": field_path,
            "primary_payload_pointer": primary_pointer,
            "control_payload_pointer": control_pointer,
            "comparison": "exact_json_value_match",
            "value_type": type(primary_value).__name__,
        })

    return {
        "status": "preflight_passed",
        "mode": "dry_run_only",
        "sport": sport,
        "direction": DIRECTION_BY_SPORT_CODE[sport],
        "competition": competition,
        "history_id": history_id,
        "canonical_event_key": canonical_event_key,
        "canonical_entity_key": canonical_entity_key,
        "as_of_utc": as_of.isoformat(),
        "qc_audit_id": qc_audit_id,
        "primary": {
            "source_id": normalized["primary"]["source_id"],
            "upstream_owner_id": normalized["primary"]["upstream_owner_id"],
            "assignment_id": normalized["primary"]["assignment_id"],
            "rights_review_id": normalized["primary"]["rights_review_id"],
            "source_url_origin": _source_url_origin(normalized["primary"]["source_url"]),
            "source_event_id": normalized["primary"]["source_event_id"],
            "source_participant_id": normalized["primary"]["source_participant_id"],
            "source_published_at_utc": normalized["primary"]["source_published_at_utc"].isoformat(),
            "source_updated_at_utc": normalized["primary"]["source_updated_at_utc"].isoformat(),
            "raw_payload_sha256": primary_hash,
        },
        "control": {
            "source_id": normalized["control"]["source_id"],
            "upstream_owner_id": normalized["control"]["upstream_owner_id"],
            "assignment_id": normalized["control"]["assignment_id"],
            "rights_review_id": normalized["control"]["rights_review_id"],
            "source_url_origin": _source_url_origin(normalized["control"]["source_url"]),
            "source_event_id": normalized["control"]["source_event_id"],
            "source_participant_id": normalized["control"]["source_participant_id"],
            "source_published_at_utc": normalized["control"]["source_published_at_utc"].isoformat(),
            "source_updated_at_utc": normalized["control"]["source_updated_at_utc"].isoformat(),
            "raw_payload_sha256": control_hash,
        },
        "fields_checked": checked_fields,
        "field_count": len(checked_fields),
        "database_validation": "not_run",
        "rights_and_assignments": "must_be_rechecked_by_database_triggers",
        "control_payload_values_persisted": False,
        "write_performed": False,
        "model_eligible": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Dry-run participant-history Primary/Control payload preflight")
    parser.add_argument("--primary-payload", required=True, type=Path)
    parser.add_argument("--control-payload", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--field-paths", required=True, type=Path,
                        help="UTF-8 JSON file containing an array of canonical feature JSON Pointers")
    args = parser.parse_args()
    try:
        manifest = _decode_json_document(args.manifest.read_bytes(), "Manifest")
        field_paths = _decode_json_document(args.field_paths.read_bytes(), "Field-path document")
        report = preflight_participant_history_pair(
            args.primary_payload.read_bytes(),
            args.control_payload.read_bytes(),
            manifest,
            field_paths,
        )
    except (OSError, json.JSONDecodeError, ParticipantIngestPreflightError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
