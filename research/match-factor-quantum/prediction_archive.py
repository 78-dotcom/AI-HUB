"""Append-only prospective archive for Match-Factor predictions and odds.

Records are written before kickoff, timestamped in UTC, and never silently
rewritten. This is a local SQLite research archive; it does not fetch sports
data or bookmaker prices and does not imply source licensing.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import csv
import json
import math
import sqlite3
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS predictions (
  prediction_id TEXT PRIMARY KEY,
  event_id TEXT NOT NULL,
  sport TEXT NOT NULL,
  market TEXT NOT NULL,
  kickoff_utc TEXT NOT NULL,
  prediction_time_utc TEXT NOT NULL,
  probabilities_json TEXT NOT NULL,
  model_name TEXT NOT NULL,
  model_version TEXT NOT NULL,
  data_sources_json TEXT NOT NULL,
  feature_snapshot_sha256 TEXT,
  notes TEXT NOT NULL DEFAULT '',
  created_at_utc TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_predictions_event_market
  ON predictions(event_id, market, prediction_time_utc);
CREATE UNIQUE INDEX IF NOT EXISTS idx_predictions_unique_model_market
  ON predictions(event_id, market, model_name, model_version);
CREATE TABLE IF NOT EXISTS odds_snapshots (
  odds_snapshot_id TEXT PRIMARY KEY,
  prediction_id TEXT NOT NULL REFERENCES predictions(prediction_id),
  bookmaker TEXT NOT NULL,
  captured_at_utc TEXT NOT NULL,
  odds_json TEXT NOT NULL,
  source_name TEXT NOT NULL,
  source_url TEXT NOT NULL DEFAULT '',
  created_at_utc TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_odds_prediction_time
  ON odds_snapshots(prediction_id, captured_at_utc);
CREATE TABLE IF NOT EXISTS settlements (
  prediction_id TEXT PRIMARY KEY REFERENCES predictions(prediction_id),
  actual TEXT NOT NULL,
  settlement_rule TEXT NOT NULL,
  settled_at_utc TEXT NOT NULL,
  source_name TEXT NOT NULL,
  source_url TEXT NOT NULL DEFAULT '',
  notes TEXT NOT NULL DEFAULT ''
);
"""

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()

def parse_utc(value: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Timestamp is required")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Timestamp must include a timezone")
    return dt.astimezone(timezone.utc)

def canonical_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)

def validate_probabilities(probabilities: dict) -> dict:
    if not isinstance(probabilities, dict) or len(probabilities) < 2:
        raise ValueError("probabilities must be an object with at least two outcomes")
    normalized = {}
    for key, raw in probabilities.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError("Outcome keys must be non-empty strings")
        if isinstance(raw, bool):
            raise ValueError("Probabilities must be numeric, not boolean")
        value = float(raw)
        if not math.isfinite(value) or value < 0 or value > 1:
            raise ValueError("Probabilities must be finite values in [0, 1]")
        normalized[key] = value
    if not math.isclose(sum(normalized.values()), 1.0, rel_tol=0, abs_tol=1e-6):
        raise ValueError("Probabilities must sum to 1 within 1e-6")
    return normalized

def validate_odds(odds: dict, expected_outcomes=None) -> dict:
    if not isinstance(odds, dict) or len(odds) < 2:
        raise ValueError("odds must be a complete market object with at least two outcomes")
    checked = {}
    for key, raw in odds.items():
        if not isinstance(key, str) or not key.strip() or isinstance(raw, bool):
            raise ValueError("Invalid odds outcome")
        value = float(raw)
        if not math.isfinite(value) or value <= 1:
            raise ValueError("Decimal odds must be finite and greater than 1")
        checked[key] = value
    if expected_outcomes is not None and set(checked) != set(expected_outcomes):
        raise ValueError("Odds outcomes must exactly match prediction outcomes")
    return checked

@contextmanager
def connect(db_path):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        con.executescript(SCHEMA)
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()

def add_prediction(db_path: str, record: dict) -> str:
    required = ("event_id", "sport", "market", "kickoff_utc",
                "prediction_time_utc", "model_name", "model_version")
    missing = [k for k in required if not str(record.get(k, "")).strip()]
    if missing:
        raise ValueError(f"Missing required prediction fields: {missing}")
    kickoff = parse_utc(record["kickoff_utc"])
    predicted = parse_utc(record["prediction_time_utc"])
    if predicted >= kickoff:
        raise ValueError("Prediction must be archived strictly before kickoff")
    probabilities = validate_probabilities(record.get("probabilities"))
    sources = record.get("data_sources")
    if not isinstance(sources, list) or not sources:
        raise ValueError("data_sources must be a non-empty list with provenance")
    for source in sources:
        if not isinstance(source, dict) or not source.get("name") or not source.get("captured_at_utc"):
            raise ValueError("Each data source needs name and captured_at_utc")
        captured = parse_utc(source["captured_at_utc"])
        if captured > predicted:
            raise ValueError("A data source snapshot cannot be captured after prediction time")
        if source.get("rights_verified") is not True:
            raise ValueError("Data source rights must be explicitly verified before archiving")
    created_dt = datetime.now(timezone.utc)
    if created_dt >= kickoff:
        raise ValueError("Backfilled predictions are prohibited: archive write must occur before kickoff")
    if predicted > created_dt + timedelta(seconds=30):
        raise ValueError("Prediction timestamp cannot be in the future")
    prediction_id = str(record.get("prediction_id") or uuid.uuid4())
    created = created_dt.isoformat()
    with connect(db_path) as con:
        con.execute("""INSERT INTO predictions
          (prediction_id,event_id,sport,market,kickoff_utc,prediction_time_utc,
           probabilities_json,model_name,model_version,data_sources_json,
           feature_snapshot_sha256,notes,created_at_utc)
          VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
          (prediction_id, record["event_id"], record["sport"].upper(),
           record["market"], kickoff.isoformat(), predicted.isoformat(),
           canonical_json(probabilities), record["model_name"], record["model_version"],
           canonical_json(sources), record.get("feature_snapshot_sha256"),
           record.get("notes", ""), created))
    return prediction_id

def add_odds(db_path: str, prediction_id: str, bookmaker: str,
             captured_at_utc: str, odds: dict, source_name: str,
             source_url: str = "") -> str:
    if not all(str(x).strip() for x in (prediction_id, bookmaker, source_name)):
        raise ValueError("prediction_id, bookmaker and source_name are required")
    captured = parse_utc(captured_at_utc)
    created_dt = datetime.now(timezone.utc)
    snapshot_id = str(uuid.uuid4())
    with connect(db_path) as con:
        row = con.execute("SELECT kickoff_utc, probabilities_json FROM predictions WHERE prediction_id=?",
                          (prediction_id,)).fetchone()
        if row is None:
            raise KeyError(f"Unknown prediction_id: {prediction_id}")
        kickoff = parse_utc(row["kickoff_utc"])
        if created_dt >= kickoff:
            raise ValueError("Backfilled odds are prohibited: archive write must occur before kickoff")
        if captured >= kickoff:
            raise ValueError("Odds snapshot must be captured before kickoff")
        if captured > created_dt + timedelta(seconds=30):
            raise ValueError("Odds capture timestamp cannot be in the future")
        checked = validate_odds(odds, set(json.loads(row["probabilities_json"])))
        con.execute("""INSERT INTO odds_snapshots
          (odds_snapshot_id,prediction_id,bookmaker,captured_at_utc,odds_json,
           source_name,source_url,created_at_utc) VALUES(?,?,?,?,?,?,?,?)""",
          (snapshot_id, prediction_id, bookmaker, captured.isoformat(),
           canonical_json(checked), source_name, source_url, created_dt.isoformat()))
    return snapshot_id

def settle_prediction(db_path: str, prediction_id: str, actual: str,
                      settlement_rule: str, settled_at_utc: str,
                      source_name: str, source_url: str = "", notes: str = ""):
    if not all(str(x).strip() for x in (actual, settlement_rule, source_name)):
        raise ValueError("actual, settlement_rule and source_name are required")
    settled = parse_utc(settled_at_utc)
    with connect(db_path) as con:
        row = con.execute("SELECT kickoff_utc, probabilities_json FROM predictions WHERE prediction_id=?",
                          (prediction_id,)).fetchone()
        if row is None:
            raise KeyError(f"Unknown prediction_id: {prediction_id}")
        if settled < parse_utc(row["kickoff_utc"]):
            raise ValueError("Settlement timestamp cannot precede kickoff")
        if actual not in json.loads(row["probabilities_json"]):
            raise ValueError("Actual outcome is not in the archived market outcomes")
        con.execute("""INSERT INTO settlements
          (prediction_id,actual,settlement_rule,settled_at_utc,source_name,source_url,notes)
          VALUES(?,?,?,?,?,?,?)""",
          (prediction_id, actual, settlement_rule, settled.isoformat(), source_name, source_url, notes))

def export_backtest_csv(db_path: str, output_path: str):
    with connect(db_path) as con:
        rows = con.execute("""SELECT p.event_id,p.sport,p.market,p.prediction_time_utc,
          p.kickoff_utc,p.probabilities_json,p.model_name,p.model_version,s.actual,
          (SELECT o.odds_json FROM odds_snapshots o
           WHERE o.prediction_id=p.prediction_id ORDER BY o.captured_at_utc DESC LIMIT 1) AS odds_json
          FROM predictions p JOIN settlements s USING(prediction_id)
          ORDER BY p.kickoff_utc,p.event_id,p.market""").fetchall()
    fields = ["event_id","sport","market","prediction_time_utc","kickoff_utc",
              "probabilities_json","odds_json","actual","model_name","model_version"]
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row[k] if row[k] is not None else "" for k in fields})
    return len(rows)

def main():
    parser = argparse.ArgumentParser(description="Append-only Match-Factor prospective archive")
    parser.add_argument("--db", default="data/match_factor_archive.sqlite")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    add = sub.add_parser("add-prediction"); add.add_argument("--json", required=True)
    odds = sub.add_parser("add-odds"); odds.add_argument("--prediction-id", required=True)
    odds.add_argument("--bookmaker", required=True); odds.add_argument("--captured-at-utc", required=True)
    odds.add_argument("--odds-json", required=True); odds.add_argument("--source-name", required=True)
    odds.add_argument("--source-url", default="")
    settle = sub.add_parser("settle"); settle.add_argument("--prediction-id", required=True)
    settle.add_argument("--actual", required=True); settle.add_argument("--settlement-rule", required=True)
    settle.add_argument("--settled-at-utc", required=True); settle.add_argument("--source-name", required=True)
    settle.add_argument("--source-url", default=""); settle.add_argument("--notes", default="")
    export = sub.add_parser("export"); export.add_argument("--csv", required=True)
    args = parser.parse_args()
    if args.command == "init":
        with connect(args.db): pass
        print(f"Initialized {args.db}")
    elif args.command == "add-prediction":
        record = json.loads(Path(args.json).read_text(encoding="utf-8"))
        print(add_prediction(args.db, record))
    elif args.command == "add-odds":
        print(add_odds(args.db,args.prediction_id,args.bookmaker,args.captured_at_utc,
                       json.loads(args.odds_json),args.source_name,args.source_url))
    elif args.command == "settle":
        settle_prediction(args.db,args.prediction_id,args.actual,args.settlement_rule,
                          args.settled_at_utc,args.source_name,args.source_url,args.notes)
        print("Settlement archived")
    elif args.command == "export":
        print(f"Exported {export_backtest_csv(args.db,args.csv)} settled predictions to {args.csv}")

if __name__ == "__main__":
    main()
