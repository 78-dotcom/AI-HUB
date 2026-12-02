import pytest

from noise import simulate_noisy_circuit


def test_amplitude_damping_relaxes_excited_qubit_to_ground():
    result = simulate_noisy_circuit(
        1, [{"gate": "X", "target": 0}],
        shots=64, seed=7, amplitude_damping=1.0,
    )
    assert result["counts"] == {"0": 64}


def test_noiseless_bell_state_only_has_correlated_outcomes():
    result = simulate_noisy_circuit(
        2,
        [{"gate": "H", "target": 0},
         {"gate": "CNOT", "control": 0, "target": 1}],
        shots=256, seed=11,
    )
    assert set(result["counts"]).issubset({"00", "11"})
    assert set(result["counts"]) == {"00", "11"}


def test_seed_makes_trajectory_sampling_reproducible():
    args = dict(
        qubits=2,
        gates=[{"gate": "H", "target": 0},
               {"gate": "CNOT", "control": 0, "target": 1}],
        shots=128, seed=99, depolarizing=0.08, amplitude_damping=0.03,
    )
    assert simulate_noisy_circuit(**args)["counts"] == simulate_noisy_circuit(**args)["counts"]


@pytest.mark.parametrize("value", [-0.01, 1.01, float("nan")])
def test_invalid_noise_probability_is_rejected(value):
    with pytest.raises(ValueError):
        simulate_noisy_circuit(
            1, [{"gate": "H", "target": 0}], shots=8,
            depolarizing=value,
        )


def test_noisy_simulator_enforces_small_qubit_limit():
    with pytest.raises(ValueError):
        simulate_noisy_circuit(9, [], shots=1)
