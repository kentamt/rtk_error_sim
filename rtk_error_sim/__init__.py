"""RTK-GNSS positioning-level fault simulator.

This package simulates RTK-GNSS positioning-solution errors.
It does NOT simulate GNSS RF signals, raw satellite observations,
or RTK ambiguity resolution.
"""

from .core.types import (
    TruthState,
    GNSSMeasurement,
    STATUS_FIX,
    STATUS_FLOAT,
    STATUS_NO_FIX,
    STATUS_INVALID,
    MODE_NORMAL_FIX,
    MODE_DEGRADED_FIX,
    MODE_FLOAT,
    MODE_FALSE_FIX,
    MODE_JUMP,
    MODE_DRIFT,
    MODE_OUTAGE,
    MODE_MULTIPATH,
)
from .core.simulator import RTKGNSSSimulator
from .core.exceptions import RTKErrorSimError, ConfigError, UnknownModeError

__version__ = "0.1.0"

__all__ = [
    "RTKGNSSSimulator",
    "TruthState",
    "GNSSMeasurement",
    "STATUS_FIX",
    "STATUS_FLOAT",
    "STATUS_NO_FIX",
    "STATUS_INVALID",
    "MODE_NORMAL_FIX",
    "MODE_DEGRADED_FIX",
    "MODE_FLOAT",
    "MODE_FALSE_FIX",
    "MODE_JUMP",
    "MODE_DRIFT",
    "MODE_OUTAGE",
    "MODE_MULTIPATH",
    "RTKErrorSimError",
    "ConfigError",
    "UnknownModeError",
    "__version__",
]
