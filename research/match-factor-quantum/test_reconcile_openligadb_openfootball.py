import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import reconcile_openligadb_openfootball as reconcile


class ReconcileOpenLigaDBOpenFootballTests(unittest.TestCase):
    def test_normalizes_team_aliases(self):
        self.assertEqual(reconcile.normalize_team("Borussia M'gladbach"), "borussia monchengladbach")
        self.assertEqual(reconcile.normalize_team("FC Bayern München"), "bayern munchen")
        self.assertEqual(reconcile.normalize_team("1. FC Köln"), "koln")
        self.assertEqual(reconcile.normalize_team("FC St. Pauli 1910"), "st pauli")
        self.assertEqual(reconcile.normalize_team("TSG Hoffenheim"), "tsg 1899 hoffenheim")

    def test_exact_match_and_conflict_are_separated(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "pilot.sqlite"
            football = Path(td) / "openfootball.json"
            with sqlite3.connect(db) as con:
                con.execute("""create table events (
                    start_time_utc text, home_name text, away_name text,
                    home_score integer, away_score integer, status text,
                    sport text, source text
                )""")
                con.executemany("insert into events values (?,?,?,?,?,?,?,?)", [
                    ("2025-08-22T18:30:00+00:00", "FC Bayern München", "RB Leipzig", 6, 0,
                     "FINISHED", "FOOTBALL", "OpenLigaDB Community Match Results"),
                    ("2025-08-23T13:30:00+00:00", "Bayer 04 Leverkusen", "TSG 1899 Hoffenheim", 1, 3,
                     "FINISHED", "FOOTBALL", "OpenLigaDB Community Match Results"),
                ])
            football.write_text(json.dumps({"matches": [
                {"date": "2025-08-22", "team1": "FC Bayern München", "team2": "RB Leipzig",
                 "score": {"ft": [6, 0]}},
                {"date": "2025-08-23", "team1": "Bayer Leverkusen", "team2": "TSG 1899 Hoffenheim",
                 "score": {"ft": [1, 2]}},
            ]}), encoding="utf-8")
            report = reconcile.reconcile(db, football)
            self.assertEqual(report["identity_matches"], 2)
            self.assertEqual(report["exact_score_matches"], 1)
            self.assertEqual(report["score_conflicts"], 1)
            self.assertEqual(report["verified_rows_promoted"], 0)

    def test_missing_reference_score_is_not_misclassified_as_unmatched(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "pilot.sqlite"
            football = Path(td) / "openfootball.json"
            with sqlite3.connect(db) as con:
                con.execute("""create table events (
                    start_time_utc text, home_name text, away_name text,
                    home_score integer, away_score integer, status text,
                    sport text, source text
                )""")
                con.execute("insert into events values (?,?,?,?,?,?,?,?)", (
                    "2025-08-24T15:30:00+00:00", "Borussia Mönchengladbach",
                    "Hamburger SV", 0, 0, "FINISHED", "FOOTBALL",
                    "OpenLigaDB Community Match Results"
                ))
            football.write_text(json.dumps({"matches": [
                {"date": "2025-08-24", "team1": "Borussia Mönchengladbach",
                 "team2": "Hamburger SV", "score": [0, 0]}
            ]}), encoding="utf-8")
            report = reconcile.reconcile(db, football)
            self.assertEqual(report["identity_matches"], 1)
            self.assertEqual(report["completed_matches_without_reference_score"], 1)
            self.assertEqual(report["unmatched_openligadb_rows"], 0)
            self.assertEqual(report["verified_rows_promoted"], 0)

    def test_scheduled_fixture_is_not_counted_as_missing_result(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "pilot.sqlite"
            football = Path(td) / "openfootball.json"
            with sqlite3.connect(db) as con:
                con.execute("""create table events (
                    start_time_utc text, home_name text, away_name text,
                    home_score integer, away_score integer, status text,
                    sport text, source text
                )""")
                con.execute("insert into events values (?,?,?,?,?,?,?,?)", (
                    "2026-12-05T14:30:00+00:00", "FC Bayern München",
                    "RB Leipzig", None, None, "SCHEDULED", "FOOTBALL",
                    "OpenLigaDB Community Match Results"
                ))
            football.write_text(json.dumps({"matches": [
                {"date": "2026-12-05", "team1": "FC Bayern München",
                 "team2": "RB Leipzig", "score": None}
            ]}), encoding="utf-8")
            report = reconcile.reconcile(db, football)
            self.assertEqual(report["identity_matches"], 1)
            self.assertEqual(report["scheduled_openligadb_fixtures"], 1)
            self.assertEqual(report["completed_matches_without_reference_score"], 0)
            self.assertEqual(report["score_conflicts"], 0)

    def test_rejects_bad_reference_payload(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "pilot.sqlite"
            football = Path(td) / "bad.json"
            with sqlite3.connect(db) as con:
                con.execute("""create table events (
                    start_time_utc text, home_name text, away_name text,
                    home_score integer, away_score integer, status text,
                    sport text, source text
                )""")
            football.write_text("[]", encoding="utf-8")
            with self.assertRaises(ValueError):
                reconcile.reconcile(db, football)


if __name__ == "__main__":
    unittest.main()
