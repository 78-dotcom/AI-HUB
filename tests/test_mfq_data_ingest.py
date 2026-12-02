import importlib.util
import sys
import tempfile
import unittest
import sqlite3
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / 'research' / 'match-factor-quantum' / 'data_ingest.py'
SPEC = importlib.util.spec_from_file_location('mfq_data_ingest', MODULE)
ingest = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = ingest
SPEC.loader.exec_module(ingest)

class DataIngestionTests(unittest.TestCase):
    def test_timezone_requires_offset(self):
        self.assertEqual(ingest.parse_utc('2026-12-02T18:00:00Z'), '2026-12-02T18:00:00+00:00')
        with self.assertRaises(ValueError): ingest.parse_utc('2026-12-02T18:00:00')

    def test_nhl_normalization(self):
        row = ingest.normalize_nhl_game({'id': 42, 'startTimeUTC': '2026-12-02T18:00:00Z', 'gameState': 'FUT', 'homeTeam': {'name': {'default': 'Home'}}, 'awayTeam': {'name': {'default': 'Away'}}}, '2026-12-02T17:00:00+00:00')
        self.assertEqual(row['event_id'], 'NHL:nhle:42')
        self.assertEqual(row['home_name'], 'Home')

    def test_nhl_live_ingestion_is_disabled_without_permission(self):
        with self.assertRaises(PermissionError):
            ingest.sync_nhl('2026-12-02', 'unused.sqlite')

    def test_football_normalization(self):
        row = ingest.normalize_football_match({'id': 7, 'utcDate': '2026-12-02T18:00:00Z', 'status': 'FINISHED', 'homeTeam': {'name': 'A'}, 'awayTeam': {'name': 'B'}, 'score': {'fullTime': {'home': 2, 'away': 1}}}, '2026-12-02T17:00:00+00:00')
        self.assertEqual((row['home_score'], row['away_score']), (2, 1))

    def test_snapshot_is_saved_and_event_upserted(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / 'events.sqlite'
            raw = {'id': 1}
            row = {'event_id':'NHL:test:1','sport':'NHL','start_time_utc':'2026-12-03T19:00:00+00:00','home_name':'A','away_name':'B','status':'FUT','home_score':None,'away_score':None,'competition':None,'season':'2026','source':'test','source_event_id':'1','captured_at_utc':'2026-12-02T17:00:00+00:00','raw':raw}
            self.assertEqual(ingest.save_batch(db, 'test', 'https://example.test', [raw], [row]), 1)
            with sqlite3.connect(db) as con:
                self.assertEqual(con.execute('SELECT count(*) FROM events').fetchone()[0], 1)
                self.assertEqual(con.execute('SELECT count(*) FROM snapshots').fetchone()[0], 1)

if __name__ == '__main__': unittest.main()