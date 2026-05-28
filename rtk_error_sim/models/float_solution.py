"""Float solution: integer ambiguity not resolved, larger noise + larger sigma."""

from __future__ import annotations

from typing import Any, Mapping

import numpy as np

from ..core.types import (
    MODE_FLOAT,
    STATUS_FLOAT,
    GNSSMeasurement,
    TruthState,
)
from .base import ErrorModel


class FloatSolutionModel(ErrorModel):
    mode_name = MODE_FLOAT
    reported_status = STATUS_FLOAT

    def apply(
        self,
        truth: TruthState,
        internal_state: dict,
        rng: np.random.Generator,
        context: Mapping[str, Any],
    ) -> GNSSMeasurement:
        sxy = float(self.params.get("sigma_xy", 0.8))
        sz = float(self.params.get("sigma_z", 1.5))
        noise = self._sample_gaussian(rng, sxy, sz)
        position = truth.position + noise
        covariance = self._diag_covariance(sxy, sz)
        metadata = {
            "num_satellites": int(self.params.get("num_satellites", 8)),
            "hdop": float(self.params.get("hdop", 2.0)),
            "cn0_mean": float(self.params.get("cn0_mean", 35.0)),
            "correction_age": float(self.params.get("correction_age", 5.0)),
            "cycle_slip_count": int(self.params.get("cycle_slip_count", 0)),
        }
        return self._make_measurement(
            truth, position, covariance, is_valid=True, metadata=metadata
        )
