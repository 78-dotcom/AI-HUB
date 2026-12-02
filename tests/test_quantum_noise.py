import sys
import unittest
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum"
sys.path.insert(0, str(MODULE_DIR))

from noise import simulate_noisy_circuit


class NoisyQuantumSimulatorTests(unittest.TestCase):
    def test_amplitude_damping_relaxes_excited_qubit(self):
        result = simulate_noisy_circuit(
            1, [{"gate": "X", "target": 0}],
            shots=64, seed=7, amplitude_damping=1.0,
        )
        self.assertEqual(result["counts"], {"0": 64})

    def test_noiseless_bell_state_has_correlated_outcomes(self):
        result = simulate_noisy_circuit(
            2,
            [{"gate": "H", "target": 0},
             {"gate": "CNOT", "control": 0, "target": 1}],
            shots=256, seed=11,
        )
        self.assertTrue(set(result["counts"]).issubset({"00", "11"}))
        self.assertEqual(set(result["counts"]), {"00", "11"})

    def test_seed_is_reproducible(self):
        args = dict(
            qubits=2,
            gates=[{"gate": "H", "target": 0},
                   {"gate": "CNOT", "control": 0, "target": 1}],
            shots=128, seed=99, depolarizing=0.08, amplitude_damping=0.03,
        )
        self.assertEqual(
            simulate_noisy_circuit(**args)["counts"],
            simulate_noisy_circuit(**args)["counts"],
        )

    def test_invalid_probability_is_rejected(self):
        for value in (-0.01, 1.01, float("nan")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    simulate_noisy_circuit(
                        1, [{"gate": "H", "target": 0}], shots=8,
                        depolarizing=value,
                    )

    def test_qubit_limit_is_enforced(self):
        with self.assertRaises(ValueError):
            simulate_noisy_circuit(9, [], shots=1)


if __name__ == "__main__":
    unittest.main()
