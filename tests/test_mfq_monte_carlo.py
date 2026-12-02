import importlib.util, sys, unittest
from pathlib import Path
MODULE=Path(__file__).resolve().parents[1]/"research"/"match-factor-quantum"/"monte_carlo.py"
SPEC=importlib.util.spec_from_file_location("mfq_monte_carlo",MODULE)
mc=importlib.util.module_from_spec(SPEC); sys.modules[SPEC.name]=mc; SPEC.loader.exec_module(mc)
class MonteCarloTests(unittest.TestCase):
 def test_poisson_reproducibility(self):
  a=mc.simulate(1.4,1.1,iterations=5000,seed=7)
  b=mc.simulate(1.4,1.1,iterations=5000,seed=7)
  self.assertEqual(a,b)
 def test_probabilities_sum_to_one(self):
  r=mc.simulate(1.5,1.2,iterations=10000,seed=10)
  p=r["probabilities"]
  self.assertAlmostEqual(p["home_win"]+p["draw"]+p["away_win"],1.0,places=4)
 def test_rate_estimation_shrinks_small_sample(self):
  h={"sample_size":1,"goals_for_per_game":4.0,"goals_against_per_game":0.5}
  a={"sample_size":1,"goals_for_per_game":0.5,"goals_against_per_game":4.0}
  hr,ar=mc.estimate_rates(h,a,baseline_total=2.6)
  self.assertGreater(hr,0); self.assertGreater(ar,0); self.assertLess(hr,4.0)
 def test_insufficient_sample_rejected(self):
  with self.assertRaises(ValueError): mc.estimate_rates({"sample_size":0},{"sample_size":2},2.6)
if __name__=="__main__": unittest.main()