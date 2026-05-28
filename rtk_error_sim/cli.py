"""Command-line interface: ``rtk-error-sim run`` and ``rtk-error-sim plot``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional, Sequence

from .core.simulator import RTKGNSSSimulator
from .io import read_truth_csv, write_measurements_csv
from .metrics import mode_statistics


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rtk-error-sim",
        description="Positioning-level RTK-GNSS fault simulator.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser(
        "run", help="Run the simulator over a truth CSV and write measurements."
    )
    p_run.add_argument("--input", required=True, help="Path to truth CSV")
    p_run.add_argument("--config", required=True, help="Path to YAML config")
    p_run.add_argument(
        "--output", required=True, help="Path to output measurements CSV"
    )
    p_run.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed (overrides config's random_seed)",
    )
    p_run.add_argument(
        "--summary",
        action="store_true",
        help="Print a short mode-statistics summary to stdout",
    )

    p_plot = sub.add_parser(
        "plot",
        help="Plot truth, measurements, error timeseries, and mode timeline.",
    )
    p_plot.add_argument("--truth", required=True, help="Path to truth CSV")
    p_plot.add_argument(
        "--measurements",
        required=True,
        help="Path to measurements CSV (output of `run`)",
    )
    p_plot.add_argument("--output", required=True, help="Output directory")

    return parser


def _cmd_run(args: argparse.Namespace) -> int:
    sim = RTKGNSSSimulator.from_yaml(args.config, seed=args.seed)
    truths = read_truth_csv(args.input)
    measurements = sim.run(truths)
    write_measurements_csv(args.output, truths, measurements)
    if args.summary:
        stats = mode_statistics(measurements)
        print(f"Total steps: {stats['total_steps']}, dt={stats['dt']:.3f}s")
        print("Time per mode (seconds):")
        for mode, secs in sorted(
            stats["mode_seconds"].items(), key=lambda kv: -kv[1]
        ):
            print(f"  {mode:<14} {secs:8.2f}")
        false_fix = stats["events"].get("FALSE_FIX")
        if false_fix:
            print(
                f"FALSE_FIX events: count={false_fix['count']}, "
                f"mean={false_fix['mean_seconds']:.2f}s, "
                f"max={false_fix['max_seconds']:.2f}s"
            )
    return 0


def _cmd_plot(args: argparse.Namespace) -> int:
    from .visualization import (
        plot_error_timeseries,
        plot_mode_timeline,
        plot_trajectory,
    )
    from .core.types import GNSSMeasurement, TruthState
    import csv
    import math
    import numpy as np

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    truths: List[TruthState] = read_truth_csv(args.truth)
    measurements: List[GNSSMeasurement] = []
    with open(args.measurements, "r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            def f(key: str) -> Optional[float]:
                value = row.get(key, "")
                if value in ("", None):
                    return None
                try:
                    parsed = float(value)
                except ValueError:
                    return None
                return None if math.isnan(parsed) else parsed

            t = f("t") or 0.0
            x, y, z = f("x_meas"), f("y_meas"), f("z_meas")
            cov = None
            cxx, cyy, czz = f("cov_xx"), f("cov_yy"), f("cov_zz")
            if cxx is not None and cyy is not None and czz is not None:
                cov = np.diag([cxx, cyy, czz])
            pos = None
            if x is not None and y is not None and z is not None:
                pos = np.array([x, y, z])
            measurements.append(
                GNSSMeasurement(
                    t=t,
                    position=pos,
                    covariance=cov,
                    status=row.get("status", ""),
                    mode=row.get("mode", ""),
                    is_valid=row.get("is_valid", "0") == "1",
                    metadata={
                        "scintillation_intensity": f("scintillation_intensity"),
                    },
                )
            )

    plot_trajectory(truths, measurements, output=output_dir / "trajectory.png")
    plot_error_timeseries(
        truths, measurements, output=output_dir / "error_timeseries.png"
    )
    plot_mode_timeline(measurements, output=output_dir / "mode_timeline.png")
    print(f"Wrote plots to {output_dir}/")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.cmd == "run":
        return _cmd_run(args)
    if args.cmd == "plot":
        return _cmd_plot(args)
    parser.error(f"Unknown command: {args.cmd}")
    return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
