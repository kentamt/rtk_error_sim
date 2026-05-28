"""Plot the ground-truth trajectory alongside the simulated GNSS trajectory."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional, Sequence, Union

import numpy as np

from ..core.types import GNSSMeasurement, TruthState


def plot_trajectory(
    truths: Sequence[TruthState],
    measurements: Iterable[GNSSMeasurement],
    output: Optional[Union[str, Path]] = None,
    title: str = "GNSS vs Ground Truth",
    show: bool = False,
):
    """Plot the xy-plane ground truth and (valid) simulated measurements.

    Returns the matplotlib Figure. If ``output`` is given, the figure is saved
    there. Set ``show=True`` to display interactively.
    """
    import matplotlib.pyplot as plt  # lazy import

    measurements = list(measurements)
    n = len(measurements)

    truth_xy = np.array([[t.position[0], t.position[1]] for t in truths])

    # The blue "base" line is *NORMAL_FIX only* — i.e. RTK Fix. Plotting all
    # valid samples on the base line would cut huge diagonals across the track
    # whenever a fault mode (FALSE_FIX, JUMP, hold_last OUTAGE, ...) pulls the
    # reported position off the truth line. Those excursions are shown as
    # coloured per-mode overlays below.
    meas_xy = np.full((n, 2), np.nan, dtype=float)
    for i, m in enumerate(measurements):
        if m.mode == "NORMAL_FIX" and m.is_valid and m.position is not None:
            meas_xy[i, 0] = m.position[0]
            meas_xy[i, 1] = m.position[1]

    fig, ax = plt.subplots(figsize=(8, 8))
    if truth_xy.size:
        ax.plot(
            truth_xy[:, 0],
            truth_xy[:, 1],
            "k-",
            linewidth=1.5,
            label="Truth",
        )
    if not np.all(np.isnan(meas_xy)):
        ax.plot(
            meas_xy[:, 0],
            meas_xy[:, 1],
            color="tab:blue",
            linewidth=0.7,
            alpha=0.6,
            label="NORMAL_FIX (RTK Fix)",
        )

    # Highlight fault modes as coloured line segments overlaid on the base GNSS
    # trajectory. Per-mode arrays mask out non-matching samples with NaN so
    # matplotlib draws a separate segment per active interval.
    mode_colors = {
        "FALSE_FIX": "red",
        "FLOAT": "tab:orange",
        "DRIFT": "tab:purple",
        "JUMP": "magenta",
        "DEGRADED_FIX": "tab:olive",
        "OUTAGE": "gray",
    }
    for mode, color in mode_colors.items():
        seg = np.full((n, 2), np.nan, dtype=float)
        for i, m in enumerate(measurements):
            if m.mode == mode and m.is_valid and m.position is not None:
                seg[i, 0] = m.position[0]
                seg[i, 1] = m.position[1]
        if np.all(np.isnan(seg)):
            continue
        ax.plot(
            seg[:, 0],
            seg[:, 1],
            color=color,
            linewidth=1.6,
            alpha=0.9,
            label=mode,
        )

    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")
    ax.set_title(title)
    ax.axis("equal")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="best", fontsize=8)
    fig.tight_layout()

    if output is not None:
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output, dpi=120)
    if show:
        plt.show()
    return fig
