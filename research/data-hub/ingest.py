#!/usr/bin/env python3
"""Sport-agnostic, raw-first CSV/JSONL ingestion into SQLite.

No network fetching or arbitrary URL access. Streams CSV/JSONL in batches and
preserves the full source row as JSON for later sport-specific normalisation.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS raw_records (
    id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL,
    sport TEXT NOT NULL,
    dataset TEXT NOT NULL,
    source_file TEXT NOT NULL,
    event_date TEXT,
    entity_key TEXT,
    row_hash TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    ingested_at TEXT NOT NULL,
    UNIQUE(source_id, dataset, row_hash)
);
CREATE INDEX IF NOT EXISTS idx_raw_sport_date ON raw_records(sport, event_date);
CREATE INDEX IF NOT EXISTS idx_raw_source ON raw_records(source_id, dataset);
"""


def open_text(path: Path):
    return gzip.open(path, "rt", encoding="utf-8-sig", newline="") if path.suffix == ".gz" else path.open("r", encoding="utf-8-sig", newline="")


def iter_rows(path: Path) -> Iterator[dict[str, Any]]:
    name = path.name[:-3] if path.name.endswith(".gz") else path.name
    if name.endswith(".csv"):
        with open_text(path) as stream:
            for row in csv.DictReader(stream):
                yield dict(row)
    elif name.endswith((".jsonl", ".ndjson")):
        with open_text(path) as stream:
            for line_no, line in enumerate(stream, 1):
                if line.strip():
                    item = json.loads(line)
                    if not isinstance(item, dict):
                        item = {"value": item}
                    yield item
    elif name.endswith(".json"):
        with open_text(path) as stream:
            obj = json.load(stream)
        if isinstance(obj, list):
            for item in obj:
                yield item if isinstance(item, dict) else {"value": item}
        elif isinstance(obj, dict):
            # A single JSON document is kept as one raw record.
            yield obj
        else:
            yield {"value": obj}
    else:
        raise ValueError(f"Unsupported file format: {path.name}")


def pick(row: dict[str, Any], names: tuple[str, ...]) -> str | None:
    for name in names:
        value = row.get(name)
        if value not in (None, ""):
            return str(value)[:120]
    return None


def init_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as db:
        db.executescript(SCHEMA)


def ingest(db_path: Path, file_path: Path, source_id: str, sport: str,
           dataset: str, batch_size: int = 1000) -> dict[str, int]:
    init_db(db_path)
    inserted = skipped = 0
    now = datetime.now(timezone.utc).isoformat()
    sql = """INSERT OR IGNORE INTO raw_records
        (source_id,sport,dataset,source_file,event_date,entity_key,row_hash,payload_json,ingested_at)
        VALUES (?,?,?,?,?,?,?,?,?)"""
    batch = []
    with sqlite3.connect(db_path) as db:
        for row in iter_rows(file_path):
            payload = json.dumps(row, ensure_ascii=False, separators=(",", ":"), default=str)
            digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            batch.append((
                source_id, sport.upper(), dataset, file_path.name,
                pick(row, ("event_date", "date", "game_date", "match_date", "start_time", "commence_time")),
                pick(row, ("event_id", "game_id", "match_id", "fixture_id", "player_id", "athlete_id", "team_id")),
                digest, payload, now,
            ))
            if len(batch) >= batch_size:
                before = db.total_changes
                db.executemany(sql, batch)
                inserted += db.total_changes - before
                skipped += len(batch) - (db.total_changes - before)
                batch.clear()
        if batch:
            before = db.total_changes
            db.executemany(sql, batch)
            inserted += db.total_changes - before
            skipped += len(batch) - (db.total_changes - before)
    return {"inserted": inserted, "duplicates_skipped": skipped}


def stats(db_path: Path) -> dict[str, Any]:
    with sqlite3.connect(db_path) as db:
        total = db.execute("SELECT COUNT(*) FROM raw_records").fetchone()[0]
        sports = db.execute("SELECT sport,COUNT(*) FROM raw_records GROUP BY sport ORDER BY COUNT(*) DESC").fetchall()
        sources = db.execute("SELECT source_id,dataset,COUNT(*) FROM raw_records GROUP BY source_id,dataset ORDER BY COUNT(*) DESC").fetchall()
    return {"rows": total, "by_sport": sports, "by_source_dataset": sources}


def main() -> int:
    parser = argparse.ArgumentParser(description="MFQ universal sports data ingestion")
    sub = parser.add_subparsers(dest="command", required=True)
    p_init = sub.add_parser("init")
    p_init.add_argument("--db", required=True, type=Path)
    p_ingest = sub.add_parser("ingest")
    p_ingest.add_argument("--db", required=True, type=Path)
    p_ingest.add_argument("--file", required=True, type=Path)
    p_ingest.add_argument("--source-id", required=True)
    p_ingest.add_argument("--sport", required=True)
    p_ingest.add_argument("--dataset", required=True)
    p_ingest.add_argument("--batch-size", type=int, default=1000)
    p_stats = sub.add_parser("stats")
    p_stats.add_argument("--db", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "init":
            init_db(args.db)
            result = {"database": str(args.db), "status": "ready"}
        elif args.command == "ingest":
            if not args.file.is_file():
                raise FileNotFoundError(args.file)
            if not 1 <= args.batch_size <= 50000:
                raise ValueError("batch-size must be between 1 and 50000")
            result = ingest(args.db, args.file, args.source_id, args.sport, args.dataset, args.batch_size)
            result["database"] = str(args.db)
        else:
            result = stats(args.db)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
