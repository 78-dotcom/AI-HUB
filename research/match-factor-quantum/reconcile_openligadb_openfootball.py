"""Reconcile OpenLigaDB staging rows against OpenFootball season JSON.

This produces candidate corroboration only. It never writes to Supabase or
promotes rows to verified history. Ambiguous identities and score conflicts
remain blocked.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any


ALIASES = {
    "1 fc heidenheim 1846": "heidenheim",
    "vfl heidenheim": "heidenheim",
    "vfl wolfsburg": "wolfsburg",
    "1 fc union berlin": "union berlin",
    "fc st pauli": "st pauli",
    "sc freiburg": "freiburg",
    "1 fsv mainz 05": "mainz",
    "sv werder bremen": "werder bremen",
    "1 fc koln": "koln",
    "bayer 04 leverkusen": "bayer leverkusen",
    "borussia m gladbach": "borussia monchengladbach",
    "fc bayern munchen": "bayern munchen",
    "fc st pauli 1910": "st pauli",
    "tsg hoffenheim": "tsg 1899 hoffenheim",
}


def normalize_team(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Team name must be a non-empty string")
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^a-zA-Z0-9]+", " ", value).casefold().strip()
    value = re.sub(r"\s+", " ", value)
    return ALIASES.get(value, value)


def _key(day: str, home: str, away: str) -> tuple[str, str, str]:
    return day[:10], normalize_team(home), normalize_team(away)


def _openfootball_matches(payload: Any) -> dict[tuple[str, str, str], list[tuple[int, int] | None]]:
    if not isinstance(payload, dict) or not isinstance(payload.get("matches"), list):
        raise ValueError("OpenFootball payload must contain a matches array")
    result: dict[tuple[str, str, str], list[tuple[int, int] | None]] = defaultdict(list)
    for match in payload["matches"]:
        if not isinstance(match, dict):
            continue
        score = match.get("score")
        ft = score.get("ft") if isinstance(score, dict) else None
        parsed_score = (
            (ft[0], ft[1])
            if isinstance(ft, list) and len(ft) == 2 and all(isinstance(x, int) for x in ft)
            else None
        )
        key = _key(match.get("date", ""), match.get("team1", ""), match.get("team2", ""))
        result[key].append(parsed_score)
    return result


def reconcile(sqlite_path: str | Path, openfootball_path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(openfootball_path).read_text(encoding="utf-8"))
    reference = _openfootball_matches(payload)
    with sqlite3.connect(sqlite_path) as con:
        rows = con.execute("""
            select start_time_utc, home_name, away_name, home_score, away_score, status
            from events
            where sport='FOOTBALL' and source='OpenLigaDB Community Match Results'
        """).fetchall()

    seen: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for day, home, away, home_score, away_score, status in rows:
        key = _key(day or "", home, away)
        score = (home_score, away_score) if home_score is not None and away_score is not None else None
        seen[key].append({"score": score, "status": status})

    matched = exact = conflicts = ambiguous = missing = 0
    matched_scheduled = matched_completed = 0
    total_scheduled = total_completed = 0
    unmatched_completed = []
    unmatched_scheduled = []
    conflict_rows = []
    for key, records in seen.items():
        if len(records) != 1:
            ambiguous += 1
            continue
        record = records[0]
        is_completed = record["status"] in {"FINISHED", "FINISHED_SCORE_UNRESOLVED"}
        if is_completed:
            total_completed += 1
        else:
            total_scheduled += 1
        ref_scores = reference.get(key)
        if not ref_scores:
            item = {"event": key, "status": record["status"]}
            if is_completed:
                unmatched_completed.append(item)
            else:
                unmatched_scheduled.append(item)
            continue
        if len(ref_scores) != 1:
            ambiguous += 1
            continue
        matched += 1
        if not is_completed:
            matched_scheduled += 1
            continue
        matched_completed += 1
        score = record["score"]
        reference_score = ref_scores[0]
        if score is None or reference_score is None:
            missing += 1
        elif score == reference_score:
            exact += 1
        else:
            conflicts += 1
            conflict_rows.append({
                "event": key,
                "openligadb_score": list(score),
                "openfootball_score": list(reference_score),
            })

    return {
        "openligadb_fixture_rows": len(rows),
        "openligadb_completed_fixtures_total": total_completed,
        "openligadb_scheduled_fixtures_total": total_scheduled,
        "matched_completed_fixtures": matched_completed,
        "matched_scheduled_fixtures": matched_scheduled,
        "openfootball_fixture_rows": sum(len(v) for v in reference.values()),
        "openfootball_rows_with_full_time_score": sum(sum(score is not None for score in v) for v in reference.values()),
        "identity_matches": matched,
        "exact_score_matches": exact,
        "score_conflicts": conflicts,
        "completed_matches_without_reference_score": missing,
        "ambiguous_identities": ambiguous,
        "unmatched_completed_fixtures": len(unmatched_completed),
        "unmatched_scheduled_fixtures": len(unmatched_scheduled),
        "unmatched_completed_examples": unmatched_completed[:100],
        "unmatched_scheduled_examples": unmatched_scheduled[:100],
        "conflict_examples": conflict_rows[:100],
        "verified_rows_promoted": 0,
        "status": "candidate_only_manual_owner_provenance_review_required",
    }



def main() -> None:
    parser = argparse.ArgumentParser(description="Candidate-only OpenLigaDB/OpenFootball reconciliation")
    parser.add_argument("--sqlite", required=True)
    parser.add_argument("--openfootball-json", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()
    report = reconcile(args.sqlite, args.openfootball_json)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    if report["score_conflicts"] or report["ambiguous_identities"] or report["unmatched_completed_fixtures"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
