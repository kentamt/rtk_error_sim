"""Smoke tests: import, simple step, reproducibility, CSV roundtrip."""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pytest

import rtk_error_sim
from rtk_error_sim import (
    GNSSMeasurement,
    MODE_FALSE_FIX,
    MODE_NORMAL_FIX,
    MODE_OUTAGE,
    RTKGNSSSimulator,
    STATUS_FIX,
    STATUS_NO_FIX,
    TruthState,
)
from rtk_error_sim.io import read_truth_csv, write_measurements_csv
from rtk_error_sim.metrics import horizontal_error, integrity_violation, mode_statistics
from rtk_error_sim.models import FalseFixModel, NormalFixModel, OutageModel


def _truth(t: float, x: float = 0.0) -> TruthState:
    return TruthState(t=t, position=np.array([x, 0.0, 0.0]), velocity=np.array([1.0, 0.0, 0.0]))


def test_package_exports_version() -> None:
    assert isinstance(rtk_error_sim.__version__, str)


def test_with_defaults_step_returns_valid_normal_fix() -> None:
    sim = RTKGNSSSimulator.with_defaults(seed=0)
    measurement = sim.step(_truth(0.0))
    assert isinstance(measurement, GNSSMeasurement)
    assert measurement.is_valid is True
    assert measurement.mode == MODE_NORMAL_FIX
    assert measurement.status == STATUS_FIX
    assert measurement.position is not None
    assert measurement.position.shape == (3,)
    assert measurement.covariance is not None
    assert measurement.covariance.shape == (3, 3)


def test_reproducibility_same_seed_same_output() -> None:
    sim_a = RTKGNSSSimulator.with_defaults(seed=12345)
    sim_b = RTKGNSSSimulator.with_defaults(seed=12345)
    truths = [_truth(i * 0.1, x=i * 0.1) for i in range(50)]
    meas_a = sim_a.run(truths)
    meas_b = sim_b.run(truths)
    for a, b in zip(meas_a, meas_b):
        assert a.mode == b.mode
        if a.position is not None and b.position is not None:
            np.testing.assert_allclose(a.position, b.position)


def test_normal_fix_noise_scale_matches_config() -> None:
    sim = RTKGNSSSimulator(
        {
            "rate_hz": 10.0,
            "modes": {"normal_fix": {"sigma_xy": 0.05, "sigma_z": 0.10}},
            # disable transitions so we stay in NORMAL_FIX
            "state_machine": {"transition_rate_per_sec": {"normal_fix": {}}},
        },
        seed=99,
    )
    truths = [_truth(i * 0.1) for i in range(2000)]
    measurements = sim.run(truths)
    assert all(m.mode == MODE_NORMAL_FIX for m in measurements)
    errs = np.array(
        [horizontal_error(t, m) for t, m in zip(truths, measurements)]
    )
    # For x,y ~ N(0, sigma_xy=0.05), the magnitude sqrt(x^2+y^2) follows a
    # Rayleigh distribution with mean ≈ 1.2533·σ and std ≈ 0.6551·σ.
    sigma = 0.05
    expected_mean = sigma * np.sqrt(np.pi / 2)  # ≈ 0.0627
    expected_std = sigma * np.sqrt(2 - np.pi / 2)  # ≈ 0.0328
    assert abs(errs.mean() - expected_mean) < 0.01
    assert abs(errs.std() - expected_std) < 0.01


def test_false_fix_has_small_reported_sigma_and_large_bias() -> None:
    # Build a simulator that immediately enters false_fix.
    sim = RTKGNSSSimulator(
        {
            "rate_hz": 10.0,
            "initial_mode": "FALSE_FIX",
            "modes": {
                "false_fix": {
                    "reported_sigma_xy": 0.02,
                    "reported_sigma_z": 0.05,
                    "bias_magnitude_range": [1.0, 1.0],  # deterministic
                    "duration_range": [9999.0, 9999.0],  # stay forever
                }
            },
            "state_machine": {"transition_rate_per_sec": {"false_fix": {}}},
        },
        seed=1,
    )
    measurement = sim.step(_truth(0.0))
    assert measurement.mode == MODE_FALSE_FIX
    assert measurement.status == STATUS_FIX  # the dangerous part
    assert measurement.covariance is not None
    sigma_xy = float(np.sqrt(measurement.covariance[0, 0]))
    assert sigma_xy < 0.05  # reported small
    err = horizontal_error(_truth(0.0), measurement)
    assert err is not None and err > 0.5  # actual error is large
    # Integrity check should flag this as a violation at k=3
    assert integrity_violation(_truth(0.0), measurement, k=3.0) is True


def test_outage_drop_returns_invalid_measurement() -> None:
    model = OutageModel({"behavior": "drop"})
    rng = np.random.default_rng(0)
    measurement = model.apply(_truth(0.0), {}, rng, {})
    assert measurement.is_valid is False
    assert measurement.position is None
    assert measurement.status == STATUS_NO_FIX
    assert measurement.mode == MODE_OUTAGE


def test_outage_hold_last_uses_context_last_position() -> None:
    model = OutageModel({"behavior": "hold_last"})
    rng = np.random.default_rng(0)
    last = np.array([10.0, 20.0, 0.0])
    measurement = model.apply(
        _truth(1.0, x=99.0), {}, rng, {"last_position": last}
    )
    assert measurement.is_valid is True
    assert measurement.position is not None
    np.testing.assert_allclose(measurement.position, last)
    assert measurement.status == STATUS_FIX  # falsely confident
    assert measurement.metadata.get("stale") is True


def test_csv_roundtrip_writes_expected_columns(tmp_path: Path) -> None:
    sim = RTKGNSSSimulator.with_defaults(seed=3)
    truths = [_truth(i * 0.1) for i in range(20)]
    measurements = sim.run(truths)
    out = tmp_path / "out.csv"
    write_measurements_csv(out, truths, measurements)
    with out.open("r", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
    assert len(rows) == 20
    assert {"t", "x_meas", "status", "mode", "error_norm"} <= set(rows[0].keys())


def test_read_truth_csv_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "truth.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["t", "x", "y", "z", "vx", "vy", "vz"])
        writer.writerow([0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0])
        writer.writerow([0.1, 0.1, 0.0, 0.0, 1.0, 0.0, 0.0])
    states = read_truth_csv(path)
    assert len(states) == 2
    assert states[0].t == 0.0
    np.testing.assert_allclose(states[1].position, [0.1, 0.0, 0.0])


def test_state_machine_stays_when_no_transitions() -> None:
    sim = RTKGNSSSimulator(
        {
            "rate_hz": 10.0,
            "state_machine": {"transition_rate_per_sec": {"normal_fix": {}}},
        },
        seed=0,
    )
    truths = [_truth(i * 0.1) for i in range(100)]
    for t in truths:
        m = sim.step(t)
        assert m.mode == MODE_NORMAL_FIX


def test_false_fix_bias_persists_across_steps() -> None:
    sim = RTKGNSSSimulator(
        {
            "rate_hz": 10.0,
            "initial_mode": "FALSE_FIX",
            "modes": {
                "false_fix": {
                    "reported_sigma_xy": 0.0,
                    "reported_sigma_z": 0.0,
                    "bias_magnitude_range": [1.0, 1.0],
                    "duration_range": [9999.0, 9999.0],
                }
            },
            "state_machine": {"transition_rate_per_sec": {"false_fix": {}}},
        },
        seed=7,
    )
    truth = _truth(0.0)
    m1 = sim.step(truth)
    m2 = sim.step(_truth(0.1))
    # With zero reported noise, the bias is the only error source — should be
    # identical on consecutive steps because the truth was advanced by zero.
    # (truth at t=0.1 is at (0,0,0) still per _truth default).
    np.testing.assert_allclose(m1.position - truth.position,
                               m2.position - _truth(0.1).position)


def test_mode_statistics_counts_correctly() -> None:
    sim = RTKGNSSSimulator.with_defaults(seed=42)
    measurements = [sim.step(_truth(i * 0.1)) for i in range(50)]
    stats = mode_statistics(measurements)
    assert stats["total_steps"] == 50
    assert sum(stats["mode_steps"].values()) == 50
    assert stats["dt"] == pytest.approx(0.1, rel=0.05)


def test_unknown_outage_behavior_raises() -> None:
    model = OutageModel({"behavior": "nonsense"})
    rng = np.random.default_rng(0)
    with pytest.raises(ValueError):
        model.apply(_truth(0.0), {}, rng, {})


def test_normal_fix_default_params_are_small() -> None:
    model = NormalFixModel({})
    rng = np.random.default_rng(0)
    truth = _truth(0.0)
    measurement = model.apply(truth, {}, rng, {})
    err = horizontal_error(truth, measurement)
    # Defaults: sigma_xy=0.02 — a single sample shouldn't usually exceed ~0.2m
    assert err is not None and err < 0.5
