"""False Fix: wrong integer ambiguity — confidently reports FIX with a bias.

The hidden bias is sampled when the mode is entered and held constant for the
event's duration. The reported covariance is *small* (FIX-like), so a naive
downstream system will overtrust the measurement — this is the whole point of
modelling false Fix as a separate mode.
"""

from __future__ import annotations

from typing import Any, Mapping

import numpy as np

from ..core.types import (
    MODE_FALSE_FIX,
    STATUS_FIX,
    GNSSMeasurement,
    TruthState,
)
from .base import ErrorModel


class FalseFixModel(ErrorModel):
    mode_name = MODE_FALSE_FIX
    reported_status = STATUS_FIX

    def reset(
        self,
        internal_state: dict,
        rng: np.random.Generator,
        context: Mapping[str, Any],
    ) -> None:
        lo, hi = self.params.get("bias_magnitude_range", [0.3, 2.0])
        magnitude = float(rng.uniform(float(lo), float(hi)))
        direction = rng.normal(size=3)
        # Vertical bias is typically smaller for RTK false Fix; allow tuning.
        z_scale = float(self.params.get("z_bias_scale", 0.5))
        direction[2] *= z_scale
        norm = np.linalg.norm(direction)
        if norm == 0.0:
            direction = np.array([1.0, 0.0, 0.0])
        else:
            direction = direction / norm
        internal_state["false_fix_bias"] = direction * magnitude

    def apply(
        self,
        truth: TruthState,
        internal_state: dict,
        rng: np.random.Generator,
        context: Mapping[str, Any],
    ) -> GNSSMeasurement:
        bias = internal_state.get("false_fix_bias")
        if bias is None:
            # Defensive: reset wasn't called (shouldn't happen via the
            # simulator). Sample on the fly.
            self.reset(internal_state, rng, context)
            bias = internal_state["false_fix_bias"]

        sxy = float(self.params.get("reported_sigma_xy", 0.02))
        sz = float(self.params.get("reported_sigma_z", 0.05))
        noise = self._sample_gaussian(rng, sxy, sz)
        position = truth.position + bias + noise
        covariance = self._diag_covariance(sxy, sz)
        metadata = {
            "num_satellites": int(self.params.get("num_satellites", 12)),
            "hdop": float(self.params.get("hdop", 0.9)),
            "cn0_mean": float(self.params.get("cn0_mean", 42.0)),
            "correction_age": float(self.params.get("correction_age", 2.0)),
            "cycle_slip_count": 0,
            # Hidden information: useful for evaluation but a public consumer
            # would normally strip these (see GNSSMeasurement.public_view).
            "hidden_bias": np.asarray(bias).tolist(),
        }
        return self._make_measurement(
            truth, position, covariance, is_valid=True, metadata=metadata
        )
