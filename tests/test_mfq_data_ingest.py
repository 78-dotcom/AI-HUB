import csv
import importlib.util
import sys
import tempfile
import unittest
import sqlite3
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / 'research' / 'match-factor-quantum' / 'data_ingest.py'
sys.path.insert(0, str(MODULE.parent))
SPEC = importlib.util.spec_from_file_location('mfq_data_ingest', MODULE)
ingest = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = ingest
SPEC.loader.exec_module(ingest)

class DataIngestionTests(unittest.TestCase):
    def test_all_eight_match_factor_directions_are_registered(self):
        self.assertEqual(ingest.SPORTS, {
            'NHL', 'NBA', 'KHL', 'FOOTBALL', 'TENNIS',
            'AMERICAN_FOOTBALL', 'VOLLEYBALL', 'MLB',
        })

    def write_csv(self, path, headers, row):
        with path.open('w', newline='', encoding='utf-8') as stream:
            writer = csv.writer(stream)
            writer.writerow(headers)
            writer.writerow(row)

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

    def test_football_live_ingestion_requires_license_approval(self):
        import os
        previous = os.environ.pop('FOOTBALL_DATA_USE_APPROVED', None)
        try:
            with self.assertRaises(PermissionError):
                ingest.sync_football('2026-12-02', 'unused.sqlite', 'dummy-token')
        finally:
            if previous is not None:
                os.environ['FOOTBALL_DATA_USE_APPROVED'] = previous

    def test_football_normalization(self):
        row = ingest.normalize_football_match({'id': 7, 'utcDate': '2026-12-02T18:00:00Z', 'status': 'FINISHED', 'homeTeam': {'name': 'A'}, 'awayTeam': {'name': 'B'}, 'score': {'fullTime': {'home': 2, 'away': 1}}}, '2026-12-02T17:00:00+00:00')
        self.assertEqual((row['home_score'], row['away_score']), (2, 1))

    def test_csv_import_requires_rights_columns(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'events.csv'
            self.write_csv(path, ['source_event_id', 'start_time_utc', 'home_name', 'away_name'],
                           ['x', '2026-12-03T19:00:00Z', 'A', 'B'])
            with self.assertRaises(ValueError):
                ingest.import_normalized_csv(path, 'NBA', Path(td) / 'db.sqlite')

    def test_csv_import_rejects_unlicensed_betting_use(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'events.csv'
            headers = ['source', 'source_event_id', 'start_time_utc', 'home_name', 'away_name',
                       'license_name', 'license_url', 'rights_for_betting',
                       'rights_for_storage', 'rights_for_public_commercial_use']
            self.write_csv(path, headers,
                           ['provider-x', 'x', '2026-12-03T19:00:00Z', 'A', 'B', 'Terms',
                            'https://example.org/terms', 'no', 'yes', 'yes'])
            with self.assertRaises(PermissionError):
                ingest.import_normalized_csv(path, 'NBA', Path(td) / 'db.sqlite')

    def test_csv_import_blocks_nba_com_for_betting_use_even_if_flags_say_yes(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'events.csv'
            headers = ['source_event_id', 'start_time_utc', 'home_name', 'away_name',
                       'source', 'license_name', 'license_url', 'rights_for_betting',
                       'rights_for_storage', 'rights_for_public_commercial_use']
            self.write_csv(path, headers,
                           ['x', '2026-12-03T19:00:00Z', 'A', 'B', 'nba.com', 'Terms',
                            'https://www.nba.com/termsofuse', 'yes', 'yes', 'yes'])
            with self.assertRaises(PermissionError):
                ingest.import_normalized_csv(path, 'NBA', Path(td) / 'db.sqlite')

    def test_environment_flag_cannot_bypass_structured_rights_gate(self):
        import os
        previous = os.environ.get('FOOTBALL_DATA_USE_APPROVED')
        os.environ['FOOTBALL_DATA_USE_APPROVED'] = 'yes'
        try:
            with self.assertRaises(PermissionError):
                ingest.sync_football('2026-12-02', 'unused.sqlite', 'dummy-token')
        finally:
            if previous is None:
                os.environ.pop('FOOTBALL_DATA_USE_APPROVED', None)
            else:
                os.environ['FOOTBALL_DATA_USE_APPROVED'] = previous

    def test_csv_import_accepts_explicitly_cleared_rights_and_archives_them(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'events.csv'
            db = Path(td) / 'db.sqlite'
            headers = ['source', 'source_event_id', 'start_time_utc', 'home_name', 'away_name',
                       'license_name', 'license_url', 'rights_for_betting',
                       'rights_for_storage', 'rights_for_public_commercial_use']
            self.write_csv(path, headers,
                           ['approved-provider', 'x', '2026-12-03T19:00:00Z', 'A', 'B', 'Permissive terms',
                            'https://example.org/terms', 'yes', 'yes', 'yes'])
            rights = {'approved-provider': {
                'status': 'approved',
                'scopes': ['collection', 'storage', 'model_training', 'prediction_generation', 'public_output', 'commercial_use'],
                'reviewed_at_utc': '2026-12-01T10:00:00Z',
                'reviewed_by': 'reviewer',
                'basis_url': 'https://example.org/terms',
            }}
            self.assertEqual(ingest.import_normalized_csv(path, 'NBA', db, rights_registry=rights), 1)
            with sqlite3.connect(db) as con:
                raw = con.execute('SELECT raw_json FROM events').fetchone()[0]
            self.assertIn('Permissive terms', raw)

    def test_persistence_boundary_fails_closed_without_rights_record(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / 'blocked.sqlite'
            row = {'event_id': 'NBA:test:1', 'sport': 'NBA', 'source': 'unreviewed',
                   'source_event_id': '1', 'captured_at_utc': '2026-12-02T17:00:00+00:00',
                   'raw': {'id': 1}}
            with self.assertRaises(PermissionError):
                ingest.save_batch(db, 'test', 'https://example.test', [], [row], rights_registry={})
            self.assertFalse(db.exists())

    def test_snapshot_is_saved_and_event_upserted(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / 'events.sqlite'
            raw = {'id': 1}
            row = {'event_id':'NHL:test:1','sport':'NHL','start_time_utc':'2026-12-03T19:00:00+00:00','home_name':'A','away_name':'B','status':'FUT','home_score':None,'away_score':None,'competition':None,'season':'2026','source':'test','source_event_id':'1','captured_at_utc':'2026-12-02T17:00:00+00:00','raw':raw}
            rights = {'test': {'status': 'approved', 'scopes': ['collection', 'storage', 'model_training', 'prediction_generation', 'public_output', 'commercial_use'], 'reviewed_at_utc': '2026-12-01T10:00:00Z', 'reviewed_by': 'reviewer', 'basis_url': 'https://example.test/terms'}}
            self.assertEqual(ingest.save_batch(db, 'test', 'https://example.test', [raw], [row], rights_registry=rights), 1)
            with sqlite3.connect(db) as con:
                self.assertEqual(con.execute('SELECT count(*) FROM events').fetchone()[0], 1)
                self.assertEqual(con.execute('SELECT count(*) FROM snapshots').fetchone()[0], 1)

if __name__ == '__main__': unittest.main()
