import os
import unittest
from unittest.mock import patch

from evolution_worker import choose_model_pair


def model(provider, model_id, input_price=1.0, output_price=2.0):
    return {
        "provider": provider,
        "model": model_id,
        "input_modalities": ["text"],
        "input_cost_per_1m_usd": input_price,
        "output_cost_per_1m_usd": output_price,
    }


class EvolutionWorkerTests(unittest.TestCase):
    def test_selects_two_different_providers_when_available(self):
        models = {
            "a:one": model("a", "one"),
            "b:two": model("b", "two", 2.0, 3.0),
            "a:three": model("a", "three", 0.1, 0.1),
        }
        solver, judge = choose_model_pair(models, 0.15)
        self.assertNotEqual(solver.split(":")[0], judge.split(":")[0])

    def test_refuses_when_no_distinct_priced_models_fit(self):
        models = {"a:one": model("a", "one", 100000, 100000)}
        with self.assertRaises(RuntimeError):
            choose_model_pair(models, 0.01)


if __name__ == "__main__":
    unittest.main()
