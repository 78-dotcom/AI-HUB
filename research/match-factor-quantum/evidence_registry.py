"""Protected source-registry validation for six-factor 1+1 evidence."""
from __future__ import annotations

from typing import Any

from classical_engine import _valid_evidence_pair
from supabase_archive_client import ArchiveClientError, archive_call, archive_configured


REQUIRED_EVIDENCE_KINDS = (
    "statistics_form",
    "lineups_injuries",
    "tactics_opponent",
    "motivation_psychology",
    "fatigue_schedule",
    "odds_movement",
)


def validate_registered_evidence(candidate: Any) -> None:
    """Fail closed unless each six-factor pair matches registered source and owner IDs."""
    if candidate.factors is None or candidate.upset_scenario is None:
        return
    if not archive_configured():
        raise ArchiveClientError(
            "Source registry validation is unavailable; candidate is not eligible",
            503,
        )

    evidence_pairs = []
    expected_by_kind = {}
    for evidence_kind in REQUIRED_EVIDENCE_KINDS:
        references = candidate.evidence_refs.get(evidence_kind)
        if not _valid_evidence_pair(references):
            raise ArchiveClientError(
                f"{evidence_kind} does not contain an exact 1+1 pair",
                422,
            )
        expected_by_kind[evidence_kind] = {
            str(reference.source_id): str(reference.upstream_owner_id)
            for reference in references
        }
        evidence_pairs.append({
            "evidence_kind": evidence_kind,
            "data_sources": [
                {
                    "source_id": str(reference.source_id),
                    "captured_at_utc": reference.captured_at_utc.isoformat(),
                    "url": reference.url,
                }
                for reference in references
            ],
        })

    result = archive_call("validate_sources", {
        "sport": candidate.sport,
        "cutoff_utc": candidate.captured_at_utc.isoformat(),
        "evidence_pairs": evidence_pairs,
    })
    if result.get("ok") is not True or result.get("evidence_validation_passed") is not True:
        raise ArchiveClientError(
            "The source registry did not approve the six-factor 1+1 evidence set",
            422,
        )

    verified = result.get("verified_evidence")
    if not isinstance(verified, list) or len(verified) != 6:
        raise ArchiveClientError(
            "The source registry returned an incomplete six-factor verification result",
            502,
        )
    actual_by_kind = {}
    actual_names_by_kind = {}
    for item in verified:
        if not isinstance(item, dict):
            raise ArchiveClientError("Malformed source registry verification result", 502)
        kind = item.get("evidence_kind")
        sources = item.get("verified_sources")
        if kind in actual_by_kind or not isinstance(sources, list) or len(sources) != 2:
            raise ArchiveClientError("Malformed or duplicated factor verification result", 502)
        actual_by_kind[kind] = {
            str(source.get("source_id")): str(source.get("upstream_owner_id"))
            for source in sources if isinstance(source, dict)
        }
        actual_names_by_kind[kind] = {
            str(source.get("name", "")).strip()
            for source in sources if isinstance(source, dict) and str(source.get("name", "")).strip()
        }
    if set(actual_by_kind) != set(REQUIRED_EVIDENCE_KINDS):
        raise ArchiveClientError(
            "The source registry did not verify all six evidence factors",
            502,
        )
    for evidence_kind in REQUIRED_EVIDENCE_KINDS:
        if actual_by_kind[evidence_kind] != expected_by_kind[evidence_kind]:
            raise ArchiveClientError(
                f"{evidence_kind} source IDs or upstream-owner IDs do not match the registry",
                422,
            )
    market_odds = getattr(candidate, "market_odds", None)
    market_bookmaker = str(getattr(candidate, "market_bookmaker", "")).strip()
    if market_odds and market_bookmaker not in actual_names_by_kind.get("odds_movement", set()):
        raise ArchiveClientError(
            "market_bookmaker must match one of the registered odds-source owners",
            422,
        )
