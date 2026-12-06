import sqlite3, tempfile, unittest
from pathlib import Path
import data_ingest as ingest
class IngestionTests(unittest.TestCase):
 def test_timezone_normalization(self):
  self.assertEqual(ingest.parse_utc('2026-12-02T18:00:00Z'),'2026-12-02T18:00:00+00:00')
  with self.assertRaises(ValueError): ingest.parse_utc('2026-12-02T18:00:00')
 def test_nhl_normalization(self):
  row=ingest.normalize_nhl_game({'id':2026020001,'startTimeUTC':'2026-12-02T18:00:00Z','gameState':'FUT','homeTeam':{'name':{'default':'Home'}},'awayTeam':{'name':{'default':'Away'}},'season':20262027},'2026-12-02T17:00:00+00:00')
  self.assertEqual(row['home_name'],'Home'); self.assertEqual(row['event_id'],'NHL:nhle:2026020001')
 def test_football_normalization(self):
  row=ingest.normalize_football_match({'id':123,'utcDate':'2026-12-02T18:00:00Z','status':'FINISHED','homeTeam':{'name':'A'},'awayTeam':{'name':'B'},'score':{'fullTime':{'home':2,'away':1}},'competition':{'name':'League'},'season':{'startDate':'2026-08-01'}},'2026-12-02T17:00:00+00:00')
  self.assertEqual((row['home_score'],row['away_score']),(2,1))
 def test_snapshot_and_upsert(self):
  with tempfile.TemporaryDirectory() as td:
   db=Path(td)/'data.sqlite'; raw={'id':1}; row={'event_id':'NHL:test:1','sport':'NHL','start_time_utc':'2026-12-03T19:00:00+00:00','home_name':'A','away_name':'B','status':'FUT','home_score':None,'away_score':None,'competition':None,'season':'2026','source':'test','source_event_id':'1','captured_at_utc':'2026-12-02T17:00:00+00:00','raw':raw}
   rights = {'test': {
    'status': 'approved',
    'scopes': ['collection', 'storage', 'model_training', 'prediction_generation', 'public_output', 'commercial_use'],
    'reviewed_at_utc': '2026-12-01T10:00:00Z',
    'reviewed_by': 'reviewer',
    'basis_url': 'https://example.test/terms',
   }}
   self.assertEqual(ingest.save_batch(db,'test','https://example.test',[raw],[row],rights_registry=rights),1)
   with sqlite3.connect(db) as con:
    self.assertEqual(con.execute('select count(*) from events').fetchone()[0],1); self.assertEqual(con.execute('select count(*) from snapshots').fetchone()[0],1)
if __name__=='__main__': unittest.main()