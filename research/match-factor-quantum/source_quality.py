"""Fail-closed validation for primary-source provenance and independent QC audits.

The control feed is quality evidence, not an automatic model feature source.
Rights decisions are supplied by the rights-filtered server-side view; this
module never grants or infers approval.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

QC_STATUSES = {"pass", "warning", "fail", "expired"}
REQUIRED_PRIMARY_QC_FIELDS = {
    "primary_source_id",
    "primary_upstream_owner_id",
    "primary_rights_approved",
    "control_source_id",
    "control_upstream_owner_id",
    "control_rights_approved",
    "qc_audit_id",
    "qc_status",
    "qc_checked_at_utc",
    "qc_expires_at_utc",
    "qc_policy_version",
    "qc_threshold_policy",
    "qc_sample_size",
    "qc_match_count",
    "qc_discrepancy_count",
    "qc_unresolved_material_discrepancies",
}


class SourceQualityError(ValueError):
    """Raised when primary provenance or its control audit is not eligible."""


def _nonempty(value: Any) -> str:
    return str(value or "").strip()


def _utc(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise SourceQualityError(f"{field} is required.")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise SourceQualityError(f"{field} must be a valid ISO-8601 timestamp.") from exc
    if parsed.tzinfo is None:
        raise SourceQualityError(f"{field} must include a timezone.")
    return parsed.astimezone(timezone.utc)


def validate_primary_control_provenance(
    row: Any,
    *,
    as_of_utc: str | None = None,
) -> dict[str, Any]:
    """Validate a rights-filtered primary row and its independent QC audit.

    as_of_utc is the prediction-time cutoff. When supplied, the QC audit must
    already have existed and must not have expired at that point in time.
    """
    if not isinstance(row, dict):
        raise SourceQualityError("Verified row must be an object.")
    missing = REQUIRED_PRIMARY_QC_FIELDS - set(row)
    if missing:
        raise SourceQualityError(
            f"Primary/QC provenance is incomplete: {sorted(missing)}"
        )

    primary_id = _nonempty(row["primary_source_id"])
    primary_owner = _nonempty(row["primary_upstream_owner_id"])
    control_id = _nonempty(row["control_source_id"])
    control_owner = _nonempty(row["control_upstream_owner_id"])
    if not primary_id or not primary_owner:
        raise SourceQualityError("Primary source ID and upstream owner are required.")
    if not control_id or not control_owner:
        raise SourceQualityError("Independent control source ID and owner are required.")
    if primary_id.casefold() == control_id.casefold():
        raise SourceQualityError("A source cannot control itself.")
    if primary_owner.casefold() == control_owner.casefold():
        raise SourceQualityError("Primary and control sources share an upstream owner.")
    if row["primary_rights_approved"] is not True:
        raise SourceQualityError("Primary source rights are not approved for this use.")
    if row["control_rights_approved"] is not True:
        raise SourceQualityError("Control source rights are not approved for QC use.")

    status = _nonempty(row["qc_status"]).casefold()
    if status not in QC_STATUSES:
        raise SourceQualityError("QC status is missing or unsupported.")
    if status != "pass":
        raise SourceQualityError(f"QC audit is not passing (status={status}).")
    if not _nonempty(row["qc_audit_id"]) or not _nonempty(row["qc_policy_version"]):
        raise SourceQualityError("QC audit ID and policy version are required.")
    threshold_policy = row["qc_threshold_policy"]
    if not isinstance(threshold_policy, dict):
        raise SourceQualityError("QC threshold policy must be an object.")
    raw_minimum_sample = threshold_policy.get("min_sample_size")
    raw_maximum_rate = threshold_policy.get("max_discrepancy_rate")
    if isinstance(raw_minimum_sample, bool) or not isinstance(raw_minimum_sample, int) or raw_minimum_sample <= 0:
        raise SourceQualityError("QC minimum sample size must be a positive integer.")
    if isinstance(raw_maximum_rate, bool) or not isinstance(raw_maximum_rate, (int, float)):
        raise SourceQualityError("QC maximum discrepancy rate must be numeric.")
    minimum_sample = raw_minimum_sample
    maximum_discrepancy_rate = float(raw_maximum_rate)
    if not 0 <= maximum_discrepancy_rate <= 1:
        raise SourceQualityError("QC maximum discrepancy rate must be between zero and one.")

    count_fields = (
        "qc_sample_size", "qc_match_count", "qc_discrepancy_count",
        "qc_unresolved_material_discrepancies",
    )
    if any(
        isinstance(row[field], bool) or not isinstance(row[field], int)
        for field in count_fields
    ):
        raise SourceQualityError("QC audit counts must be integers.")
    sample = row["qc_sample_size"]
    matched = row["qc_match_count"]
    discrepancies = row["qc_discrepancy_count"]
    unresolved = row["qc_unresolved_material_discrepancies"]
    if sample <= 0 or matched < 0 or discrepancies < 0:
        raise SourceQualityError("QC audit counts are outside their valid range.")
    if unresolved < 0:
        raise SourceQualityError("QC unresolved-discrepancy count cannot be negative.")
    if matched + discrepancies != sample:
        raise SourceQualityError("QC audit denominator does not reconcile.")
    if status == "pass" and unresolved != 0:
        raise SourceQualityError("Passing QC audit cannot contain unresolved material discrepancies.")
    if status == "pass" and sample < minimum_sample:
        raise SourceQualityError("QC sample size is below the sport/field threshold.")
    if status == "pass" and discrepancies / sample > maximum_discrepancy_rate:
        raise SourceQualityError("QC discrepancy rate exceeds the sport/field threshold.")

    checked = _utc(row["qc_checked_at_utc"], "qc_checked_at_utc")
    expires = _utc(row["qc_expires_at_utc"], "qc_expires_at_utc")
    if expires <= checked:
        raise SourceQualityError("QC audit expiry must follow its check timestamp.")
    if as_of_utc is not None:
        cutoff = _utc(as_of_utc, "as_of_utc")
        if checked > cutoff:
            raise SourceQualityError("QC audit was created after prediction time.")
        if expires <= cutoff:
            raise SourceQualityError("QC audit had expired at prediction time.")

    return row
