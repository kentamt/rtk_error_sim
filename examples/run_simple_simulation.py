"""Run a 5-minute simulation against a straight-line truth trajectory.

    python examples/run_simple_simulation.py

Prints per-mode time spent and the maximum horizontal error.
"""

from __future__ import annotations

import numpy as np

from rtk_error_sim import RTKGNSSSimulator, TruthState
from rtk_error_sim.metrics import horizontal_error, mode_statistics


def main() -> None:
    sim = RTKGNSSSimulator.with_defaults(seed=42)
    dt = 1.0 / sim.rate_hz

    duration_s = 300.0
    n_steps = int(duration_s / dt)

    speed = 5.0  # m/s along +x
    measurements = []
    truths = []
    for i in range(n_steps):
        t = i * dt
        truth = TruthState(
            t=t,
            position=np.array([speed * t, 0.0, 0.0]),
            velocity=np.array([speed, 0.0, 0.0]),
        )
        truths.append(truth)
        measurements.append(sim.step(truth))

    stats = mode_statistics(measurements)
    print(f"Steps: {stats['total_steps']}, dt={stats['dt']:.3f}s")
    print("Time per mode (s):")
    for mode, secs in sorted(stats["mode_seconds"].items(), key=lambda kv: -kv[1]):
        print(f"  {mode:<14} {secs:8.2f}")

    valid_errors = [
        horizontal_error(t, m)
        for t, m in zip(truths, measurements)
        if m.is_valid
    ]
    valid_errors = [e for e in valid_errors if e is not None]
    if valid_errors:
        print(f"Max horizontal error: {max(valid_errors):.3f} m")
        print(f"Median horizontal error: {np.median(valid_errors):.3f} m")


if __name__ == "__main__":
    main()
