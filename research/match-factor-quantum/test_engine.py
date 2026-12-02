import importlib.util
from pathlib import Path
import unittest
import sys

MODULE = Path(__file__).with_name("engine.py")
spec = importlib.util.spec_from_file_location("mfq_engine", MODULE)
engine = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = engine
spec.loader.exec_module(engine)

class EngineTests(unittest.TestCase):
    def make(self, event="a", prob=.7, odds=2, outcome=None, group=None):
        return engine.Candidate(event, "2026-12-03T19:00:00+00:00",
            "2026-12-03T16:00:00+00:00", "NBA", "ML", "Home",
            "Book", odds, prob, .01, outcome, None, group)
    def test_ev(self):
        p = self.make()
        self.assertAlmostEqual(p.ev, .4)
        self.assertAlmostEqual(p.fair_odds, 1/.7)
    def test_pre_match_snapshot_enforced(self):
        p = engine.Candidate("x","2026-12-03T19:00:00+00:00",
            "2026-12-03T19:00:00+00:00","NBA","ML","Home","Book",2,.6)
        with self.assertRaises(ValueError): p.validate()
    def test_no_negative_ev_shortlist(self):
        picks=[self.make("good",.7,2),self.make("bad",.4,2)]
        selected=engine.simulated_annealing(picks,steps=1000)
        self.assertIn(0,selected)
        self.assertNotIn(1,selected)
    def test_metrics(self):
        result=engine.metrics([self.make("win",.8,1.5,1),self.make("loss",.2,2,0)])
        self.assertEqual(result["settled"],2)
        self.assertAlmostEqual(result["flat_stake_roi"],-.25)

if __name__ == "__main__": unittest.main()
