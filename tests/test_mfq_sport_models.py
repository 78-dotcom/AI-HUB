import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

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
    def test_tennis_equal_players_are_not_given_a_fixed_first_server(self):
        r=sm.simulate_tennis(.64,.64,iterations=12000,seed=91)
        self.assertAlmostEqual(r["probabilities"]["player1_win"],0.5,delta=0.035)

    def test_tennis_accepts_known_first_server(self):
        r=sm.simulate_tennis(.64,.62,iterations=100,seed=8,first_server=2)
        self.assertEqual(r["inputs"]["first_server"],2)

    def test_tennis_rejects_invalid_first_server(self):
        with self.assertRaises(ValueError):
            sm.simulate_tennis(.64,.62,first_server=3)

    def test_tennis_best_of_five(self):
        r=sm.simulate_tennis(.64,.62,best_of=5,iterations=100,seed=1)
        self.assertEqual(r["best_of"],5)
    def test_tennis_next_set_server_after_six_zero_set(self):
        # Player 1 wins all six games; after game six player 1 is due to serve.
        with patch.object(sm, "_play_game", side_effect=[True, False] * 3):
            won, next_server = sm._play_set(.65, .60, 1, None)
        self.assertTrue(won)
        self.assertEqual(next_server, 1)

    def test_tennis_next_set_server_after_tiebreak(self):
        # Force 6-6, then player 1 wins the tiebreak. Player 2 received
        # the first tiebreak point and therefore serves first next set.
        game_results = [True] * 12
        with patch.object(sm, "_play_game", side_effect=game_results), \
             patch.object(sm, "_play_tiebreak", return_value=True):
            won, next_server = sm._play_set(.65, .60, 1, None)
        self.assertTrue(won)
        self.assertEqual(next_server, 2)

    def test_invalid_probability_rejected(self):
        with self.assertRaises(ValueError): sm.simulate_tennis(1.0,.6)
    def test_invalid_nba_sd_rejected(self):
        with self.assertRaises(ValueError): sm.simulate_nba(110,109,home_sd=0)

if __name__=="__main__": unittest.main()
