import importlib.util
import math
from pathlib import Path
import unittest

MODULE=Path(__file__).resolve().parents[1]/"research"/"match-factor-quantum"/"quantum_optimizer.py"
spec=importlib.util.spec_from_file_location("mfq_qaoa_sim",MODULE)
qm=importlib.util.module_from_spec(spec)
import sys
sys.modules[spec.name]=qm
spec.loader.exec_module(qm)

try:
    import qiskit  # noqa: F401
    import scipy  # noqa: F401
    HAS_SIM_DEPS=True
except ImportError:
    HAS_SIM_DEPS=False

@unittest.skipUnless(HAS_SIM_DEPS,"optional Qiskit/SciPy simulator dependencies are not installed")
class QAOAStatevectorTests(unittest.TestCase):
    def test_local_qaoa_returns_feasible_solution_without_hardware(self):
        candidates=[
            {"id":"candidate_a","ev":0.12,"variance":0.05},
            {"id":"candidate_b","ev":0.10,"variance":0.04},
        ]
        qubo,offset=qm.build_qubo(candidates,1)
        result=qm.qaoa_statevector_solve(
            qubo,offset,["candidate_a","candidate_b"],1,
            shots=8192,reps=1,maxiter=20,seed=19
        )
        self.assertEqual(result["backend"],"qaoa_statevector_simulator")
        self.assertFalse(result["hardware"])
        self.assertEqual(len(result["selected"]),1)
        self.assertTrue(math.isfinite(result["energy"]))
        self.assertGreaterEqual(result["feasible_samples"],1)
        self.assertGreater(result["feasible_sample_rate"],0.0)

    def test_statevector_backend_is_opt_in(self):
        candidates=[{"id":"a","ev":0.1},{"id":"b","ev":0.08}]
        result=qm.optimize_portfolio(candidates,1,anneal_reads=2,anneal_sweeps=10)
        self.assertNotIn("qaoa_statevector_simulator",
                         [row["backend"] for row in result["results"]])

if __name__=="__main__":
    unittest.main()
