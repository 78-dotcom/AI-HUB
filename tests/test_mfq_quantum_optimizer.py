import importlib.util
from pathlib import Path
import unittest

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
    def test_qubo_builds_symmetric_pair_term(self):
        q,offset=qm.build_qubo(CANDIDATES,2)
        self.assertIn(("hockey_a","basketball_b"),q)
        self.assertAlmostEqual(q[("hockey_a","basketball_b")], 4.25 + 0.25 * 0.9 * (0.20 * 0.18) ** 0.5)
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

    def test_rejects_duplicate_ids(self):
        bad=[CANDIDATES[0],dict(CANDIDATES[1],id="hockey_a")]
        with self.assertRaises(ValueError): qm.build_qubo(bad,1)

    def test_rejects_zero_cardinality(self):
        with self.assertRaises(ValueError): qm.build_qubo(CANDIDATES,0)

    def test_exact_and_annealing_energy_match_on_tiny_case(self):
        result=qm.optimize_portfolio(CANDIDATES,2,anneal_reads=50,anneal_sweeps=500,seed=19)
        self.assertGreaterEqual(result["comparison"]["exact_vs_annealing_energy_gap"],-1e-10)

if __name__=="__main__": unittest.main()
