"""Run a fault-rich simulation and render all three diagnostic plots.

    python examples/plot_results.py           # open canvases (default)
    python examples/plot_results.py --save DIR  # write PNGs to DIR instead

By default this opens interactive matplotlib windows. Pass ``--save DIR`` to
write ``trajectory.png``, ``error_timeseries.png``, and ``mode_timeline.png``
to that directory instead of showing.

Uses the aggressive fault-injection preset so the plots actually show
something — false Fix events, jumps, outages, etc.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from rtk_error_sim import RTKGNSSSimulator, TruthState
from rtk_error_sim.visualization import (
    plot_error_timeseries,
    plot_mode_timeline,
    plot_trajectory,
)

# Stadium-shaped race circuit. The vehicle travels counterclockwise. Closure
# back to the start/finish line at the origin is smooth because the previous
# section (the left semicircle) naturally arrives at (0, 0) heading east.
# Sparse colinear groups keep straights visibly straight under Catmull-Rom;
# denser clusters on corners control the radius.
_RACE_WAYPOINTS = (
    np.array(
        [
            # main straight (east) -------------------------------------------
            (0.0, 0.0),
            (100.0, 0.0),
            (200.0, 0.0),
            (300.0, 0.0),
            # turn 1: wide right-hand 180° sweeper ---------------------------
            (370.0, 30.0),
            (410.0, 100.0),
            (390.0, 170.0),
            (320.0, 200.0),
            # north straight (west) with a chicane mid-straight ---------------
            (240.0, 200.0),
            (180.0, 222.0),   # chicane apex 1 (upward kink)
            (120.0, 200.0),
            (60.0, 178.0),    # chicane apex 2 (downward kink)
            (0.0, 200.0),
            # turn 2: tight left-hand hairpin --------------------------------
            (-70.0, 185.0),
            (-115.0, 135.0),
            (-125.0, 100.0),
            (-115.0, 65.0),
            (-70.0, 15.0),
            # spline closes back to (0, 0) heading east — smooth tangent
            # because the prior waypoint is northwest of the origin.
        ]
    )
    * 0.25  # overall scale
)


def _catmull_rom_segment(
    p0: np.ndarray,
    p1: np.ndarray,
    p2: np.ndarray,
    p3: np.ndarray,
    n_samples: int,
) -> np.ndarray:
    """Sample a centripetal-ish Catmull-Rom segment from p1 to p2."""
    t = np.linspace(0.0, 1.0, n_samples, endpoint=False).reshape(-1, 1)
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def _catmull_rom_closed(
    waypoints: np.ndarray, samples_per_segment: int = 400
) -> np.ndarray:
    """Closed Catmull-Rom spline through ``waypoints``."""
    n = len(waypoints)
    pieces = []
    for i in range(n):
        p0 = waypoints[(i - 1) % n]
        p1 = waypoints[i % n]
        p2 = waypoints[(i + 1) % n]
        p3 = waypoints[(i + 2) % n]
        pieces.append(_catmull_rom_segment(p0, p1, p2, p3, samples_per_segment))
    return np.vstack(pieces)


def _race_circuit_trajectory(
    duration_s: float,
    dt: float,
    speed: float = 30.0,
) -> list[TruthState]:
    """Closed race-circuit-shaped trajectory traversed at constant speed.

    Catmull-Rom spline through :data:`_RACE_WAYPOINTS` defines the track;
    arc-length parametrisation makes the vehicle take longer through corners
    than through straights at a fixed sample rate (i.e. *constant speed*,
    not constant angular velocity).
    """
    spline = _catmull_rom_closed(_RACE_WAYPOINTS, samples_per_segment=400)
    # close the loop so the last segment wraps to the first sample
    spline = np.vstack([spline, spline[0:1]])

    dx = np.diff(spline[:, 0])
    dy = np.diff(spline[:, 1])
    seg_len = np.hypot(dx, dy)
    arc = np.concatenate([[0.0], np.cumsum(seg_len)])
    total_length = float(arc[-1])

    n_steps = int(duration_s / dt)
    states: list[TruthState] = []
    for i in range(n_steps):
        t = i * dt
        s = (speed * t) % total_length
        idx = int(np.searchsorted(arc, s)) - 1
        if idx < 0:
            idx = 0
        if idx >= len(arc) - 1:
            idx = len(arc) - 2
        span = arc[idx + 1] - arc[idx]
        frac = 0.0 if span <= 0 else (s - arc[idx]) / span
        px = spline[idx, 0] + frac * dx[idx]
        py = spline[idx, 1] + frac * dy[idx]
        nx = dx[idx]
        ny = dy[idx]
        norm = np.hypot(nx, ny)
        if norm > 0.0:
            nx /= norm
            ny /= norm
        states.append(
            TruthState(
                t=t,
                position=np.array([px, py, 0.0]),
                velocity=np.array([speed * nx, speed * ny, 0.0]),
            )
        )
    return states


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        default=str(
            Path(__file__).resolve().parent.parent
            / "configs"
            / "aggressive_fault_injection.yaml"
        ),
        help="YAML config to use (default: aggressive_fault_injection.yaml)",
    )
    parser.add_argument(
        "--save",
        default=None,
        help=(
            "If given, save PNGs to this directory instead of opening "
            "interactive matplotlib windows"
        ),
    )
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument(
        "--duration", type=float, default=180.0, help="Simulation length [s]"
    )
    args = parser.parse_args(argv)

    sim = RTKGNSSSimulator.from_yaml(args.config, seed=args.seed)
    dt = 1.0 / sim.rate_hz
    truths = _race_circuit_trajectory(args.duration, dt)
    measurements = sim.run(truths)

    # Quick text summary of mode mix so the user knows what to expect.
    from rtk_error_sim.metrics import mode_statistics

    stats = mode_statistics(measurements)
    print(f"Steps: {stats['total_steps']}, dt={stats['dt']:.3f}s")
    for mode, seconds in sorted(stats["mode_seconds"].items(), key=lambda kv: -kv[1]):
        print(f"  {mode:<14} {seconds:7.2f}s")

    if args.save:
        output_dir = Path(args.save)
        output_dir.mkdir(parents=True, exist_ok=True)
        plot_trajectory(
            truths, measurements, output=output_dir / "trajectory.png"
        )
        plot_error_timeseries(
            truths, measurements, output=output_dir / "error_timeseries.png"
        )
        plot_mode_timeline(
            measurements, output=output_dir / "mode_timeline.png"
        )
        print(f"\nWrote plots to {output_dir}/")
    else:
        # Build the three figures and hand off to matplotlib's GUI loop.
        plot_trajectory(truths, measurements)
        plot_error_timeseries(truths, measurements)
        plot_mode_timeline(measurements)
        import matplotlib.pyplot as plt

        plt.show()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
