"""Compatibility facade for the protected MFQ read-only research RPC.

The RPC returns raw evidence for research/QC only. It is not a prediction feed.
"""
from __future__ import annotations

from typing import Any

from read_only_research_rpc import (
    ResearchDataError,
    load_research_evidence_bundle as _load_bundle,
)


def load_research_observations(
    sport: str,
    before_utc: str,
    *,
    fact_types: list[str] | None = None,
    page_size: int = 250,
    max_rows: int = 2000,
) -> list[dict[str, Any]]:
    """Return observation rows from the protected research-only RPC."""
    bundle = _load_bundle(
        sport,
        before_utc,
        fact_types=fact_types,
        page_size=page_size,
        max_rows_per_table=max_rows,
    )
    return bundle["research_observations"]


def load_entity_match_history(
    sport: str,
    before_utc: str,
    *,
    entity_names: list[str] | None = None,
    page_size: int = 250,
    max_rows: int = 2000,
) -> list[dict[str, Any]]:
    """Return historical entity rows from the protected research-only RPC."""
    bundle = _load_bundle(
        sport,
        before_utc,
        entity_names=entity_names,
        page_size=page_size,
        max_rows_per_table=max_rows,
    )
    return bundle["entity_match_history"]


def load_research_evidence_bundle(
    sport: str,
    before_utc: str,
    *,
    fact_types: list[str] | None = None,
    entity_names: list[str] | None = None,
    page_size: int = 250,
    max_rows_per_table: int = 2000,
) -> dict[str, Any]:
    """Return both bounded research datasets, always marked prediction-ineligible."""
    return _load_bundle(
        sport,
        before_utc,
        fact_types=fact_types,
        entity_names=entity_names,
        page_size=page_size,
        max_rows_per_table=max_rows_per_table,
    )


__all__ = [
    "ResearchDataError",
    "load_research_observations",
    "load_entity_match_history",
    "load_research_evidence_bundle",
]
