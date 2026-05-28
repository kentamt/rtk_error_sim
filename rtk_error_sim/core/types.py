"""Core dataclasses and mode/status constants.

The simulator operates at the positioning-solution level: it consumes
:class:`TruthState` (the ground-truth pose) and produces :class:`GNSSMeasurement`
(a corrupted GNSS-like measurement with a reported status and covariance plus
a hidden internal mode).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

import numpy as np

# ---------------------------------------------------------------------------
# Reported receiver statuses (visible to the autonomous system)
# ---------------------------------------------------------------------------
STATUS_FIX = "FIX"
STATUS_FLOAT = "FLOAT"
STATUS_NO_FIX = "NO_FIX"
STATUS_INVALID = "INVALID"

ALL_STATUSES = (STATUS_FIX, STATUS_FLOAT, STATUS_NO_FIX, STATUS_INVALID)

# ---------------------------------------------------------------------------
# Hidden simulator modes (known only to the simulator, used for evaluation)
# ---------------------------------------------------------------------------
MODE_NORMAL_FIX = "NORMAL_FIX"
MODE_DEGRADED_FIX = "DEGRADED_FIX"
MODE_FLOAT = "FLOAT"
MODE_FALSE_FIX = "FALSE_FIX"
MODE_JUMP = "JUMP"
MODE_DRIFT = "DRIFT"
MODE_OUTAGE = "OUTAGE"
MODE_MULTIPATH = "MULTIPATH"

ALL_MODES = (
    MODE_NORMAL_FIX,
    MODE_DEGRADED_FIX,
    MODE_FLOAT,
    MODE_FALSE_FIX,
    MODE_JUMP,
    MODE_DRIFT,
    MODE_OUTAGE,
    MODE_MULTIPATH,
)


def _to_vec3(value: Any, name: str) -> np.ndarray:
    arr = np.asarray(value, dtype=float)
    if arr.shape != (3,):
        raise ValueError(f"{name} must have shape (3,), got {arr.shape}")
    return arr


@dataclass
class TruthState:
    """Ground-truth pose of a single vehicle at one timestamp."""

    t: float
    position: np.ndarray
    velocity: np.ndarray
    orientation: Optional[np.ndarray] = None
    frame_id: str = "map"

    def __post_init__(self) -> None:
        self.t = float(self.t)
        self.position = _to_vec3(self.position, "position")
        self.velocity = _to_vec3(self.velocity, "velocity")
        if self.orientation is not None:
            self.orientation = np.asarray(self.orientation, dtype=float)


@dataclass
class GNSSMeasurement:
    """A simulated GNSS measurement.

    The ``status`` and ``covariance`` are what a downstream autonomous system
    would see; ``mode`` is the hidden simulator state and is intended for
    evaluation only.
    """

    t: float
    position: Optional[np.ndarray]
    covariance: Optional[np.ndarray]
    status: str
    mode: str
    is_valid: bool
    frame_id: str = "map"
    metadata: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.position is not None:
            self.position = _to_vec3(self.position, "position")
        if self.covariance is not None:
            cov = np.asarray(self.covariance, dtype=float)
            if cov.shape != (3, 3):
                raise ValueError(
                    f"covariance must have shape (3, 3), got {cov.shape}"
                )
            self.covariance = cov

    # Convenience views ------------------------------------------------------

    def public_view(self) -> dict:
        """The information a downstream autonomous system would see."""
        return {
            "t": self.t,
            "position": self.position,
            "covariance": self.covariance,
            "status": self.status,
            "is_valid": self.is_valid,
            "frame_id": self.frame_id,
            "metadata": {
                k: v
                for k, v in self.metadata.items()
                if k not in {"hidden_bias", "hidden_drift"}
            },
        }
