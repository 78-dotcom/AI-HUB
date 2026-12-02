"""Manual resource/performance benchmark for the MFQ simulator.

Run from repository root:
  python research/match-factor-quantum/benchmark_statevector.py --max-qubits 20
No benchmark is run during application startup.
"""
from __future__ import annotations

import argparse
import json
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from statevector import simulate_circuit  # noqa: E402


def peak_rss_mib() -> float | None:
    try:
        value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(value / (1024 if sys.platform != "darwin" else 1024 * 1024), 2)
    except (AttributeError, OSError):
        return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-qubits", type=int, default=20)
    parser.add_argument("--shots", type=int, default=1024)
    parser.add_argument("--backend", choices=("auto", "numpy", "python", "both"), default="both")
    args = parser.parse_args()
    if not 1 <= args.max_qubits <= 20 or not 1 <= args.shots <= 10000:
        parser.error("max-qubits must be 1..20 and shots 1..10000")
    backends = ("python", "numpy") if args.backend == "both" else (args.backend,)
    rows = []
    for qubits in range(8, args.max_qubits + 1, 2):
        gates = [
            {"gate": "H", "target": 0},
            {"gate": "RY", "target": qubits // 2, "theta": 0.37},
            {"gate": "CNOT", "control": 0, "target": qubits - 1},
        ]
        for backend in backends:
            started = time.perf_counter()
            try:
                result = simulate_circuit(
                    qubits, gates, shots=args.shots, seed=7802, backend=backend
                )
                rows.append({
                    "qubits": qubits,
                    "backend": result["backend"],
                    "seconds": round(time.perf_counter() - started, 4),
                    "peak_rss_mib": peak_rss_mib(),
                    "state_norm": result["state_norm"],
                    "states_reported": len(result["probabilities"]),
                })
            except Exception as exc:
                rows.append({
                    "qubits": qubits,
                    "backend": backend,
                    "seconds": round(time.perf_counter() - started, 4),
                    "peak_rss_mib": peak_rss_mib(),
                    "error": str(exc),
                })
    print(json.dumps({
        "benchmark": "MFQ state-vector CPU benchmark",
        "note": "Classical simulation; timings depend on Render load and are not quantum advantage.",
        "results": rows,
    }, indent=2))


if __name__ == "__main__":
    main()
