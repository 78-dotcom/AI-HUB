"""Audit scoped Primary + independent Control assignments; never merge QC into features."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PRIMARY_SCOPES = frozenset({
    "collection", "storage", "model_training", "prediction_generation",
    "public_output", "commercial_use",
})
CONTROL_SCOPES = frozenset({"collection", "quality_validation"})
ALLOWED_RIGHTS_SCOPES = PRIMARY_SCOPES | CONTROL_SCOPES | {"redistribution"}
REQUIRED_COLUMNS = {
    "sport", "competition", "field_group", "source_role", "source_name",
    "source_url", "valid_from_utc", "valid_to_utc",
}


def _utc(value: str, *, optional: bool = False) -> datetime | None:
    raw = str(value or "").strip()
    if not raw and optional:
        return None
    if not raw:
        raise ValueError("timestamp is required")
    parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include a timezone")
    return parsed.astimezone(timezone.utc)


def check_source_rights(
    source_name: str,
    source_role: str,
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
    normalized = sorted(set(scope.strip() for scope in scopes if scope.strip()))
    unknown = set(normalized) - ALLOWED_RIGHTS_SCOPES
    if unknown:
        raise ValueError(f"Unknown source-rights scopes for {source_name}: {sorted(unknown)}")
    if status != "approved":
        return False, f"Rights status is {status or 'missing'}, not approved.", normalized
    for key in ("reviewed_at_utc", "reviewed_by", "basis_url"):
        if not str(record.get(key, "")).strip():
            return False, "Approved rights record is missing review evidence.", normalized
    if not str(record["basis_url"]).startswith("https://"):
        return False, "Rights basis must be a direct HTTPS reference.", normalized
    _utc(str(record["reviewed_at_utc"]))
    required = PRIMARY_SCOPES if source_role == "primary" else CONTROL_SCOPES
    if not required.issubset(normalized):
        missing = sorted(required - set(normalized))
        return False, "Missing role-specific rights scopes: " + ", ".join(missing), normalized
    return True, f"Approved for {source_role} role.", normalized


def audit_assignments(
    assignments: list[dict[str, str]],
    source_registry: dict[str, str],
    *,
    rights_registry: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Check one Primary and one independent QC Control per non-overlapping scope.

    Control records are assignment/audit metadata only. They are never emitted
    as feature records or counted as a second model-data source.
    """
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for raw in assignments:
        missing = REQUIRED_COLUMNS - set(raw)
        if missing:
            raise ValueError(f"Assignment missing columns: {sorted(missing)}")
        sport = str(raw["sport"]).strip().upper()
        competition = str(raw["competition"]).strip()
        field_group = str(raw["field_group"]).strip()
        role = str(raw["source_role"]).strip().lower()
        source_name = str(raw["source_name"]).strip()
        source_url = str(raw["source_url"]).strip()
        if not all((sport, competition, field_group, source_name)):
            raise ValueError("sport, competition, field_group and source_name are required")
        if role not in {"primary", "control"}:
            raise ValueError("source_role must be 'primary' or 'control'")
        if not source_url.startswith("https://"):
            raise ValueError(f"Invalid HTTPS source_url for {source_name}")
        if source_name not in source_registry:
            raise ValueError(f"Source is not in the reviewed ownership registry: {source_name}")
        owner = str(source_registry[source_name]).strip()
        if not owner:
            raise ValueError(f"Empty upstream owner for source: {source_name}")
        start = _utc(raw["valid_from_utc"])
        end = _utc(raw.get("valid_to_utc", ""), optional=True)
        if end is not None and end <= start:
            raise ValueError("valid_to_utc must be later than valid_from_utc")
        rights_ok, rights_reason, scopes = check_source_rights(source_name, role, rights_registry)
        grouped[(sport, competition, field_group)].append({
            "sport": sport, "competition": competition, "field_group": field_group,
            "source_role": role, "source_name": source_name, "source_url": source_url,
            "owner_group": owner, "valid_from_utc": start, "valid_to_utc": end,
            "rights_eligible": rights_ok, "rights_reason": rights_reason,
            "permitted_use_scopes": scopes,
        })

    report: list[dict[str, Any]] = []
    for scope, rows in sorted(grouped.items()):
        problems: list[str] = []
        primaries = [r for r in rows if r["source_role"] == "primary"]
        controls = [r for r in rows if r["source_role"] == "control"]
        for row in rows:
            if not row["rights_eligible"]:
                problems.append(f"{row['source_role']} {row['source_name']}: {row['rights_reason']}")
        for role_rows in (primaries, controls):
            for i, left in enumerate(role_rows):
                for right in role_rows[i + 1:]:
                    left_end = left["valid_to_utc"] or datetime.max.replace(tzinfo=timezone.utc)
                    right_end = right["valid_to_utc"] or datetime.max.replace(tzinfo=timezone.utc)
                    if left["valid_from_utc"] < right_end and right["valid_from_utc"] < left_end:
                        problems.append(f"Overlapping {left['source_role']} assignments: {left['source_name']} / {right['source_name']}")
        for primary in primaries:
            p_end = primary["valid_to_utc"] or datetime.max.replace(tzinfo=timezone.utc)
            matches = [
                control for control in controls
                if control["owner_group"] != primary["owner_group"]
                and control["valid_from_utc"] <= primary["valid_from_utc"]
                and (control["valid_to_utc"] or datetime.max.replace(tzinfo=timezone.utc)) >= p_end
            ]
            if len(matches) != 1:
                problems.append(f"Primary {primary['source_name']} must have exactly one independent Control covering its full validity period.")
            elif not matches[0]["rights_eligible"]:
                problems.append(f"Control {matches[0]['source_name']} is not rights-cleared for QC.")
        for control in controls:
            c_end = control["valid_to_utc"] or datetime.max.replace(tzinfo=timezone.utc)
            matches = [
                primary for primary in primaries
                if primary["owner_group"] != control["owner_group"]
                and primary["valid_from_utc"] <= control["valid_from_utc"]
                and (primary["valid_to_utc"] or datetime.max.replace(tzinfo=timezone.utc)) >= c_end
            ]
            if len(matches) != 1:
                problems.append(f"Control {control['source_name']} must pair with exactly one independent Primary covering its full validity period.")
        if len(primaries) == 0:
            problems.append("No Primary data source is assigned.")
        if len(controls) == 0:
            problems.append("No independent Control QC check is assigned.")
        if not primaries or not controls:
            status = "blocked"
        elif problems:
            status = "blocked"
        else:
            status = "ready"
        report.append({
            "sport": scope[0], "competition": scope[1], "field_group": scope[2],
            "status": status,
            "primary_source": [
                {"source_name": r["source_name"], "owner_group": r["owner_group"]}
                for r in primaries
            ],
            "control_check": [
                {"source_name": r["source_name"], "owner_group": r["owner_group"]}
                for r in controls
            ],
            "control_is_feature_source": False,
            "third_source_required": False,
            "problems": sorted(set(problems)),
        })
    return report


def load_registry(path: str | Path) -> dict[str, str]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not data:
        raise ValueError("Source registry must be a non-empty JSON object")
    if any(not isinstance(k, str) or not isinstance(v, str) for k, v in data.items()):
        raise ValueError("Source registry must map source names to upstream-owner strings")
    return data


def load_rights_registry(path: str | Path) -> dict[str, dict[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not data:
        raise ValueError("Rights registry must be a non-empty JSON object")
    if any(not isinstance(k, str) or not isinstance(v, dict) for k, v in data.items()):
        raise ValueError("Rights registry must map source names to review objects")
    return data


def load_assignments(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"CSV missing columns: {sorted(missing)}")
        return [dict(row) for row in reader]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit one Primary data source plus one independent QC Control per scoped stream"
    )
    parser.add_argument("--csv", required=True, help="Scoped source-role assignment CSV")
    parser.add_argument("--registry", required=True, help="Reviewed source-name to upstream-owner JSON")
    parser.add_argument("--rights-registry", required=True, help="Source-name to role-specific rights review JSON")
    parser.add_argument("--output", help="Optional JSON report path")
    args = parser.parse_args()
    report = audit_assignments(
        load_assignments(args.csv), load_registry(args.registry),
        rights_registry=load_rights_registry(args.rights_registry),
    )
    rendered = json.dumps(report, ensure_ascii=False, indent=2, default=lambda x: x.isoformat())
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if report and all(row["status"] == "ready" for row in report) else 2


if __name__ == "__main__":
    raise SystemExit(main())
