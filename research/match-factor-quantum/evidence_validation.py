"""Server-side 1+1 evidence validation for every betting candidate.

Each of the six decision factors must cite a primary source and an independent
control source. Ownership, sport scope, enablement, rights clearance, capture
time and URL host are resolved by the protected Supabase archive, never by
caller-supplied owner labels or URL-domain counts.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from supabase_archive_client import ArchiveClientError, archive_call

REQUIRED_EVIDENCE_FACTORS = (
    "statistics_form",
    "lineups_injuries",
    "tactics_opponent",
    "motivation_psychology",
    "fatigue_schedule",
    "odds_movement",
)


class EvidenceSource(BaseModel):
    source_id: UUID
    captured_at_utc: datetime
    url: str = Field(min_length=12, max_length=2048)

    @model_validator(mode="after")
    def validate_source_reference(self):
        if self.captured_at_utc.tzinfo is None:
            raise ValueError("evidence source captured_at_utc must include timezone")
        try:
            parsed = urlsplit(self.url)
            host = parsed.hostname
            credentials = parsed.username is not None or parsed.password is not None
        except ValueError:
            host = None
            credentials = True
            parsed = None
        if parsed is None or parsed.scheme != "https" or not host or credentials:
            raise ValueError("evidence source URL must be a valid HTTPS URL without credentials")
        return self


class EvidenceValidationError(RuntimeError):
    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.status_code = status_code


def validate_candidate_sources(candidate: Any) -> dict[str, Any]:
    """Resolve and verify a 1+1 owner pair for every populated decision factor."""
    sources_by_factor = getattr(candidate, "evidence_sources_by_factor", {}) or {}
    evidence_refs = getattr(candidate, "evidence_refs", {}) or {}
    sport = str(getattr(candidate, "sport", "")).upper()
    cutoff = getattr(candidate, "captured_at_utc", None)
    if not isinstance(cutoff, datetime) or cutoff.tzinfo is None:
        raise EvidenceValidationError("Candidate cutoff must be a timezone-aware timestamp.")
    if not sport:
        raise EvidenceValidationError("Candidate sport is required for source-scope validation.")

    validated: dict[str, Any] = {}
    for factor in REQUIRED_EVIDENCE_FACTORS:
        sources = sources_by_factor.get(factor) or []
        if len(sources) < 2:
            raise EvidenceValidationError(
                f"{factor} requires one primary source and one independent control source."
            )
        reference = str(evidence_refs.get(factor) or "").strip()
        urls = {source.url for source in sources}
        if not reference or reference not in urls:
            raise EvidenceValidationError(
                f"{factor} evidence_refs must point to one of its registered evidence_sources_by_factor."
            )
        payload = {
            "sport": sport,
            "cutoff_utc": cutoff.isoformat(),
            "data_sources": [source.model_dump(mode="json") for source in sources],
        }
        try:
            result = archive_call("validate_sources", payload)
        except ArchiveClientError as exc:
            raise EvidenceValidationError(str(exc), exc.status_code) from exc

        verified_sources = result.get("verified_sources")
        owner_keys = {
            str(item.get("owner_key") or "").strip()
            for item in (verified_sources if isinstance(verified_sources, list) else [])
            if str(item.get("owner_key") or "").strip()
        }
        if (
            result.get("evidence_validation_passed") is not True
            or result.get("prediction_eligible") is not False
            or int(result.get("distinct_owner_count") or 0) < 2
            or len(owner_keys) < 2
        ):
            raise EvidenceValidationError(
                f"{factor} failed the Supabase 1+1 upstream-owner validation gate."
            )
        validated[factor] = {
            "distinct_owner_count": len(owner_keys),
            "owner_keys": sorted(owner_keys),
            "verified_sources": verified_sources,
            "evidence_validation_passed": True,
            "prediction_eligible": False,
        }

    return {
        "validated": True,
        "verification_rule": "one primary plus one independent control source per factor",
        "factor_sources": validated,
        "prediction_eligible": False,
    }
