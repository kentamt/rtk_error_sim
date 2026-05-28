"""Normal RTK Fix: small unbiased Gaussian noise with small reported sigma."""

from __future__ import annotations

from typing import Any, Mapping

import numpy as np

from ..core.types import (
    MODE_NORMAL_FIX,
    STATUS_FIX,
    GNSSMeasurement,
    TruthState,
)
from .base import ErrorModel


class NormalFixModel(ErrorModel):
    mode_name = MODE_NORMAL_FIX
    reported_status = STATUS_FIX

    def apply(
        self,
        truth: TruthState,
        internal_state: dict,
        rng: np.random.Generator,
        context: Mapping[str, Any],
    ) -> GNSSMeasurement:
        sxy = float(self.params.get("sigma_xy", 0.02))
        sz = float(self.params.get("sigma_z", 0.05))
        noise = self._sample_gaussian(rng, sxy, sz)
        position = truth.position + noise
        covariance = self._diag_covariance(sxy, sz)
        metadata = {
            "num_satellites": int(self.params.get("num_satellites", 14)),
            "hdop": float(self.params.get("hdop", 0.7)),
            "cn0_mean": float(self.params.get("cn0_mean", 45.0)),
            "correction_age": float(self.params.get("correction_age", 1.0)),
            "cycle_slip_count": 0,
        }
        return self._make_measurement(
            truth, position, covariance, is_valid=True, metadata=metadata
        )
