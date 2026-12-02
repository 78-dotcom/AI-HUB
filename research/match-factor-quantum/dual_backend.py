
            "states_compared": 1 << qubits,
            "max_probability_absolute_delta": max_probability_delta,
            "state_norm_absolute_delta": norm_delta,
            "probability_sum_absolute_delta": probability_sum_delta,
            "tolerance": 1e-9,
        },
        "probabilities": numpy_result["probabilities"],
        "hardware_qpu": False,
        "quantum_advantage_claimed": False,
        "note": (
            "Both classical implementations execute sequentially on the same CPU. "
            "Sampling counts may differ because the backends use different random "
            "number generators; the underlying probability distributions are compared."
        ),
    }

# CI trigger note: dual-backend equivalence remains covered by test_dual_backend.py.
