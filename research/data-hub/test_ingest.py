import csv
import gzip
import json
import tempfile
import unittest
from pathlib import Path

from ingest import ingest, stats


class IngestTests(unittest.TestCase):
    def test_csv_stream_and_deduplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "games.csv"
            with source.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["game_id", "date", "home_score"])
                writer.writeheader()
                writer.writerow({"game_id": "g1", "date": "2026-01-01", "home_score": 3})
                writer.writerow({"game_id": "g2", "date": "2026-01-02", "home_score": 2})
            db = root / "data.sqlite"
            first = ingest(db, source, "test_source", "hockey", "games", batch_size=1)
            second = ingest(db, source, "test_source", "hockey", "games", batch_size=1)
            self.assertEqual(first["inserted"], 2)
            self.assertEqual(second["inserted"], 0)
            self.assertEqual(second["duplicates_skipped"], 2)
            self.assertEqual(stats(db)["rows"], 2)

    def test_gzip_jsonl(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "events.jsonl.gz"
            with gzip.open(source, "wt", encoding="utf-8") as f:
                f.write(json.dumps({"event_id": "e1", "event_date": "2026-02-01"}) + "\n")
                f.write(json.dumps({"event_id": "e2", "event_date": "2026-02-02"}) + "\n")
            result = ingest(root / "data.sqlite", source, "cricket", "cricket", "ball_by_ball")
            self.assertEqual(result["inserted"], 2)
            self.assertEqual(stats(root / "data.sqlite")["rows"], 2)


if __name__ == "__main__":
    unittest.main()
