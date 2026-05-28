"""Degraded RTK Fix: still reports FIX but with larger noise / sigma."""

from __future__ import annotations

from typing import Any, Mapping

import numpy as np

from ..core.types import (
    MODE_DEGRADED_FIX,
    STATUS_FIX,
    GNSSMeasurement,
    TruthState,
)
from .base import ErrorModel


class DegradedFixModel(ErrorModel):
    mode_name = MODE_DEGRADED_FIX
    reported_status = STATUS_FIX

    def apply(
        self,
        truth: TruthState,
        internal_state: dict,
        rng: np.random.Generator,
        context: Mapping[str, Any],
    ) -> GNSSMeasurement:
        sxy = float(self.params.get("sigma_xy", 0.10))
        sz = float(self.params.get("sigma_z", 0.25))
        noise = self._sample_gaussian(rng, sxy, sz)
        position = truth.position + noise
        covariance = self._diag_covariance(sxy, sz)
        metadata = {
            "num_satellites": int(self.params.get("num_satellites", 10)),
            "hdop": float(self.params.get("hdop", 1.2)),
            "cn0_mean": float(self.params.get("cn0_mean", 38.0)),
            "correction_age": float(self.params.get("correction_age", 3.0)),
            "cycle_slip_count": 0,
        }
        return self._make_measurement(
            truth, position, covariance, is_valid=True, metadata=metadata
        )
