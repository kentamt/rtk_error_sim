"""Write simulated measurements + matched truth + per-step diagnostics to CSV."""

from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Union

import numpy as np

from ..core.types import GNSSMeasurement, TruthState


HEADER = [
    "t",
    "x_meas",
    "y_meas",
    "z_meas",
    "status",
    "mode",
    "is_valid",
    "cov_xx",
    "cov_yy",
    "cov_zz",
    "x_true",
    "y_true",
    "z_true",
    "error_x",
    "error_y",
    "error_z",
    "error_norm",
    "scintillation_intensity",
    "num_satellites",
    "hdop",
    "cn0_mean",
    "correction_age",
    "cycle_slip_count",
]


def _meta(meas: GNSSMeasurement, key: str, default=None):
    return meas.metadata.get(key, default) if meas.metadata else default


def _fmt(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        if math.isnan(value):
            return ""
        return f"{value:.9g}"
    return str(value)


def write_measurements_csv(
    path: Union[str, Path],
    truths: Sequence[TruthState],
    measurements: Iterable[GNSSMeasurement],
) -> None:
    """Write paired truth / measurement rows to CSV.

    ``truths`` and ``measurements`` must be of equal length and aligned by
    index. Errors are computed only when the measurement is valid; otherwise
    the error columns are blank.
    """
    measurements = list(measurements)
    if len(truths) != len(measurements):
        raise ValueError(
            f"truths ({len(truths)}) and measurements ({len(measurements)}) "
            f"must have the same length"
        )

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(HEADER)
        for truth, meas in zip(truths, measurements):
            cov = meas.covariance
            pos = meas.position
            if meas.is_valid and pos is not None:
                err = pos - truth.position
                err_norm = float(np.linalg.norm(err))
                err_vals: List[Optional[float]] = [
                    float(err[0]),
                    float(err[1]),
                    float(err[2]),
                    err_norm,
                ]
            else:
                err_vals = [None, None, None, None]

            row = [
                _fmt(meas.t),
                _fmt(None if pos is None else float(pos[0])),
                _fmt(None if pos is None else float(pos[1])),
                _fmt(None if pos is None else float(pos[2])),
                meas.status,
                meas.mode,
                "1" if meas.is_valid else "0",
                _fmt(None if cov is None else float(cov[0, 0])),
                _fmt(None if cov is None else float(cov[1, 1])),
                _fmt(None if cov is None else float(cov[2, 2])),
                _fmt(float(truth.position[0])),
                _fmt(float(truth.position[1])),
                _fmt(float(truth.position[2])),
                _fmt(err_vals[0]),
                _fmt(err_vals[1]),
                _fmt(err_vals[2]),
                _fmt(err_vals[3]),
                _fmt(_meta(meas, "scintillation_intensity")),
                _fmt(_meta(meas, "num_satellites")),
                _fmt(_meta(meas, "hdop")),
                _fmt(_meta(meas, "cn0_mean")),
                _fmt(_meta(meas, "correction_age")),
                _fmt(_meta(meas, "cycle_slip_count")),
            ]
            writer.writerow(row)
