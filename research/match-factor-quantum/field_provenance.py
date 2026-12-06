"""Fail-closed validation for field-level provenance supplied by verified readers.

This is an application contract, not a substitute for database-side foreign-key,
rights, assignment, append-only, or checksum enforcement. It intentionally
rejects legacy parent-row provenance without explicit per-field lineage.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any, Iterable


class FieldProvenanceError(ValueError):
    """Raised when a requested feature lacks complete field-level provenance."""


_MISSING = object()


def _utc(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise FieldProvenanceError(f"{field} is required.")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise FieldProvenanceError(f"{field} must be ISO-8601.") from exc
    if parsed.tzinfo is None:
        raise FieldProvenanceError(f"{field} must include a timezone.")
    return parsed.astimezone(timezone.utc)


def _pointer_tokens(path: str) -> list[str]:
    """Decode an RFC 6901 JSON Pointer, rejecting malformed escape sequences."""
    if not isinstance(path, str) or not path.startswith("/") or path == "/":
        raise FieldProvenanceError("Feature paths must be non-root JSON Pointers.")
    tokens = path[1:].split("/")
    decoded: list[str] = []
    for token in tokens:
        if re.search(r"~(?![01])", token):
            raise FieldProvenanceError(f"Invalid JSON Pointer escape in {path}.")
        decoded.append(token.replace("~1", "/").replace("~0", "~"))
    return decoded


def _resolve_pointer(document: dict[str, Any], path: str) -> Any:
    """Resolve a JSON Pointer against nested JSON, with flat-map compatibility."""
    tokens = _pointer_tokens(path)
    if path in document:
        return document[path]

    current: Any = document
    for token in tokens:
        if isinstance(current, dict):
            current = current.get(token, _MISSING)
        elif isinstance(current, list):
            if token == "0":
                index = 0
            elif re.fullmatch(r"[1-9][0-9]*", token):
                index = int(token)
            else:
                return _MISSING
            current = current[index] if index < len(current) else _MISSING
        else:
            return _MISSING
        if current is _MISSING:
            return _MISSING
    return current


def canonical_value_sha256(value: Any) -> str:
    """Hash a deterministic JSON representation of a feature value."""
    try:
        payload = json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise FieldProvenanceError("Feature value is not canonical JSON.") from exc
    return hashlib.sha256(payload).hexdigest()


def validate_feature_lineage(
    feature_values: dict[str, Any],
    lineage_records: Iterable[dict[str, Any]],
    *,
    required_paths: Iterable[str],
    as_of_utc: str,
) -> dict[str, dict[str, Any]]:
    """Return one valid Primary lineage record per requested feature JSON path.

    A QC pass is scoped to the exact field_group and must already exist and be
    unexpired at as_of_utc. Control is validation evidence only, never a feature.
    """
    if not isinstance(feature_values, dict):
        raise FieldProvenanceError("feature_values must be an object.")
    cutoff = _utc(as_of_utc, "as_of_utc")
    paths = list(dict.fromkeys(str(path).strip() for path in required_paths))
    if not paths:
        raise FieldProvenanceError("At least one canonical JSON Pointer path is required.")
    for path in paths:
        _pointer_tokens(path)

    by_path: dict[str, list[dict[str, Any]]] = {}
    for record in lineage_records:
        if not isinstance(record, dict):
            raise FieldProvenanceError("Every lineage record must be an object.")
        path = str(record.get("field_path") or "").strip()
        by_path.setdefault(path, []).append(record)

    result: dict[str, dict[str, Any]] = {}
    required = {
        "record_kind", "record_id", "field_group", "primary_assignment_id",
        "control_assignment_id", "primary_source_id", "primary_upstream_owner_id",
        "primary_rights_approved", "control_source_id", "control_upstream_owner_id",
        "control_rights_approved", "qc_audit_id", "qc_status", "qc_checked_at_utc",
        "qc_expires_at_utc", "qc_policy_version", "qc_threshold_policy",
        "qc_sample_size", "qc_match_count", "qc_discrepancy_count",
        "qc_unresolved_material_discrepancies", "observed_at_utc", "ingested_at_utc",
        "as_of_utc", "value_sha256", "field_value", "canonicalization_version",
        "lineage_id",
    }

    for path in paths:
        value = _resolve_pointer(feature_values, path)
        if value is _MISSING:
            raise FieldProvenanceError(f"Required feature value is missing: {path}")
        candidates = by_path.get(path, [])
        if len(candidates) != 1:
            raise FieldProvenanceError(
                f"{path} requires exactly one resolved Primary lineage record; found {len(candidates)}."
            )
        row = candidates[0]
        missing = required - set(row)
        if missing:
            raise FieldProvenanceError(f"{path} lineage is incomplete: {sorted(missing)}")

        if row["record_kind"] != "event_fact":
            raise FieldProvenanceError(
                f"{path} record kind is not enabled for verified reads; participant-history "
                "requires explicit per-field upstream attribution."
            )

        for key in ("lineage_id", "record_id", "field_group", "primary_assignment_id",
                    "control_assignment_id", "primary_source_id", "primary_upstream_owner_id",
                    "control_source_id", "control_upstream_owner_id", "qc_audit_id",
                    "qc_policy_version"):
            if not str(row.get(key) or "").strip():
                raise FieldProvenanceError(f"{path} has an empty {key}.")

        if row["primary_source_id"] == row["control_source_id"]:
            raise FieldProvenanceError(f"{path} cannot use the Primary as its own Control.")
        if row["primary_upstream_owner_id"] == row["control_upstream_owner_id"]:
            raise FieldProvenanceError(f"{path} Primary and Control share an upstream owner.")
        if row["primary_rights_approved"] is not True:
            raise FieldProvenanceError(f"{path} Primary rights are not approved.")
        if row["control_rights_approved"] is not True:
            raise FieldProvenanceError(f"{path} Control rights are not approved for QC.")

        policy = row["qc_threshold_policy"]
        if not isinstance(policy, dict):
            raise FieldProvenanceError(f"{path} QC threshold policy must be an object.")
        minimum = policy.get("min_sample_size")
        maximum_rate = policy.get("max_discrepancy_rate")
        if isinstance(minimum, bool) or not isinstance(minimum, int) or minimum <= 0:
            raise FieldProvenanceError(f"{path} QC minimum sample size is invalid.")
        if isinstance(maximum_rate, bool) or not isinstance(maximum_rate, (int, float)):
            raise FieldProvenanceError(f"{path} QC maximum discrepancy rate is invalid.")
        if not 0 <= float(maximum_rate) <= 1:
            raise FieldProvenanceError(f"{path} QC maximum discrepancy rate is outside [0, 1].")

        sample = row["qc_sample_size"]
        matched = row["qc_match_count"]
        discrepancies = row["qc_discrepancy_count"]
        unresolved = row["qc_unresolved_material_discrepancies"]
        counts = (sample, matched, discrepancies, unresolved)
        if any(isinstance(v, bool) or not isinstance(v, int) for v in counts):
            raise FieldProvenanceError(f"{path} QC counts must be integers.")
        if sample < minimum or sample <= 0 or matched < 0 or discrepancies < 0 or unresolved != 0:
            raise FieldProvenanceError(f"{path} QC sample is incomplete or has unresolved discrepancies.")
        if matched + discrepancies != sample:
            raise FieldProvenanceError(f"{path} QC denominator does not reconcile.")
        if discrepancies / sample > float(maximum_rate):
            raise FieldProvenanceError(f"{path} QC discrepancy rate exceeds its threshold.")
        if str(row["qc_status"]).casefold() != "pass":
            raise FieldProvenanceError(f"{path} latest QC status is not pass.")

        checked = _utc(row["qc_checked_at_utc"], "qc_checked_at_utc")
        expires = _utc(row["qc_expires_at_utc"], "qc_expires_at_utc")
        observed = _utc(row["observed_at_utc"], "observed_at_utc")
        ingested = _utc(row["ingested_at_utc"], "ingested_at_utc")
        evidence_as_of = _utc(row["as_of_utc"], "as_of_utc")
        if checked > cutoff or expires <= cutoff:
            raise FieldProvenanceError(f"{path} QC was not valid at prediction cutoff.")
        if observed > cutoff or ingested > cutoff or evidence_as_of > cutoff:
            raise FieldProvenanceError(f"{path} lineage was not available at prediction cutoff.")
        for optional_time in ("source_published_at_utc", "source_updated_at_utc"):
            if row.get(optional_time) is not None and _utc(row[optional_time], optional_time) > cutoff:
                raise FieldProvenanceError(f"{path} {optional_time} is after prediction cutoff.")

        # The database trigger computes the digest over PostgreSQL's own
        # jsonb::text representation. Python json.dumps is not byte-compatible
        # with that representation, so the adapter checks the DB-snapshotted
        # field value and digest contract rather than recomputing a false match.
        if row["field_value"] != value:
            raise FieldProvenanceError(f"{path} feature value differs from the database lineage snapshot.")
        digest = str(row["value_sha256"]).lower()
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise FieldProvenanceError(f"{path} database SHA-256 digest is malformed.")
        if row["canonicalization_version"] != "postgres-jsonb-text-v1":
            raise FieldProvenanceError(f"{path} uses an unsupported database hash canonicalization.")
        result[path] = dict(row)

    return result
