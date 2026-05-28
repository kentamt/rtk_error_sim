"""Read a ground-truth trajectory from CSV.

Required columns: ``t,x,y,z,vx,vy,vz``.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import List, Union

import numpy as np

from ..core.exceptions import ConfigError
from ..core.types import TruthState


REQUIRED_COLUMNS = ("t", "x", "y", "z", "vx", "vy", "vz")


def read_truth_csv(
    path: Union[str, Path], frame_id: str = "map"
) -> List[TruthState]:
    """Read a truth trajectory from CSV.

    Extra columns (e.g. ``qx, qy, qz, qw`` for orientation) are ignored at the
    type level but available via the raw rows.
    """
    path = Path(path)
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ConfigError(
                f"Truth CSV {path} is missing required columns: {missing}"
            )
        states: List[TruthState] = []
        for row in reader:
            try:
                state = TruthState(
                    t=float(row["t"]),
                    position=np.array(
                        [float(row["x"]), float(row["y"]), float(row["z"])]
                    ),
                    velocity=np.array(
                        [float(row["vx"]), float(row["vy"]), float(row["vz"])]
                    ),
                    frame_id=frame_id,
                )
            except (TypeError, ValueError) as exc:
                raise ConfigError(
                    f"Failed to parse row {reader.line_num} of {path}: {exc}"
                ) from exc
            states.append(state)
    return states
