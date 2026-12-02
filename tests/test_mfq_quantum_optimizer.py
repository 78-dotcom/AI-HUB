import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

MODULE=Path(__file__).resolve().parents[1]/"research"/"match-factor-quantum"/"quantum_optimizer.py"
spec=importlib.util.spec_from_file_location("mfq_quantum_optimizer",MODULE)
qm=importlib.util.module_from_spec(spec); spec.loader.exec_module(qm)

CANDIDATES=[
    {"id":"hockey_a","ev":0.12,"variance":0.20,"correlations":{"basketball_b":0.9}},
    {"id":"basketball_b","ev":0.11,"variance":0.18,"correlations":{"hockey_a":0.9}},
    {"id":"tennis_c","ev":0.08,"variance":0.10,"correlations":{}},
    {"id":"football_d","ev":0.07,"variance":0.08,"correlations":{}},
]

class QuantumOptimizerTests(unittest.TestCase):
    def test_qubo_to_ising_preserves_binary_energies(self):
        q={("a","a"):-1.2,("b","b"):-0.6,("a","b"):0.8}
        ising=qm.qubo_to_ising(q,2.0)
        self.assertAlmostEqual(ising["constant"],1.3)
        self.assertAlmostEqual(ising["linear"]["a"],0.4)
        self.assertAlmostEqual(ising["linear"]["b"],0.1)
        self.assertAlmostEqual(ising["quadratic"][("a","b")],0.2)
        for a in (0,1):
            for b in (0,1):
                binary=-1.2*a-0.6*b+0.8*a*b+2.0
                z_a=1-2*a; z_b=1-2*b
                spin=ising["constant"]+ising["linear"]["a"]*z_a+ising["linear"]["b"]*z_b+ising["quadratic"][("a","b")]*z_a*z_b
                self.assertAlmostEqual(binary,spin)

    def test_cardinality_penalty_scales_to_large_objective_coefficients(self):
        candidates=[
            {"id":"a","ev":8.0,"variance":0.0},
            {"id":"b","ev":7.0,"variance":0.0},
            {"id":"c","ev":6.0,"variance":0.0},
        ]
        penalty=qm.effective_cardinality_penalty(candidates,0.0,2.0)
        self.assertGreater(penalty,21.0)
        q,offset=qm.build_qubo(candidates,1,risk_aversion=0.0)
        self.assertAlmostEqual(offset,penalty)
        self.assertEqual(qm.exact_solve(q,offset,["a","b","c"],1)["selected"],["a"])

    def test_qubo_builds_symmetric_pair_term(self):
        q,offset=qm.build_qubo(CANDIDATES,2)
        self.assertIn(("hockey_a","basketball_b"),q)
        self.assertAlmostEqual(q[("hockey_a","basketball_b")], 4.0 + 0.5 * 0.9 * (0.20 * 0.18) ** 0.5)
        self.assertGreater(offset,0)

    def test_exact_respects_cardinality_and_finds_best(self):
        q,offset=qm.build_qubo(CANDIDATES,2)
        r=qm.exact_solve(q,offset,[c["id"] for c in CANDIDATES],2)
        self.assertEqual(len(r["selected"]),2)
        self.assertIn("tennis_c",r["selected"])
        self.assertEqual(r["optimality"],"global optimum by enumeration")

    def test_annealing_respects_cardinality(self):
        r=qm.optimize_portfolio(CANDIDATES,2,anneal_reads=10,anneal_sweeps=100,seed=5)
        self.assertEqual(len(r["results"][1]["selected"]),2)

    def test_seeded_annealing_is_reproducible(self):
        q,offset=qm.build_qubo(CANDIDATES,2)
        a=qm.simulated_annealing(q,offset,[c["id"] for c in CANDIDATES],2,10,100,11)
        b=qm.simulated_annealing(q,offset,[c["id"] for c in CANDIDATES],2,10,100,11)
        self.assertEqual(a,b)

    def test_rejects_non_positive_ev(self):
        bad=[dict(CANDIDATES[0],ev=0)]
        with self.assertRaises(ValueError): qm.build_qubo(bad,1)

    def test_rejects_invalid_correlation(self):
        bad=[dict(CANDIDATES[0],correlations={"x":1.5}),CANDIDATES[1]]
        with self.assertRaises(ValueError): qm.build_qubo(bad,1)

    def test_rejects_unknown_correlation_target(self):
        bad=[dict(CANDIDATES[0],correlations={"not_in_portfolio":0.2})]
        with self.assertRaises(ValueError): qm.build_qubo(bad,1)

    def test_rejects_conflicting_reverse_correlations(self):
        bad=[
            {"id":"a","ev":0.1,"variance":0.1,"correlations":{"b":0.2}},
            {"id":"b","ev":0.1,"variance":0.1,"correlations":{"a":0.8}},
        ]
        with self.assertRaises(ValueError): qm.build_qubo(bad,1)

    def test_rejects_duplicate_ids(self):
        bad=[CANDIDATES[0],dict(CANDIDATES[1],id="hockey_a")]
        with self.assertRaises(ValueError): qm.build_qubo(bad,1)

    def test_rejects_zero_cardinality(self):
        with self.assertRaises(ValueError): qm.build_qubo(CANDIDATES,0)

    def test_exact_and_annealing_energy_match_on_tiny_case(self):
        result=qm.optimize_portfolio(CANDIDATES,2,anneal_reads=50,anneal_sweeps=500,seed=19)
        self.assertGreaterEqual(result["comparison"]["exact_vs_annealing_energy_gap"],-1e-10)

    def test_repeated_benchmark_reports_exact_gap_and_reproducibility(self):
        result=qm.benchmark_solvers(CANDIDATES,2,repeats=4,
                                    anneal_reads=10,anneal_sweeps=100,seed=30)
        summary=result["summary"]["classical_simulated_annealing"]
        self.assertEqual(summary["runs"],4)
        self.assertEqual(summary["feasible_runs"],4)
        self.assertGreaterEqual(summary["best_energy_gap_to_exact"],-1e-10)
        self.assertIn("median_wall_clock_seconds",summary)
        self.assertEqual(len(result["trials"]["classical_simulated_annealing"]),4)

    def test_repeated_benchmark_rejects_zero_repeats(self):
        with self.assertRaises(ValueError):
            qm.benchmark_solvers(CANDIDATES,2,repeats=0)

    def test_ibm_qaoa_is_never_called_unless_explicitly_enabled(self):
        with patch.object(qm,"ibm_qaoa_solve",side_effect=AssertionError("unexpected IBM QPU call")) as mocked:
            qm.optimize_portfolio(CANDIDATES,2,anneal_reads=2,anneal_sweeps=10)
        mocked.assert_not_called()

    def test_ibm_qaoa_explicit_flag_adds_comparison_result(self):
        result={"backend":"ibm_qaoa","selected":["hockey_a","tennis_c"],"energy":-0.11}
        with patch.object(qm,"ibm_qaoa_solve",return_value=result) as mocked:
            output=qm.optimize_portfolio(CANDIDATES,2,anneal_reads=2,anneal_sweeps=10,include_ibm_qaoa=True)
        mocked.assert_called_once()
        self.assertIsNotNone(output["comparison"]["exact_vs_ibm_qaoa_energy_gap"])

    def test_repeated_benchmark_qpu_is_opt_in(self):
        with patch.object(qm,"dwave_qpu_solve",side_effect=AssertionError("unexpected QPU call")) as mocked:
            qm.benchmark_solvers(CANDIDATES,2,repeats=2,anneal_reads=2,anneal_sweeps=10)
        mocked.assert_not_called()

    def test_repeated_benchmark_calls_qpu_exactly_repeats_times_when_enabled(self):
        qpu_result={"backend":"dwave_qpu","selected":["hockey_a","tennis_c"],"energy":-0.125}
        with patch.object(qm,"dwave_qpu_solve",return_value=qpu_result) as mocked:
            result=qm.benchmark_solvers(CANDIDATES,2,repeats=3,
                                        anneal_reads=2,anneal_sweeps=10,include_dwave=True)
        self.assertEqual(mocked.call_count,3)
        self.assertEqual(result["summary"]["dwave_qpu"]["runs"],3)

    def test_repeated_benchmark_ibm_qaoa_is_opt_in(self):
        with patch.object(qm,"ibm_qaoa_solve",side_effect=AssertionError("unexpected IBM QPU call")) as mocked:
            qm.benchmark_solvers(CANDIDATES,2,repeats=2,anneal_reads=2,anneal_sweeps=10)
        mocked.assert_not_called()

    def test_repeated_benchmark_calls_ibm_qaoa_when_enabled(self):
        result={"backend":"ibm_qaoa","selected":["hockey_a","tennis_c"],"energy":-0.125}
        with patch.object(qm,"ibm_qaoa_solve",return_value=result) as mocked:
            output=qm.benchmark_solvers(CANDIDATES,2,repeats=2,
                anneal_reads=2,anneal_sweeps=10,include_ibm_qaoa=True)
        self.assertEqual(mocked.call_count,2)
        self.assertEqual(output["summary"]["ibm_qaoa"]["runs"],2)

    def test_qpu_is_never_called_unless_explicitly_enabled(self):
        with patch.object(qm,"dwave_qpu_solve",side_effect=AssertionError("unexpected QPU call")) as mocked:
            qm.optimize_portfolio(CANDIDATES,2,anneal_reads=2,anneal_sweeps=10)
        mocked.assert_not_called()

    def test_explicit_qpu_mode_compares_all_solver_energies(self):
        qpu_result={"backend":"dwave_qpu","selected":["hockey_a","tennis_c"],"energy":-0.125}
        with patch.object(qm,"dwave_qpu_solve",return_value=qpu_result) as mocked:
            result=qm.optimize_portfolio(CANDIDATES,2,anneal_reads=2,anneal_sweeps=10,include_dwave=True)
        mocked.assert_called_once()
        self.assertEqual(len(result["results"]),3)
        self.assertIsNotNone(result["comparison"]["exact_vs_dwave_energy_gap"])
        self.assertIsNotNone(result["comparison"]["annealing_vs_dwave_energy_gap"])

if __name__=="__main__": unittest.main()
