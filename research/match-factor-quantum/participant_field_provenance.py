"""Fail-closed validator for per-field participant-history provenance."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Iterable


class ParticipantFieldProvenanceError(ValueError):
    """Raised when a participant feature lacks one exact valid evidence pair."""


_MISSING = object()


def _utc(value: Any, label: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ParticipantFieldProvenanceError(f"{label} must be ISO-8601.") from exc
    if parsed.tzinfo is None:
        raise ParticipantFieldProvenanceError(f"{label} must include a timezone.")
    return parsed.astimezone(timezone.utc)


def _tokens(path: str) -> list[str]:
    if not isinstance(path, str) or not path.startswith("/") or path == "/":
        raise ParticipantFieldProvenanceError("Feature paths must be non-root RFC 6901 JSON Pointers.")
    tokens = []
    for token in path[1:].split("/"):
        if re.search(r"~(?![01])", token):
            raise ParticipantFieldProvenanceError(f"Malformed JSON Pointer: {path}")
        tokens.append(token.replace("~1", "/").replace("~0", "~"))
    return tokens


def _resolve(document: Any, path: str) -> Any:
    current = document
    for token in _tokens(path):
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


def validate_participant_field_lineage(
    feature_values: dict[str, Any],
    evidence_rows: Iterable[dict[str, Any]],
    *,
    history_id: str,
    required_paths: Iterable[str],
    as_of_utc: str,
) -> dict[str, dict[str, Any]]:
    """Return one Primary value/provenance record for every requested feature.

    The Control payload value is never returned by the database. Its digest must
    equal the Primary digest, proving the exact field value passed QC at insert.
    """
    if not isinstance(feature_values, dict):
        raise ParticipantFieldProvenanceError("feature_values must be a JSON object.")
    cutoff = _utc(as_of_utc, "as_of_utc")
    paths = list(dict.fromkeys(str(path).strip() for path in required_paths))
    if not paths or any(not path for path in paths):
        raise ParticipantFieldProvenanceError("At least one required feature path is mandatory.")
    for path in paths:
        _tokens(path)

    by_path: dict[str, list[dict[str, Any]]] = {}
    for row in evidence_rows:
        if not isinstance(row, dict):
            raise ParticipantFieldProvenanceError("Every participant evidence row must be an object.")
        by_path.setdefault(str(row.get("field_path") or ""), []).append(row)

    required = {
        "evidence_id", "record_kind", "record_id", "canonical_event_key", "canonical_entity_key", "field_path", "field_group",
        "primary_payload_pointer", "control_payload_pointer",
        "primary_source_id", "primary_upstream_owner_id", "control_source_id", "control_upstream_owner_id",
        "primary_source_published_at_utc", "primary_source_updated_at_utc",
        "control_source_published_at_utc", "control_source_updated_at_utc",
        "primary_batch_id", "control_batch_id", "primary_assignment_id",
        "control_assignment_id", "primary_source_id", "primary_upstream_owner_id",
        "primary_rights_approved", "control_source_id", "control_upstream_owner_id",
        "control_rights_approved", "primary_source_url", "control_source_url",
        "primary_source_event_id", "control_source_event_id",
        "primary_retrieved_at_utc", "control_retrieved_at_utc",
        "qc_audit_id", "qc_status", "qc_checked_at_utc", "qc_expires_at_utc",
        "qc_policy_version", "qc_threshold_policy", "qc_sample_size",
        "qc_match_count", "qc_discrepancy_count",
        "qc_unresolved_material_discrepancies", "observed_at_utc",
        "ingested_at_utc", "as_of_utc", "field_value", "value_sha256",
        "control_value_sha256", "canonicalization_version",
    }
    result: dict[str, dict[str, Any]] = {}

    for path in paths:
        value = _resolve(feature_values, path)
        if value is _MISSING:
            raise ParticipantFieldProvenanceError(f"Required feature value is missing: {path}")
        candidates = by_path.get(path, [])
        if len(candidates) != 1:
            raise ParticipantFieldProvenanceError(
                f"{path} requires exactly one valid Primary/Control pair; found {len(candidates)}."
            )
        row = candidates[0]
        missing = required - set(row)
        if missing:
            raise ParticipantFieldProvenanceError(
                f"{path} evidence is incomplete: {sorted(missing)}"
            )
        if row["record_kind"] != "participant_history" or str(row["record_id"]) != str(history_id):
            raise ParticipantFieldProvenanceError(f"{path} evidence references another record type or history row.")
        if row["field_group"] != path:
            raise ParticipantFieldProvenanceError(f"{path} assignment/QC scope is not bound to the exact feature path.")
        for pointer_key in ("primary_payload_pointer", "control_payload_pointer"):
            _tokens(str(row[pointer_key]))
        for identity_key in (
            "primary_source_id", "primary_upstream_owner_id",
            "control_source_id", "control_upstream_owner_id",
        ):
            if not str(row.get(identity_key) or "").strip():
                raise ParticipantFieldProvenanceError(f"{path} has an empty {identity_key}.")
        if row["primary_source_id"] == row["control_source_id"]:
            raise ParticipantFieldProvenanceError(f"{path} Primary and Control source are identical.")
        if row["primary_upstream_owner_id"] == row["control_upstream_owner_id"]:
            raise ParticipantFieldProvenanceError(f"{path} Primary and Control share an upstream owner.")
        if row["primary_rights_approved"] is not True or row["control_rights_approved"] is not True:
            raise ParticipantFieldProvenanceError(f"{path} Primary or Control rights are not approved.")
        for key in (
            "evidence_id", "canonical_event_key", "canonical_entity_key",
            "field_group", "primary_payload_pointer", "control_payload_pointer",
            "primary_batch_id", "control_batch_id",
            "primary_assignment_id", "control_assignment_id", "qc_audit_id",
            "primary_source_url", "control_source_url",
            "primary_source_event_id", "control_source_event_id",
            "primary_source_participant_id", "control_source_participant_id", "qc_policy_version",
        ):
            if not str(row.get(key) or "").strip():
                raise ParticipantFieldProvenanceError(f"{path} has an empty {key}.")
        if row["primary_batch_id"] == row["control_batch_id"]:
            raise ParticipantFieldProvenanceError(f"{path} Primary and Control share an ingest batch.")
        if row["primary_assignment_id"] == row["control_assignment_id"]:
            raise ParticipantFieldProvenanceError(f"{path} Primary and Control share a role assignment.")
        if not str(row["primary_source_url"]).startswith("https://") or not str(row["control_source_url"]).startswith("https://"):
            raise ParticipantFieldProvenanceError(f"{path} source locators must use HTTPS.")

        policy = row["qc_threshold_policy"]
        if not isinstance(policy, dict):
            raise ParticipantFieldProvenanceError(f"{path} QC threshold policy is not an object.")
        minimum = policy.get("min_sample_size")
        maximum_rate = policy.get("max_discrepancy_rate")
        if isinstance(minimum, bool) or not isinstance(minimum, int) or minimum <= 0:
            raise ParticipantFieldProvenanceError(f"{path} QC minimum sample size is invalid.")
        if isinstance(maximum_rate, bool) or not isinstance(maximum_rate, (int, float)) or not 0 <= float(maximum_rate) <= 1:
            raise ParticipantFieldProvenanceError(f"{path} QC discrepancy threshold is invalid.")
        sample, matched, discrepancies, unresolved = (
            row["qc_sample_size"], row["qc_match_count"],
            row["qc_discrepancy_count"], row["qc_unresolved_material_discrepancies"],
        )
        if any(isinstance(v, bool) or not isinstance(v, int) for v in (sample, matched, discrepancies, unresolved)):
            raise ParticipantFieldProvenanceError(f"{path} QC counts must be integers.")
        if sample < minimum or sample <= 0 or matched < 0 or discrepancies < 0 or unresolved != 0:
            raise ParticipantFieldProvenanceError(f"{path} QC sample is incomplete or unresolved.")
        if matched + discrepancies != sample or discrepancies / sample > float(maximum_rate):
            raise ParticipantFieldProvenanceError(f"{path} QC counts or discrepancy rate fail policy.")
        if str(row["qc_status"]).casefold() != "pass":
            raise ParticipantFieldProvenanceError(f"{path} latest QC status is not pass.")

        checked = _utc(row["qc_checked_at_utc"], "qc_checked_at_utc")
        expires = _utc(row["qc_expires_at_utc"], "qc_expires_at_utc")
        observed = _utc(row["observed_at_utc"], "observed_at_utc")
        ingested = _utc(row["ingested_at_utc"], "ingested_at_utc")
        evidence_as_of = _utc(row["as_of_utc"], "as_of_utc")
        primary_retrieved = _utc(row["primary_retrieved_at_utc"], "primary_retrieved_at_utc")
        control_retrieved = _utc(row["control_retrieved_at_utc"], "control_retrieved_at_utc")
        if checked > cutoff or expires <= cutoff:
            raise ParticipantFieldProvenanceError(f"{path} QC was not valid at prediction cutoff.")
        if any(ts > cutoff for ts in (
            observed, ingested, evidence_as_of, primary_retrieved, control_retrieved,
        )):
            raise ParticipantFieldProvenanceError(f"{path} evidence was not available at prediction cutoff.")
        for key in (
            "primary_source_published_at_utc", "primary_source_updated_at_utc",
            "control_source_published_at_utc", "control_source_updated_at_utc",
        ):
            if row.get(key) is not None and _utc(row[key], key) > cutoff:
                raise ParticipantFieldProvenanceError(f"{path} {key} is after prediction cutoff.")

        if row["field_value"] != value:
            raise ParticipantFieldProvenanceError(f"{path} Primary snapshot differs from the requested feature.")
        primary_hash = str(row["value_sha256"]).lower()
        control_hash = str(row["control_value_sha256"]).lower()
        if not re.fullmatch(r"[0-9a-f]{64}", primary_hash) or not re.fullmatch(r"[0-9a-f]{64}", control_hash):
            raise ParticipantFieldProvenanceError(f"{path} has a malformed field digest.")
        if primary_hash != control_hash:
            raise ParticipantFieldProvenanceError(f"{path} Control digest does not match the Primary value.")
        if row["canonicalization_version"] != "postgres-jsonb-text-v1":
            raise ParticipantFieldProvenanceError(f"{path} uses an unsupported digest canonicalization.")
        result[path] = dict(row)

    return result
