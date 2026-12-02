"""Tests for sequential NumPy/Python state-vector cross-validation."""
import math
import unittest

from dual_backend import simulate_dual_backend
from quantum_benchmarks import build_benchmark


class DualBackendTests(unittest.TestCase):
    def assert_match(self, qubits, gates):
        result = simulate_dual_backend(qubits, gates, shots=128, seed=7)
        self.assertEqual(result["status"], "MATCH")
        self.assertTrue(result["comparison"]["complete_distribution"])
        self.assertEqual(result["comparison"]["states_compared"], 1 << qubits)
        self.assertLessEqual(result["comparison"]["max_probability_absolute_delta"], 1e-9)
        self.assertLessEqual(result["comparison"]["state_norm_absolute_delta"], 1e-9)
        self.assertFalse(result["hardware_qpu"])
        self.assertFalse(result["quantum_advantage_claimed"])
        return {row["state"]: row["probability"] for row in result["probabilities"]}

    def test_hadamard_distribution(self):
        probs = self.assert_match(1, [{"gate": "H", "target": 0}])
        self.assertAlmostEqual(probs["0"], 0.5, places=10)
        self.assertAlmostEqual(probs["1"], 0.5, places=10)

    def test_bell_state_distribution(self):
        probs = self.assert_match(2, [
            {"gate": "H", "target": 0},
            {"gate": "CNOT", "control": 0, "target": 1},
        ])
        self.assertAlmostEqual(probs["00"], 0.5, places=10)
        self.assertAlmostEqual(probs["11"], 0.5, places=10)
        self.assertNotIn("01", probs)
        self.assertNotIn("10", probs)

    def test_rotation_and_two_qubit_gates(self):
        self.assert_match(2, [
            {"gate": "RY", "target": 1, "theta": math.pi / 3},
            {"gate": "RX", "target": 0, "theta": math.pi / 5},
            {"gate": "CZ", "control": 0, "target": 1},
            {"gate": "SWAP", "target": 0, "other": 1},
            {"gate": "RZ", "target": 1, "theta": math.pi / 7},
        ])

    def test_compares_probabilities_below_display_threshold(self):
        # The |1> probability is about 2.5e-17: too small for the public
        # display list, but it must still be present in internal validation.
        self.assert_match(1, [{"gate": "RY", "target": 0, "theta": 1e-8}])

    def test_rejects_out_of_range_qubit_count(self):
        for qubits in (0, 21, True):
            with self.subTest(qubits=qubits):
                with self.assertRaises(ValueError):
                    simulate_dual_backend(qubits, [])

    def test_multi_controlled_z(self):
        probs = self.assert_match(4, [
            {"gate": "H", "target": 0},
            {"gate": "H", "target": 1},
            {"gate": "H", "target": 2},
            {"gate": "H", "target": 3},
            {"gate": "MCZ", "controls": [0, 1, 2, 3]},
        ])
        self.assertAlmostEqual(probs["1111"], 1 / 16, places=10)

    def test_sixteen_qubit_cross_validation(self):
        result = simulate_dual_backend(16, [{"gate": "H", "target": 0}], shots=32, seed=3)
        self.assertEqual(result["status"], "MATCH")
        self.assertEqual(result["comparison"]["states_compared"], 65536)

    def test_eighteen_qubit_ghz_cross_validation(self):
        circuit = build_benchmark("ghz", 18)
        self.assertEqual(len(circuit["gates"]), 18)
        result = simulate_dual_backend(18, circuit["gates"], shots=16, seed=3)
        self.assertEqual(result["status"], "MATCH")
        self.assertEqual(result["comparison"]["states_compared"], 262144)
        self.assertLessEqual(result["comparison"]["max_probability_absolute_delta"], 1e-9)
        for algorithm in ("qft", "grover"):
            with self.subTest(algorithm=algorithm):
                with self.assertRaisesRegex(ValueError, "18-qubit"):
                    build_benchmark(algorithm, 18)

    def test_twenty_qubit_ghz_uses_sparse_validation(self):
        circuit = build_benchmark("ghz", 20)
        self.assertEqual(len(circuit["gates"]), 20)
        result = simulate_dual_backend(
            20, circuit["gates"], shots=8, seed=3, full_distribution=False,
        )
        self.assertEqual(result["status"], "MATCH")
        self.assertFalse(result["comparison"]["complete_distribution"])
        self.assertEqual(result["comparison"]["states_compared"], 2)
        self.assertEqual(result["distribution_summary"]["nonzero_states"], 2)
        with self.assertRaisesRegex(ValueError, "sparse-output"):
            simulate_dual_backend(20, circuit["gates"], shots=8, seed=3)
        for algorithm in ("qft", "grover"):
            with self.subTest(algorithm=algorithm):
                with self.assertRaisesRegex(ValueError, "20-qubit"):
                    build_benchmark(algorithm, 20)

    def test_empty_circuit(self):
        probs = self.assert_match(3, [])
        self.assertEqual(probs, {"000": 1.0})

    def test_grover_search_uses_uniform_start_and_finds_marked_state(self):
        for qubits, target in ((4, 7), (10, 513), (14, 513)):
            with self.subTest(qubits=qubits, target=target):
                circuit = build_benchmark("grover", qubits, target)
                result = simulate_dual_backend(
                    qubits, circuit["gates"], shots=32, seed=19,
                    include_amplitudes=True,
                )
                self.assertEqual(result["status"], "MATCH")
                amplitudes = [complex(*pair) for pair in result["amplitudes"]]
                probability = abs(amplitudes[target]) ** 2
                self.assertGreater(probability, 0.90)
                self.assertAlmostEqual(
                    probability, circuit["expected"]["success_probability"], places=8
                )
                self.assertEqual(
                    circuit["gates"][0]["gate"], "H",
                )

    def test_oracle_and_diffusion_macro_gates_validate_indices(self):
        for backend in ("numpy", "python"):
            with self.subTest(backend=backend):
                from statevector import simulate_circuit
                with self.assertRaises(ValueError):
                    simulate_circuit(
                        4, [{"gate": "ORACLE", "marked_state": 16}],
                        backend=backend,
                    )

    def test_controlled_phase_matches_rz_cnot_decomposition_up_to_global_phase(self):
        from_direct = simulate_dual_backend(
            2,
            [
                {"gate": "H", "target": 0},
                {"gate": "H", "target": 1},
                {"gate": "CPHASE", "control": 0, "target": 1, "theta": math.pi / 3},
            ],
            shots=32, seed=7, include_amplitudes=True,
        )
        decomposed = simulate_dual_backend(
            2,
            [
                {"gate": "H", "target": 0},
                {"gate": "H", "target": 1},
                {"gate": "RZ", "target": 1, "theta": math.pi / 6},
                {"gate": "CNOT", "control": 0, "target": 1},
                {"gate": "RZ", "target": 1, "theta": -math.pi / 6},
                {"gate": "CNOT", "control": 0, "target": 1},
                {"gate": "RZ", "target": 0, "theta": math.pi / 6},
            ],
            shots=32, seed=7, include_amplitudes=True,
        )
        self.assertEqual(from_direct["status"], "MATCH")
        self.assertEqual(decomposed["status"], "MATCH")
        direct = [complex(*pair) for pair in from_direct["amplitudes"]]
        expanded = [complex(*pair) for pair in decomposed["amplitudes"]]
        phase = direct[0] / expanded[0]
        self.assertLessEqual(
            max(abs(a - phase * b) for a, b in zip(direct, expanded)),
            1e-9,
        )

    def test_qft_uses_compact_controlled_phase_network(self):
        circuit = build_benchmark("qft", 14)
        # One X prepares |1>, fourteen Hadamards, 91 controlled phases,
        # and seven final swaps.
        self.assertEqual(len(circuit["gates"]), 113)
        self.assertEqual(
            sum(gate["gate"] == "CPHASE" for gate in circuit["gates"]), 91
        )


if __name__ == "__main__":
    unittest.main()
