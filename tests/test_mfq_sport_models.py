import importlib.util
from pathlib import Path
import unittest

MODULE=Path(__file__).resolve().parents[1]/"research"/"match-factor-quantum"/"sport_models.py"
spec=importlib.util.spec_from_file_location("mfq_sport_models",MODULE)
sm=importlib.util.module_from_spec(spec); spec.loader.exec_module(sm)

class SportModelTests(unittest.TestCase):
    def test_nba_probabilities_sum_to_one(self):
        r=sm.simulate_nba(114,108,iterations=3000,seed=7)
        self.assertAlmostEqual(r["probabilities"]["home_win"]+r["probabilities"]["away_win"],1.0,places=5)
    def test_nba_reproducible(self):
        self.assertEqual(sm.simulate_nba(110,109,iterations=100,seed=3),
                         sm.simulate_nba(110,109,iterations=100,seed=3))
    def test_tennis_probabilities_sum_to_one(self):
        r=sm.simulate_tennis(.64,.62,iterations=3000,seed=8)
        self.assertAlmostEqual(r["probabilities"]["player1_win"]+r["probabilities"]["player2_win"],1.0,places=5)
    def test_tennis_best_of_five(self):
        r=sm.simulate_tennis(.64,.62,best_of=5,iterations=100,seed=1)
        self.assertEqual(r["best_of"],5)
    def test_invalid_probability_rejected(self):
        with self.assertRaises(ValueError): sm.simulate_tennis(1.0,.6)
    def test_invalid_nba_sd_rejected(self):
        with self.assertRaises(ValueError): sm.simulate_nba(110,109,home_sd=0)

if __name__=="__main__": unittest.main()
