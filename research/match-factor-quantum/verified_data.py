"""Fail-closed readers for primary-source participant and score history with independent QC.

Participant history uses mfq.verified_entity_match_history through the dedicated
participant RPC. Score-only history uses mfq.verified_score_history through a
separate RPC. Neither reader accesses raw tables or falls back to SQLite,
raw observations, or provider-specific IDs.
The caller must supply server-side service-role credentials; never ship these
credentials to a browser, mobile client, CSV, or source-control repository.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import date, datetime, time, timezone
from typing import Any

SUPPORTED_SPORTS = {
    "NHL", "NBA", "KHL", "FOOTBALL", "TENNIS",
    "AMERICAN_FOOTBALL", "NFL", "NCAA_FOOTBALL", "VOLLEYBALL", "MLB",
}
PARTICIPANT_RPC = "mfq_verified_history"
SCORE_RPC = "mfq_verified_score_history"
RPC = PARTICIPANT_RPC
PAGE_SIZE = 500
REQUIRED_FIELDS = {
    "sport", "competition", "season", "match_id", "match_date",
    "entity_type", "entity_name", "opponent_name", "result", "score",
    "stats", "lineup_context", "latest_collected_at_utc",
    "primary_source_id", "primary_upstream_owner_id", "primary_rights_approved",
    "control_source_id", "control_upstream_owner_id", "control_rights_approved",
    "qc_audit_id", "qc_status", "qc_checked_at_utc", "qc_expires_at_utc",
    "qc_policy_version", "qc_threshold_policy", "qc_sample_size", "qc_match_count", "qc_discrepancy_count",
    "canonical_event_key", "canonical_entity_key",
}


class VerifiedDataError(RuntimeError):
    """Raised when verified data cannot be retrieved or fails its contract."""


def _validate_primary_control(row: dict, *, as_of_utc: str | None = None) -> None:
    from pathlib import Path
    import importlib.util
    module_path = Path(__file__).resolve().with_name("source_quality.py")
    spec = importlib.util.spec_from_file_location("mfq_source_quality_adapter", module_path)
    if spec is None or spec.loader is None:
        raise VerifiedDataError("Primary/control quality validator is unavailable.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        module.validate_primary_control_provenance(row, as_of_utc=as_of_utc)
    except module.SourceQualityError as exc:
        raise VerifiedDataError(str(exc)) from exc


def _credentials() -> tuple[str, str]:
    url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not url or not key:
        raise VerifiedDataError(
            "Verified data unavailable: SUPABASE_URL and "
            "SUPABASE_SERVICE_ROLE_KEY must be configured server-side."
        )
    if not url.startswith("https://"):
        raise VerifiedDataError("SUPABASE_URL must use HTTPS.")
    return url, key


def _validate_row(
    row: Any, sport: str, before_date: str | None = None, *, as_of_utc: str | None = None
) -> dict:
    if not isinstance(row, dict):
        raise VerifiedDataError("Verified view returned a non-object row.")
    missing = REQUIRED_FIELDS - set(row)
    if missing:
        raise VerifiedDataError(
            f"Verified view row is missing required fields: {sorted(missing)}"
        )
    if str(row["sport"]).upper() != sport:
        raise VerifiedDataError("Verified view returned a row for another sport.")
    _validate_primary_control(row, as_of_utc=as_of_utc)
    if not str(row["canonical_event_key"] or "").strip():
        raise VerifiedDataError("Missing canonical_event_key.")
    if not str(row["canonical_entity_key"] or "").strip():
        raise VerifiedDataError("Missing canonical_entity_key.")
    if row["entity_type"] not in {"team", "player"}:
        raise VerifiedDataError("Verified row has an unsupported entity_type.")
    if any(not str(row[field] or "").strip() for field in (
        "competition", "match_id", "entity_name", "opponent_name", "result", "score",
        "canonical_event_key", "canonical_entity_key",
    )):
        raise VerifiedDataError("Verified row lacks required event, participant or result data.")
    if not isinstance(row["stats"], dict) or not isinstance(row["lineup_context"], dict):
        raise VerifiedDataError("Verified row stats and lineup_context must be JSON objects.")
    try:
        event_date = date.fromisoformat(str(row["match_date"])[:10])
    except (TypeError, ValueError) as exc:
        raise VerifiedDataError("Verified row has an invalid match_date.") from exc
    if before_date is not None:
        cutoff = date.fromisoformat(before_date)
        if event_date >= cutoff:
            raise VerifiedDataError("Verified row is not strictly before the target date.")
        try:
            collected = datetime.fromisoformat(
                str(row["latest_collected_at_utc"]).replace("Z", "+00:00")
            )
        except (TypeError, ValueError) as exc:
            raise VerifiedDataError("Verified row has an invalid collection timestamp.") from exc
        if collected.tzinfo is None:
            raise VerifiedDataError("Collection timestamps must include a timezone.")
        cutoff_utc = datetime.combine(cutoff, time.min, tzinfo=timezone.utc)
        if collected.astimezone(timezone.utc) >= cutoff_utc:
            raise VerifiedDataError("Verified data was collected on/after the target date.")
    return row


def _normalize_entity_keys(entity_keys: list[str] | None) -> list[str] | None:
    if entity_keys is None:
        return None
    selected = list(dict.fromkeys(str(value or "").strip() for value in entity_keys))
    if not 1 <= len(selected) <= 4 or any(not key for key in selected):
        raise ValueError("entity_keys must contain between one and four non-empty canonical keys.")
    return selected


def _load_rpc_rows(
    rpc_name: str,
    sport: str,
    before_date: str,
    *,
    page_size: int = PAGE_SIZE,
    entity_keys: list[str] | None = None,
    filter_entity_keys_locally: bool = False,
    as_of_utc: str | None = None,
) -> list[dict]:
    sport = sport.upper().strip()
    if sport not in SUPPORTED_SPORTS:
        raise ValueError(f"Unsupported Match-Factor sport: {sport}")
    cutoff = date.fromisoformat(before_date).isoformat()
    if not 1 <= page_size <= 1000:
        raise ValueError("page_size must be between 1 and 1000")
    selected_keys = _normalize_entity_keys(entity_keys)
    if rpc_name in {PARTICIPANT_RPC, SCORE_RPC} and as_of_utc is None:
        raise ValueError("as_of_utc is required for point-in-time participant history.")

    base_url, key = _credentials()
    endpoint = f"{base_url}/rest/v1/rpc/{rpc_name}"
    body_payload = {"p_sport": sport, "p_before_date": cutoff}
    if as_of_utc is not None:
        try:
            as_of = datetime.fromisoformat(as_of_utc.replace("Z", "+00:00"))
        except (AttributeError, TypeError, ValueError) as exc:
            raise ValueError("as_of_utc must be a valid ISO-8601 timestamp.") from exc
        if as_of.tzinfo is None:
            raise ValueError("as_of_utc must include a timezone.")
        body_payload["p_as_of_utc"] = as_of.astimezone(timezone.utc).isoformat()
    if selected_keys is not None and not filter_entity_keys_locally:
        body_payload["p_entity_keys"] = selected_keys
    body = json.dumps(body_payload).encode("utf-8")
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Range-Unit": "items",
    }

    output: list[dict] = []
    offset = 0
    while True:
        request = urllib.request.Request(
            endpoint,
            data=body,
            headers={**headers, "Range": f"{offset}-{offset + page_size - 1}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read(500).decode("utf-8", errors="replace")
            raise VerifiedDataError(
                f"Verified Supabase view request failed (HTTP {exc.code}). "
                "Check that the public RPC exists and service_role EXECUTE "
                f"access is configured. Details: {detail}"
            ) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise VerifiedDataError("Verified Supabase view is unreachable.") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise VerifiedDataError("Verified Supabase view returned invalid JSON.") from exc

        if not isinstance(payload, list):
            raise VerifiedDataError("Verified Supabase view did not return a JSON array.")
        checked = [_validate_row(row, sport, cutoff, as_of_utc=as_of_utc) for row in payload]
        if selected_keys is not None and filter_entity_keys_locally:
            allowed = set(selected_keys)
            checked = [row for row in checked if row["canonical_entity_key"] in allowed]
        output.extend(checked)
        if len(payload) < page_size:
            break
        offset += page_size

    return output


def load_verified_history(
    sport: str,
    before_date: str,
    *,
    page_size: int = PAGE_SIZE,
    entity_keys: list[str] | None = None,
    as_of_utc: str | None = None,
) -> list[dict]:
    """Fail closed: participant stats lack explicit per-field upstream lineage.

    The legacy participant RPC returns parent rows whose single source_id can
    cover mixed-owner stats and lineup_context. Do not expose those fields to
    model features until the field-specific lineage ingestion contract exists.
    """
    raise VerifiedDataError(
        "Detailed participant history is withheld: each requested statistic and "
        "lineup field must have explicit upstream-owner lineage. The legacy "
        "parent-row source label is insufficient; no raw or SQLite fallback is allowed."
    )


def load_verified_score_history(
    sport: str,
    before_date: str,
    *,
    page_size: int = PAGE_SIZE,
    entity_keys: list[str] | None = None,
    as_of_utc: str | None = None,
) -> list[dict]:
    """Fetch score-only history through its distinct primary/QC-aware RPC."""
    return _load_rpc_rows(
        SCORE_RPC,
        sport,
        before_date,
        page_size=page_size,
        entity_keys=entity_keys,
        filter_entity_keys_locally=False,
        as_of_utc=as_of_utc,
    )



def load_verified_field_lineage(
    sport: str,
    record_id: str,
    feature_values: dict[str, Any],
    required_paths: list[str],
    as_of_utc: str,
) -> dict[str, dict[str, Any]]:
    """Read and validate per-field evidence for one event-fact observation.

    Participant-history is intentionally not accepted by this RPC until each
    JSON field has explicit upstream-owner lineage. The service-role key must
    remain server-side.
    """
    import importlib.util
    from pathlib import Path
    from uuid import UUID

    normalized_sport = sport.upper().strip()
    if normalized_sport not in SUPPORTED_SPORTS:
        raise ValueError(f"Unsupported Match-Factor sport: {normalized_sport}")
    try:
        observation_id = str(UUID(str(record_id)))
        cutoff = datetime.fromisoformat(as_of_utc.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError("record_id must be a UUID and as_of_utc must be ISO-8601.") from exc
    if cutoff.tzinfo is None:
        raise ValueError("as_of_utc must include a timezone.")
    cutoff = cutoff.astimezone(timezone.utc)

    base_url, key = _credentials()
    endpoint = f"{base_url}/rest/v1/rpc/mfq_verified_field_lineage"
    payload = {
        "p_sport": normalized_sport,
        "p_record_kind": "event_fact",
        "p_record_id": observation_id,
        "p_as_of_utc": cutoff.isoformat(),
        "p_field_paths": list(dict.fromkeys(str(path) for path in required_paths)),
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            rows = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read(500).decode("utf-8", errors="replace")
        raise VerifiedDataError(
            f"Verified field-lineage RPC failed (HTTP {exc.code}). Details: {detail}"
        ) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise VerifiedDataError("Verified field-lineage RPC is unreachable.") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise VerifiedDataError("Verified field-lineage RPC returned invalid JSON.") from exc
    if not isinstance(rows, list):
        raise VerifiedDataError("Verified field-lineage RPC did not return a JSON array.")

    module_path = Path(__file__).resolve().with_name("field_provenance.py")
    spec = importlib.util.spec_from_file_location("mfq_field_provenance_adapter", module_path)
    if spec is None or spec.loader is None:
        raise VerifiedDataError("Field-level provenance validator is unavailable.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        return module.validate_feature_lineage(
            {"fact_value": feature_values},
            rows,
            required_paths=required_paths,
            as_of_utc=cutoff.isoformat(),
        )
    except module.FieldProvenanceError as exc:
        raise VerifiedDataError(str(exc)) from exc



def load_verified_participant_field_lineage(
    sport: str,
    history_id: str,
    feature_values: dict[str, Any],
    required_paths: list[str],
    as_of_utc: str,
) -> dict[str, dict[str, Any]]:
    """Read explicit Primary/Control field pairs for one participant history row.

    This does not re-enable the legacy whole-row history reader. Callers must
    request exact feature paths; the RPC rejects missing or ambiguous evidence.
    """
    import importlib.util
    from pathlib import Path
    from uuid import UUID

    normalized_sport = sport.upper().strip()
    if normalized_sport not in SUPPORTED_SPORTS:
        raise ValueError(f"Unsupported Match-Factor sport: {normalized_sport}")
    try:
        normalized_history_id = str(UUID(str(history_id)))
        cutoff = datetime.fromisoformat(as_of_utc.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError("history_id must be a UUID and as_of_utc must be ISO-8601.") from exc
    if cutoff.tzinfo is None:
        raise ValueError("as_of_utc must include a timezone.")
    cutoff = cutoff.astimezone(timezone.utc)

    paths = list(dict.fromkeys(str(path).strip() for path in required_paths))
    if not 1 <= len(paths) <= 64 or any(not path for path in paths):
        raise ValueError("required_paths must contain 1-64 non-empty feature paths.")
    if not isinstance(feature_values, dict):
        raise ValueError("feature_values must be a JSON object.")

    base_url, key = _credentials()
    endpoint = f"{base_url}/rest/v1/rpc/mfq_verified_participant_field_lineage"
    payload = {
        "p_sport": normalized_sport,
        "p_history_id": normalized_history_id,
        "p_as_of_utc": cutoff.isoformat(),
        "p_field_paths": paths,
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            rows = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read(500).decode("utf-8", errors="replace")
        raise VerifiedDataError(
            f"Verified participant field-lineage RPC failed (HTTP {exc.code}). Details: {detail}"
        ) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise VerifiedDataError("Verified participant field-lineage RPC is unreachable.") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise VerifiedDataError("Verified participant field-lineage RPC returned invalid JSON.") from exc
    if not isinstance(rows, list):
        raise VerifiedDataError("Verified participant field-lineage RPC did not return a JSON array.")

    module_path = Path(__file__).resolve().with_name("participant_field_provenance.py")
    spec = importlib.util.spec_from_file_location("mfq_participant_field_provenance_adapter", module_path)
    if spec is None or spec.loader is None:
        raise VerifiedDataError("Participant field-provenance validator is unavailable.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        return module.validate_participant_field_lineage(
            feature_values,
            rows,
            history_id=normalized_history_id,
            required_paths=paths,
            as_of_utc=cutoff.isoformat(),
        )
    except module.ParticipantFieldProvenanceError as exc:
        raise VerifiedDataError(str(exc)) from exc



def load_verified_participant_history_rows(
    sport: str,
    before_date: str,
    entity_keys: list[str],
    required_paths: list[str],
    as_of_utc: str,
    *,
    limit_per_entity: int = 20,
) -> list[dict[str, Any]]:
    """Load bounded participant rows only when every requested field has exact lineage."""
    import importlib.util
    from pathlib import Path

    normalized_sport = sport.upper().strip()
    if normalized_sport not in SUPPORTED_SPORTS:
        raise ValueError(f"Unsupported Match-Factor sport: {normalized_sport}")
    cutoff_date = date.fromisoformat(before_date).isoformat()
    selected_keys = list(dict.fromkeys(str(key or "").strip() for key in entity_keys))
    if not 1 <= len(selected_keys) <= 4 or any(not key for key in selected_keys):
        raise ValueError("entity_keys must contain one to four non-empty canonical keys.")
    paths = list(dict.fromkeys(str(path).strip() for path in required_paths))
    mandatory_paths = {"/result", "/score", "/opponent_name"}
    if not mandatory_paths.issubset(paths) or not 1 <= len(paths) <= 64 or any(not path for path in paths):
        raise ValueError("required_paths must include /result, /score, /opponent_name and contain at most 64 paths.")
    if not 1 <= limit_per_entity <= 20:
        raise ValueError("limit_per_entity must be between 1 and 20.")
    try:
        as_of = datetime.fromisoformat(as_of_utc.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError("as_of_utc must be a valid ISO-8601 timestamp.") from exc
    if as_of.tzinfo is None:
        raise ValueError("as_of_utc must include a timezone.")
    as_of = as_of.astimezone(timezone.utc)

    base_url, key = _credentials()
    endpoint = f"{base_url}/rest/v1/rpc/mfq_verified_participant_history_fields"
    payload = {
        "p_sport": normalized_sport,
        "p_entity_keys": selected_keys,
        "p_before_date": cutoff_date,
        "p_as_of_utc": as_of.isoformat(),
        "p_field_paths": paths,
        "p_limit_per_entity": limit_per_entity,
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            rows = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read(500).decode("utf-8", errors="replace")
        raise VerifiedDataError(
            f"Bulk verified participant history RPC failed (HTTP {exc.code}). Details: {detail}"
        ) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise VerifiedDataError("Bulk verified participant history RPC is unreachable.") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise VerifiedDataError("Bulk verified participant history RPC returned invalid JSON.") from exc
    if not isinstance(rows, list):
        raise VerifiedDataError("Bulk verified participant history RPC did not return a JSON array.")
    if len(rows) > len(selected_keys) * limit_per_entity:
        raise VerifiedDataError("Bulk participant history RPC exceeded the requested per-participant row limit.")

    module_path = Path(__file__).resolve().with_name("participant_field_provenance.py")
    spec = importlib.util.spec_from_file_location("mfq_participant_field_provenance_bulk_adapter", module_path)
    if spec is None or spec.loader is None:
        raise VerifiedDataError("Participant field-provenance validator is unavailable.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    output: list[dict[str, Any]] = []
    seen_history_ids: set[str] = set()
    for item in rows:
        if not isinstance(item, dict):
            raise VerifiedDataError("Bulk participant history RPC returned a non-object row.")
        required = {
            "history_id", "sport", "competition", "season", "match_id", "match_date",
            "entity_type", "entity_name", "canonical_event_key", "canonical_entity_key",
            "field_values", "field_lineage",
        }
        missing = required - set(item)
        if missing:
            raise VerifiedDataError(f"Bulk participant history row is missing fields: {sorted(missing)}")
        history_id = str(item["history_id"])
        if history_id in seen_history_ids:
            raise VerifiedDataError("Bulk participant history RPC returned a duplicate history_id.")
        seen_history_ids.add(history_id)
        if str(item["sport"]).upper() != normalized_sport:
            raise VerifiedDataError("Bulk participant history RPC returned another sport.")
        if item["canonical_entity_key"] not in selected_keys:
            raise VerifiedDataError("Bulk participant history RPC returned an unrequested participant.")
        if item["canonical_entity_key"] is None or not str(item["canonical_event_key"] or "").strip():
            raise VerifiedDataError("Bulk participant history row lacks canonical identity.")
        try:
            event_date = date.fromisoformat(str(item["match_date"])[:10])
        except (TypeError, ValueError) as exc:
            raise VerifiedDataError("Bulk participant history row has an invalid match_date.") from exc
        if event_date >= date.fromisoformat(cutoff_date):
            raise VerifiedDataError("Bulk participant history row is not strictly before the target date.")

        field_values = item["field_values"]
        field_lineage = item["field_lineage"]
        if not isinstance(field_values, dict) or set(field_values) != set(paths):
            raise VerifiedDataError("Bulk participant history row does not contain exactly the requested field paths.")
        if not isinstance(field_lineage, list):
            raise VerifiedDataError("Bulk participant history row has no field-lineage evidence array.")
        returned_paths = [
            str(evidence.get("field_path") or "")
            for evidence in field_lineage if isinstance(evidence, dict)
        ]
        if len(returned_paths) != len(paths) or set(returned_paths) != set(paths):
            raise VerifiedDataError("Bulk participant history RPC returned missing, duplicate or unrequested field evidence.")
        if any(
            evidence.get("canonical_event_key") != item["canonical_event_key"]
            or evidence.get("canonical_entity_key") != item["canonical_entity_key"]
            for evidence in field_lineage
        ):
            raise VerifiedDataError("Bulk participant field evidence is attached to another canonical event or entity.")

        feature_values: dict[str, Any] = {}
        for path, value in field_values.items():
            tokens = module._tokens(path)
            current = feature_values
            for token in tokens[:-1]:
                child = current.get(token)
                if child is None:
                    child = {}
                    current[token] = child
                if not isinstance(child, dict):
                    raise VerifiedDataError(f"Conflicting nested feature paths at {path}.")
                current = child
            current[tokens[-1]] = value

        try:
            module.validate_participant_field_lineage(
                feature_values,
                field_lineage,
                history_id=history_id,
                required_paths=paths,
                as_of_utc=as_of.isoformat(),
            )
        except module.ParticipantFieldProvenanceError as exc:
            raise VerifiedDataError(str(exc)) from exc

        if not isinstance(feature_values.get("stats"), dict):
            raise VerifiedDataError("Verified participant feature paths did not produce a stats object.")
        if not all(str(feature_values.get(key) or "").strip() for key in ("result", "score", "opponent_name")):
            raise VerifiedDataError("Verified participant history is missing its independently sourced result, score or opponent.")
        first = field_lineage[0]
        primary_retrievals = [
            datetime.fromisoformat(str(row["primary_retrieved_at_utc"]).replace("Z", "+00:00"))
            for row in field_lineage
        ]
        if any(value.tzinfo is None for value in primary_retrievals):
            raise VerifiedDataError("Primary retrieval timestamps must include a timezone.")
        latest_collected = max(primary_retrievals).astimezone(timezone.utc)
        if latest_collected >= as_of:
            raise VerifiedDataError("At least one Primary field was retrieved on/after the prediction cutoff.")

        output.append({
            "history_id": history_id,
            "sport": normalized_sport,
            "competition": item["competition"],
            "season": item["season"],
            "match_id": item["match_id"],
            "match_date": event_date.isoformat(),
            "entity_type": item["entity_type"],
            "entity_name": item["entity_name"],
            "opponent_name": feature_values["opponent_name"],
            "result": feature_values["result"],
            "score": feature_values["score"],
            "stats": feature_values["stats"],
            "lineup_context": feature_values.get("lineup_context", {}),
            "latest_collected_at_utc": latest_collected.isoformat(),
            "canonical_event_key": item["canonical_event_key"],
            "canonical_entity_key": item["canonical_entity_key"],
            "primary_source_id": first["primary_source_id"],
            "primary_upstream_owner_id": first["primary_upstream_owner_id"],
            "primary_rights_approved": first["primary_rights_approved"],
            "control_source_id": first["control_source_id"],
            "control_upstream_owner_id": first["control_upstream_owner_id"],
            "control_rights_approved": first["control_rights_approved"],
            "qc_audit_id": first["qc_audit_id"],
            "qc_status": first["qc_status"],
            "qc_checked_at_utc": first["qc_checked_at_utc"],
            "qc_expires_at_utc": first["qc_expires_at_utc"],
            "qc_policy_version": first["qc_policy_version"],
            "qc_threshold_policy": first["qc_threshold_policy"],
            "qc_sample_size": first["qc_sample_size"],
            "qc_match_count": first["qc_match_count"],
            "qc_discrepancy_count": first["qc_discrepancy_count"],
            "qc_unresolved_material_discrepancies": first["qc_unresolved_material_discrepancies"],
            "field_lineage": field_lineage,
        })
    return output


def load_verified_event_facts(
    sport: str,
    canonical_event_key: str,
    before_utc: str,
    *,
    after_utc: str | None = None,
    fact_types: list[str] | None = None,
    page_size: int = PAGE_SIZE,
) -> list[dict]:
    """Fetch rights-cleared primary facts with independent QC for one event."""
    normalized_sport = sport.upper().strip()
    if normalized_sport not in SUPPORTED_SPORTS:
        raise ValueError(f"Unsupported Match-Factor sport: {normalized_sport}")
    event_key = str(canonical_event_key or "").strip()
    if not event_key:
        raise ValueError("canonical_event_key is required.")
    try:
        before = datetime.fromisoformat(before_utc.replace("Z", "+00:00"))
        after = (
            datetime.fromisoformat(after_utc.replace("Z", "+00:00"))
            if after_utc is not None else None
        )
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError("Event-fact timestamps must be valid ISO-8601 values.") from exc
    if before.tzinfo is None or (after is not None and after.tzinfo is None):
        raise ValueError("Event-fact timestamps must include a timezone.")
    before = before.astimezone(timezone.utc)
    after = after.astimezone(timezone.utc) if after is not None else None
    if after is not None and after >= before:
        raise ValueError("after_utc must be earlier than before_utc.")
    if not 1 <= page_size <= 1000:
        raise ValueError("page_size must be between 1 and 1000.")
    selected_types = None
    if fact_types is not None:
        selected_types = list(dict.fromkeys(str(item or "").strip() for item in fact_types))
        if not selected_types or any(not item for item in selected_types):
            raise ValueError("fact_types must contain non-empty fact type names.")

    base_url, key = _credentials()
    endpoint = f"{base_url}/rest/v1/rpc/mfq_verified_event_facts"
    body_payload = {
        "p_sport": normalized_sport,
        "p_canonical_event_key": event_key,
        "p_before_utc": before.isoformat(),
        "p_after_utc": after.isoformat() if after is not None else None,
        "p_fact_types": selected_types,
    }
    body = json.dumps(body_payload).encode("utf-8")
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Range-Unit": "items",
    }

    output: list[dict] = []
    offset = 0
    while True:
        request = urllib.request.Request(
            endpoint,
            data=body,
            headers={**headers, "Range": f"{offset}-{offset + page_size - 1}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read(500).decode("utf-8", errors="replace")
            raise VerifiedDataError(
                f"Verified event-facts RPC failed (HTTP {exc.code}); "
                f"check that migration 20261205242500 is applied. Details: {detail}"
            ) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise VerifiedDataError("Verified Supabase event-facts RPC is unreachable.") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise VerifiedDataError("Verified event-facts RPC returned invalid JSON.") from exc

        if not isinstance(payload, list):
            raise VerifiedDataError("Verified event-facts RPC did not return a JSON array.")
        for row in payload:
            if not isinstance(row, dict):
                raise VerifiedDataError("Verified event-facts RPC returned a non-object row.")
            required = {
                "fact_key", "sport", "competition", "event_name", "subject",
                "fact_type", "fact_value", "latest_observed_at_utc",
                "canonical_event_key", "canonical_fact_key",
                "primary_source_id", "primary_upstream_owner_id", "primary_rights_approved",
                "control_source_id", "control_upstream_owner_id", "control_rights_approved",
                "qc_audit_id", "qc_status", "qc_checked_at_utc", "qc_expires_at_utc",
                "qc_policy_version", "qc_threshold_policy", "qc_sample_size", "qc_match_count", "qc_discrepancy_count",
            }
            missing = required - set(row)
            if missing:
                raise VerifiedDataError(f"Verified event fact is missing fields: {sorted(missing)}")
            if str(row["sport"]).upper() != normalized_sport:
                raise VerifiedDataError("Verified event-facts RPC returned another sport.")
            if row["canonical_event_key"] != event_key:
                raise VerifiedDataError("Verified event-facts RPC returned another event.")
            _validate_primary_control(row, as_of_utc=before.isoformat())
            if row["fact_value"] is None or not str(row["fact_type"] or "").strip():
                raise VerifiedDataError("Verified event fact has no value or fact type.")
            try:
                observed = datetime.fromisoformat(
                    str(row["latest_observed_at_utc"]).replace("Z", "+00:00")
                )
            except (TypeError, ValueError) as exc:
                raise VerifiedDataError("Event fact has an invalid observation timestamp.") from exc
            if observed.tzinfo is None:
                raise VerifiedDataError("Event-fact observation timestamps require a timezone.")
            observed = observed.astimezone(timezone.utc)
            if observed >= before or (after is not None and observed < after):
                raise VerifiedDataError("Event fact falls outside the requested point-in-time window.")
            if selected_types is not None and row["fact_type"] not in selected_types:
                raise VerifiedDataError("Event-facts RPC returned an unrequested fact type.")
            output.append(row)

        if len(payload) < page_size:
            break
        offset += page_size

    return output
