"""Generate a synthetic truth CSV, run the simulator, and write measurements.

    python examples/run_from_csv.py

Outputs ``truth.csv`` and ``measurements.csv`` in the current directory.
"""

from __future__ import annotations

import csv
from pathlib import Path

from rtk_error_sim import RTKGNSSSimulator
from rtk_error_sim.io import read_truth_csv, write_measurements_csv


def _write_truth_csv(path: Path, duration_s: float = 120.0, dt: float = 0.1) -> None:
    n_steps = int(duration_s / dt)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["t", "x", "y", "z", "vx", "vy", "vz"])
        speed = 3.0
        for i in range(n_steps):
            t = i * dt
            writer.writerow([t, speed * t, 0.0, 0.0, speed, 0.0, 0.0])


def main() -> None:
    here = Path(__file__).resolve().parent
    truth_path = here / "truth.csv"
    out_path = here / "measurements.csv"
    config_path = here.parent / "configs" / "mining_open_pit.yaml"

    _write_truth_csv(truth_path)
    sim = RTKGNSSSimulator.from_yaml(config_path, seed=7)
    truths = read_truth_csv(truth_path)
    measurements = sim.run(truths)
    write_measurements_csv(out_path, truths, measurements)

    print(f"Wrote {truth_path}")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
