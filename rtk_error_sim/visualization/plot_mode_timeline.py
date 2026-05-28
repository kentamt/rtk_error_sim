"""Plot a coloured timeline showing which hidden mode was active at each step."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional, Union

from ..core.types import GNSSMeasurement


_MODE_COLORS = {
    "NORMAL_FIX": "tab:green",
    "DEGRADED_FIX": "tab:olive",
    "FLOAT": "tab:orange",
    "FALSE_FIX": "tab:red",
    "JUMP": "magenta",
    "DRIFT": "tab:purple",
    "OUTAGE": "dimgray",
    "MULTIPATH": "tab:cyan",
}


def plot_mode_timeline(
    measurements: Iterable[GNSSMeasurement],
    output: Optional[Union[str, Path]] = None,
    title: str = "Hidden Mode Timeline",
    show: bool = False,
):
    """Stack-of-bars timeline coloured by hidden mode."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    measurements = list(measurements)
    if not measurements:
        raise ValueError("plot_mode_timeline: empty measurement list")

    fig, ax = plt.subplots(figsize=(10, 2.0))

    # Build contiguous runs and draw a span per run.
    current_mode = measurements[0].mode
    current_start = measurements[0].t
    for m in measurements[1:]:
        if m.mode != current_mode:
            ax.axvspan(
                current_start,
                m.t,
                color=_MODE_COLORS.get(current_mode, "tab:blue"),
                alpha=0.7,
            )
            current_mode = m.mode
            current_start = m.t
    ax.axvspan(
        current_start,
        measurements[-1].t,
        color=_MODE_COLORS.get(current_mode, "tab:blue"),
        alpha=0.7,
    )

    ax.set_xlim(measurements[0].t, measurements[-1].t)
    ax.set_yticks([])
    ax.set_xlabel("time [s]")
    ax.set_title(title)

    # Build a single legend with one entry per mode seen
    seen = sorted({m.mode for m in measurements})
    handles = [
        Rectangle((0, 0), 1, 1, color=_MODE_COLORS.get(mode, "tab:blue"))
        for mode in seen
    ]
    ax.legend(
        handles, seen, loc="upper right", fontsize=7, ncol=min(len(seen), 4)
    )
    fig.tight_layout()

    if output is not None:
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output, dpi=120)
    if show:
        plt.show()
    return fig
