"""Shared, fail-closed contract for primary/control source pairs and QC audits.

The SQL role-aware views are the authority for source-role assignment. This
module validates the returned contract at the application boundary; it never
infers primary/control roles from owner names, URLs, domains, or request data.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


class ProvenanceContractError(ValueError):
    """Raised when a row fails the exact primary/control plus QC contract."""


def _utc(value: Any, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ProvenanceContractError(f"{field} must be a valid ISO-8601 timestamp.") from exc
    if parsed.tzinfo is None:
        raise ProvenanceContractError(f"{field} must include an explicit timezone.")
    return parsed.astimezone(timezone.utc)


def validate_primary_control_qc(
    row: dict[str, Any],
    as_of_utc: datetime | str,
) -> dict[str, Any]:
    """Validate one server-produced row with exactly one primary and one control.

    The control is audit-only. The SQL view/function must already have applied
    role assignments, source rights scopes and fact/event-time matching.
    """
    if not isinstance(row, dict):
        raise ProvenanceContractError("verified row must be an object.")
    if row.get("prediction_eligible") is not False:
        raise ProvenanceContractError("verified research rows must remain prediction-ineligible.")

    primary_source_id = str(row.get("primary_source_id") or "").strip()
    control_source_id = str(row.get("control_source_id") or "").strip()
    primary_owner_id = str(row.get("primary_upstream_owner_id") or "").strip()
    control_owner_id = str(row.get("control_upstream_owner_id") or "").strip()
    primary_dependency_key = str(row.get("primary_dependency_key") or "").strip()
    control_dependency_key = str(row.get("control_dependency_key") or "").strip()
    if not all((
        primary_source_id, control_source_id, primary_owner_id, control_owner_id,
        primary_dependency_key, control_dependency_key,
    )):
        raise ProvenanceContractError(
            "explicit primary/control source IDs, upstream-owner IDs and dependency keys are required."
        )
    if primary_source_id == control_source_id:
        raise ProvenanceContractError("primary and control must be different source records.")
    if primary_owner_id == control_owner_id:
        raise ProvenanceContractError("primary and control must have different upstream owners.")
    if primary_dependency_key == control_dependency_key:
        raise ProvenanceContractError(
            "primary and control must belong to different upstream dependency groups."
        )

    if row.get("primary_rights_approved") is not True:
        raise ProvenanceContractError("primary source rights are not approved.")
    if row.get("control_rights_approved") is not True:
        raise ProvenanceContractError("control source rights are not approved.")

    audit_id = str(row.get("qc_audit_id") or "").strip()
    policy_version = str(row.get("qc_policy_version") or "").strip()
    if not audit_id or not policy_version:
        raise ProvenanceContractError("a QC audit ID and policy version are required.")
    if str(row.get("qc_status") or "").strip().lower() != "pass":
        raise ProvenanceContractError("the primary/control QC audit has not passed.")

    as_of = _utc(as_of_utc, "as_of_utc")
    checked_at = _utc(row.get("qc_checked_at_utc"), "qc_checked_at_utc")
    expires_at = _utc(row.get("qc_expires_at_utc"), "qc_expires_at_utc")
    if checked_at > as_of:
        raise ProvenanceContractError("QC audit was recorded after the requested as-of time.")
    if expires_at <= as_of:
        raise ProvenanceContractError("QC audit is expired at the requested as-of time.")

    threshold = row.get("qc_threshold_policy")
    if not isinstance(threshold, dict):
        raise ProvenanceContractError("QC threshold policy must be a JSON object.")
    try:
        min_sample_size = int(threshold.get("min_sample_size"))
        max_discrepancy_rate = float(threshold.get("max_discrepancy_rate"))
        sample_size = int(row.get("qc_sample_size"))
        match_count = int(row.get("qc_match_count"))
        discrepancy_count = int(row.get("qc_discrepancy_count"))
        unresolved = int(row.get("qc_unresolved_material_discrepancies"))
    except (TypeError, ValueError) as exc:
        raise ProvenanceContractError("QC sample and threshold metrics must be numeric.") from exc

    if min_sample_size < 1 or not 0 <= max_discrepancy_rate <= 1:
        raise ProvenanceContractError("QC threshold policy is outside valid bounds.")
    if sample_size < min_sample_size or sample_size < 1:
        raise ProvenanceContractError("QC sample size is below the approved minimum.")
    if min(match_count, discrepancy_count, unresolved) < 0:
        raise ProvenanceContractError("QC counts cannot be negative.")
    if match_count + discrepancy_count != sample_size:
        raise ProvenanceContractError("QC match and discrepancy counts do not reconcile to sample size.")
    if discrepancy_count / sample_size > max_discrepancy_rate:
        raise ProvenanceContractError("QC discrepancy rate exceeds the approved threshold.")
    if unresolved != 0:
        raise ProvenanceContractError("unresolved material QC discrepancies remain.")

    return {
        "independent_owner_count": 2,
        "primary_source_id": primary_source_id,
        "control_source_id": control_source_id,
        "primary_upstream_owner_id": primary_owner_id,
        "control_upstream_owner_id": control_owner_id,
        "primary_dependency_key": primary_dependency_key,
        "control_dependency_key": control_dependency_key,
        "corroborating_source_ids": sorted((primary_source_id, control_source_id)),
        "corroborating_upstream_owner_ids": sorted((primary_owner_id, control_owner_id)),
        "qc_audit_id": audit_id,
        "qc_policy_version": policy_version,
        "verification_rule": "exactly one primary plus one independent control with distinct dependency lineage, current rights and passing QC",
    }
