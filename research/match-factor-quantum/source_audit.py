"""Strict two-independent-source corroboration gate for Match-Factor facts.

This is an audit gate, not a scraper. It accepts already collected observations
and a separately reviewed source-ownership registry. Aliases owned by the same
upstream provider count as one independent source. Disagreement or missing
provenance blocks verification; there is no majority-vote override.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MIN_INDEPENDENT_SOURCES = 2
REQUIRED_COLUMNS = {
    "event_key", "fact_key", "fact_value", "source_name",
    "source_url", "retrieved_at_utc",
}


def _utc(value: str) -> str:
    parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("retrieved_at_utc must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat()


def _canonical_value(value: str) -> str:
    raw = value.strip()
    if not raw:
        raise ValueError("fact_value must not be empty")
    try:
        parsed: Any = json.loads(raw)
    except json.JSONDecodeError:
        return raw.casefold()
    return json.dumps(parsed, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def audit_observations(
    observations: list[dict[str, str]],
    source_registry: dict[str, str],
    minimum_sources: int = MIN_INDEPENDENT_SOURCES,
) -> list[dict[str, Any]]:
    """Audit each (event_key, fact_key); registry values are ownership groups."""
    if minimum_sources != 2:
        raise ValueError("Match-Factor verification threshold is fixed at exactly 2 independent owners")
    grouped: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)

    for row in observations:
        missing = REQUIRED_COLUMNS - set(row)
        if missing:
            raise ValueError(f"Observation missing columns: {sorted(missing)}")
        event_key = row["event_key"].strip()
        fact_key = row["fact_key"].strip()
        source_name = row["source_name"].strip()
        source_url = row["source_url"].strip()
        if not event_key or not fact_key or not source_name:
            raise ValueError("event_key, fact_key and source_name are required")
        if not source_url.startswith(("https://", "http://")):
            raise ValueError(f"Invalid source_url for {source_name}")
        if source_name not in source_registry:
            raise ValueError(f"Source is not in the reviewed ownership registry: {source_name}")
        owner_group = source_registry[source_name].strip()
        if not owner_group:
            raise ValueError(f"Empty ownership group for source: {source_name}")
        item = dict(row)
        item["source_name"] = source_name
        item["owner_group"] = owner_group
        item["retrieved_at_utc"] = _utc(row["retrieved_at_utc"])
        item["canonical_value"] = _canonical_value(row["fact_value"])
        grouped[(event_key, fact_key)].append(item)

    report = []
    for (event_key, fact_key), rows in sorted(grouped.items()):
        owner_values: dict[str, set[str]] = defaultdict(set)
        for row in rows:
            owner_values[row["owner_group"]].add(row["canonical_value"])
        conflicting_owners = sorted(owner for owner, values in owner_values.items() if len(values) > 1)
        distinct_values = {row["canonical_value"] for row in rows}
        independent_count = len(owner_values)

        if conflicting_owners or len(distinct_values) > 1:
            status = "conflict"
            reason = "Sources disagree; manual resolution and fresh evidence are required."
        elif independent_count < minimum_sources:
            status = "unverified"
            reason = f"Only {independent_count} of {minimum_sources} independent sources confirmed this fact."
        else:
            status = "verified_2plus"
            reason = "At least two registered independent source groups agree."

        report.append({
            "event_key": event_key,
            "fact_key": fact_key,
            "status": status,
            "independent_source_count": independent_count,
            "minimum_required": minimum_sources,
            "source_names": sorted({row["source_name"] for row in rows}),
            "owner_groups": sorted(owner_values),
            "conflicting_owner_groups": conflicting_owners,
            "reason": reason,
            "observations": [
                {key: row[key] for key in (
                    "source_name", "owner_group", "source_url",
                    "retrieved_at_utc", "fact_value"
                )}
                for row in rows
            ],
        })
    return report


def load_registry(path: str | Path) -> dict[str, str]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not data:
        raise ValueError("Source registry must be a non-empty JSON object")
    if any(not isinstance(k, str) or not isinstance(v, str) for k, v in data.items()):
        raise ValueError("Source registry must map source names to ownership-group strings")
    return data


def load_observations(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"CSV missing columns: {sorted(missing)}")
        return [dict(row) for row in reader]


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Match-Factor facts against two independent sources")
    parser.add_argument("--csv", required=True, help="Observation CSV")
    parser.add_argument("--registry", required=True, help="Reviewed source-name to owner-group JSON")
    parser.add_argument("--minimum-sources", type=int, default=MIN_INDEPENDENT_SOURCES)
    parser.add_argument("--output", help="Optional JSON report path")
    args = parser.parse_args()
    report = audit_observations(load_observations(args.csv), load_registry(args.registry), args.minimum_sources)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if report and all(row["status"] == "verified_2plus" for row in report) else 2


if __name__ == "__main__":
    raise SystemExit(main())
