"""Strict two-owner corroboration and source-rights gate for Match-Factor facts.

This is an audit gate, not a scraper. Ownership and rights are reviewed
separately. Sources without explicit rights evidence for every required use
are excluded from the corroborating set; aliases under one owner count once.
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
REQUIRED_PREDICTION_SCOPES = frozenset({
    "collection",
    "storage",
    "model_training",
    "prediction_generation",
    "public_output",
    "commercial_use",
})
ALLOWED_RIGHTS_SCOPES = REQUIRED_PREDICTION_SCOPES | {"redistribution"}
REQUIRED_COLUMNS = {
    "event_key", "fact_key", "fact_value", "source_name",
    "source_url", "retrieved_at_utc",
}


def _utc(value: str) -> str:
    parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include a timezone")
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


def check_source_rights(
    source_name: str,
    rights_registry: dict[str, dict[str, Any]] | None,
) -> tuple[bool, str, list[str]]:
    if rights_registry is None or source_name not in rights_registry:
        return False, "No explicit source-rights review record.", []
    record = rights_registry[source_name]
    if not isinstance(record, dict):
        raise ValueError(f"Rights record must be an object for {source_name}")
    status = str(record.get("status", "")).strip().lower()
    scopes = record.get("scopes", [])
    if not isinstance(scopes, list) or any(not isinstance(scope, str) for scope in scopes):
        raise ValueError(f"Rights scopes must be a list of strings for {source_name}")
    normalized_scopes = sorted(set(scope.strip() for scope in scopes if scope.strip()))
    unknown_scopes = set(normalized_scopes) - ALLOWED_RIGHTS_SCOPES
    if unknown_scopes:
        raise ValueError(f"Unknown source-rights scopes for {source_name}: {sorted(unknown_scopes)}")
    if status != "approved":
        return False, f"Rights status is {status or 'missing'}, not approved.", normalized_scopes
    required = ("reviewed_at_utc", "reviewed_by", "basis_url")
    if any(not str(record.get(key, "")).strip() for key in required):
        return False, "Approved rights record is missing review evidence.", normalized_scopes
    if not str(record["basis_url"]).startswith("https://"):
        return False, "Rights basis must be a direct HTTPS reference.", normalized_scopes
    _utc(str(record["reviewed_at_utc"]))
    if not REQUIRED_PREDICTION_SCOPES.issubset(normalized_scopes):
        missing = sorted(REQUIRED_PREDICTION_SCOPES - set(normalized_scopes))
        return False, "Missing required use scopes: " + ", ".join(missing), normalized_scopes
    return True, "Approved for all required Match-Factor prediction scopes.", normalized_scopes


def audit_observations(
    observations: list[dict[str, str]],
    source_registry: dict[str, str],
    minimum_sources: int = MIN_INDEPENDENT_SOURCES,
    *,
    rights_registry: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Audit facts using only rights-cleared sources and two distinct owners."""
    if minimum_sources != 2:
        raise ValueError("Match-Factor verification threshold is fixed at exactly 2 independent owners")
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)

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
        rights_ok, rights_reason, rights_scopes = check_source_rights(source_name, rights_registry)
        item = dict(row)
        item["source_name"] = source_name
        item["owner_group"] = owner_group
        item["retrieved_at_utc"] = _utc(row["retrieved_at_utc"])
        item["canonical_value"] = _canonical_value(row["fact_value"])
        item["rights_eligible"] = rights_ok
        item["rights_reason"] = rights_reason
        item["permitted_use_scopes"] = rights_scopes
        grouped[(event_key, fact_key)].append(item)

    report = []
    for (event_key, fact_key), rows in sorted(grouped.items()):
        eligible_rows = [row for row in rows if row["rights_eligible"]]
        owner_values: dict[str, set[str]] = defaultdict(set)
        for row in eligible_rows:
            owner_values[row["owner_group"]].add(row["canonical_value"])
        conflicting_owners = sorted(owner for owner, values in owner_values.items() if len(values) > 1)
        distinct_values = {row["canonical_value"] for row in eligible_rows}
        independent_count = len(owner_values)

        if conflicting_owners or len(distinct_values) > 1:
            status = "conflict"
            reason = "Rights-eligible sources disagree; manual resolution and fresh evidence are required."
        elif independent_count >= minimum_sources:
            status = "verified_2plus"
            reason = "At least two independent, rights-cleared upstream owners agree."
        elif not eligible_rows:
            status = "rights_unverified"
            reason = "No source has explicit approval for every required Match-Factor prediction use."
        else:
            status = "unverified"
            reason = f"Only {independent_count} rights-cleared independent owner(s); {minimum_sources} required."

        report.append({
            "event_key": event_key,
            "fact_key": fact_key,
            "status": status,
            "independent_source_count": independent_count,
            "minimum_required": minimum_sources,
            "source_names": sorted({row["source_name"] for row in rows}),
            "eligible_source_names": sorted({row["source_name"] for row in eligible_rows}),
            "excluded_source_names": sorted({row["source_name"] for row in rows if not row["rights_eligible"]}),
            "owner_groups": sorted(owner_values),
            "conflicting_owner_groups": conflicting_owners,
            "required_rights_scopes": sorted(REQUIRED_PREDICTION_SCOPES),
            "reason": reason,
            "observations": [
                {key: row[key] for key in (
                    "source_name", "owner_group", "source_url",
                    "retrieved_at_utc", "fact_value", "rights_eligible",
                    "rights_reason", "permitted_use_scopes"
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


def load_rights_registry(path: str | Path) -> dict[str, dict[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not data:
        raise ValueError("Rights registry must be a non-empty JSON object")
    for source_name, record in data.items():
        if not isinstance(source_name, str) or not isinstance(record, dict):
            raise ValueError("Rights registry must map source names to review objects")
    return data


def load_observations(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"CSV missing columns: {sorted(missing)}")
        return [dict(row) for row in reader]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit Match-Factor facts against two independent, rights-cleared sources"
    )
    parser.add_argument("--csv", required=True, help="Observation CSV")
    parser.add_argument("--registry", required=True, help="Reviewed source-name to owner-group JSON")
    parser.add_argument("--rights-registry", required=True, help="Separate source-name to rights-review JSON")
    parser.add_argument("--output", help="Optional JSON report path")
    args = parser.parse_args()
    report = audit_observations(
        load_observations(args.csv),
        load_registry(args.registry),
        rights_registry=load_rights_registry(args.rights_registry),
    )
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if report and all(row["status"] == "verified_2plus" for row in report) else 2


if __name__ == "__main__":
    raise SystemExit(main())
