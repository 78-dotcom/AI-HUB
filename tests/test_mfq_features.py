import importlib.util, sys, unittest
from pathlib import Path
MODULE=Path(__file__).resolve().parents[1]/"research"/"match-factor-quantum"/"features.py"
SPEC=importlib.util.spec_from_file_location("mfq_features",MODULE)
features=importlib.util.module_from_spec(SPEC); sys.modules[SPEC.name]=features; SPEC.loader.exec_module(features)

class FeatureTests(unittest.TestCase):
 def setUp(self):
  self.events=[
   {"event_id":"old1","sport":"FOOTBALL","competition":"Premier League","start_time_utc":"2026-11-01T12:00:00Z","home_name":"A","away_name":"C","status":"FINISHED","home_score":2,"away_score":0},
   {"event_id":"old2","sport":"FOOTBALL","competition":"Premier League","start_time_utc":"2026-11-08T12:00:00Z","home_name":"B","away_name":"A","status":"FINISHED","home_score":1,"away_score":1},
   {"event_id":"target","sport":"FOOTBALL","competition":"Premier League","start_time_utc":"2026-11-15T12:00:00Z","home_name":"A","away_name":"B","status":"SCHEDULED","home_score":None,"away_score":None},
   {"event_id":"future","sport":"FOOTBALL","competition":"Premier League","start_time_utc":"2026-11-22T12:00:00Z","home_name":"A","away_name":"B","status":"FINISHED","home_score":0,"away_score":5},
  ]
 def test_strict_pre_match_cutoff(self):
  result=features.build_team_features(self.events,"target",10)
  a=result["teams"]["A"]
  self.assertEqual(a["sample_size"],2)
  self.assertNotIn("future",[g["opponent"] for g in a["last_games"]])
  self.assertIn("strictly earlier",result["leakage_guard"])
 def test_results_and_goal_rates(self):
  result=features.build_team_features(self.events,"target",10)
  a=result["teams"]["A"]
  self.assertEqual((a["wins"],a["draws"],a["losses"]),(1,1,0))
  self.assertEqual(a["goals_for_per_game"],1.5)
 def test_missing_target_fails(self):
  with self.assertRaises(KeyError): features.build_team_features(self.events,"missing")
if __name__=="__main__": unittest.main()