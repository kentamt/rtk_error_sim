"""Plot horizontal error over time, plus the reported uncertainty bound."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional, Sequence, Union

import numpy as np

from ..core.types import GNSSMeasurement, TruthState
from ..metrics import horizontal_error


def plot_error_timeseries(
    truths: Sequence[TruthState],
    measurements: Iterable[GNSSMeasurement],
    output: Optional[Union[str, Path]] = None,
    title: str = "Horizontal Error vs Reported Sigma",
    sigma_multiplier: float = 3.0,
    show: bool = False,
):
    """Time-series plot of |e_xy(t)| with a k*sigma envelope."""
    import matplotlib.pyplot as plt

    measurements = list(measurements)
    ts: list[float] = []
    errs: list[float] = []
    sigmas: list[float] = []
    for truth, meas in zip(truths, measurements):
        ts.append(meas.t)
        # Insert NaN for OUTAGE (so the line and sigma envelope break visibly
        # in the plot rather than carrying through a stale / undefined value),
        # and for any measurement that has no usable error/covariance.
        err = horizontal_error(truth, meas)
        if meas.mode == "OUTAGE" or err is None or meas.covariance is None:
            errs.append(np.nan)
            sigmas.append(np.nan)
            continue
        errs.append(err)
        sigmas.append(
            float(np.sqrt(0.5 * (meas.covariance[0, 0] + meas.covariance[1, 1])))
        )

    fig, ax = plt.subplots(figsize=(10, 4))
    if ts:
        ts_arr = np.asarray(ts, dtype=float)
        errs_arr = np.asarray(errs, dtype=float)
        sigmas_arr = np.asarray(sigmas, dtype=float)
        ax.plot(ts_arr, errs_arr, "b-", linewidth=1.0, label="|error_xy|")
        ax.plot(
            ts_arr,
            sigma_multiplier * sigmas_arr,
            "r--",
            linewidth=1.0,
            label=f"{sigma_multiplier:g}·σ_xy reported",
        )
    ax.set_xlabel("time [s]")
    ax.set_ylabel("horizontal error [m]")
    ax.set_title(title)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="best", fontsize=8)
    fig.tight_layout()

    if output is not None:
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output, dpi=120)
    if show:
        plt.show()
    return fig
