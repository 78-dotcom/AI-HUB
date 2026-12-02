import importlib.util
from pathlib import Path
import unittest

MODULE=Path(__file__).resolve().parents[1]/"research"/"match-factor-quantum"/"decision.py"
spec=importlib.util.spec_from_file_location("mfq_decision",MODULE)
dm=importlib.util.module_from_spec(spec); spec.loader.exec_module(dm)

class DecisionTests(unittest.TestCase):
    def test_positive_value_gets_flat_one_percent_cap(self):
        r=dm.evaluate_candidate(.65,1.8,1000)
        self.assertEqual(r["decision"],"VALUE_CANDIDATE")
        self.assertEqual(r["recommended_stake"],10.0)
    def test_negative_ev_is_pass(self):
        r=dm.evaluate_candidate(.5,1.8,1000)
        self.assertEqual(r["decision"],"PASS")
        self.assertEqual(r["recommended_stake"],0)
    def test_uncertainty_buffer_can_remove_edge(self):
        r=dm.evaluate_candidate(.55,1.9,1000,probability_buffer=.04)
        self.assertEqual(r["decision"],"PASS")
    def test_kelly_not_used_as_stake(self):
        r=dm.evaluate_candidate(.7,2.0,1000)
        self.assertEqual(r["recommended_stake_fraction"],.01)
        self.assertGreater(r["kelly_fraction_unclipped"],.01)
    def test_invalid_odds_rejected(self):
        with self.assertRaises(ValueError): dm.evaluate_candidate(.6,1,1000)
    def test_rank_orders_by_conservative_ev(self):
        rows=[{"event_id":"low","probability":.55,"odds":1.8},
              {"event_id":"high","probability":.7,"odds":2.0}]
        r=dm.rank_candidates(rows,1000)
        self.assertEqual(r[0]["event_id"],"high")

if __name__=="__main__": unittest.main()
