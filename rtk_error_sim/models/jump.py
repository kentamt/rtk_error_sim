"""Jump / cycle slip: sudden one-step position discontinuity."""

from __future__ import annotations

from typing import Any, Mapping

import numpy as np

from ..core.types import (
    MODE_JUMP,
    STATUS_FIX,
    STATUS_FLOAT,
    GNSSMeasurement,
    TruthState,
)
from .base import ErrorModel


class JumpModel(ErrorModel):
    mode_name = MODE_JUMP
    reported_status = STATUS_FIX

    def reset(
        self,
        internal_state: dict,
        rng: np.random.Generator,
        context: Mapping[str, Any],
    ) -> None:
        lo, hi = self.params.get("jump_magnitude_range", [0.1, 3.0])
        magnitude = float(rng.uniform(float(lo), float(hi)))
        direction = rng.normal(size=3)
        direction[2] *= float(self.params.get("z_jump_scale", 0.3))
        norm = np.linalg.norm(direction)
        if norm == 0.0:
            direction = np.array([1.0, 0.0, 0.0])
        else:
            direction = direction / norm
        internal_state["jump_offset"] = direction * magnitude

    def apply(
        self,
        truth: TruthState,
        internal_state: dict,
        rng: np.random.Generator,
        context: Mapping[str, Any],
    ) -> GNSSMeasurement:
        offset = internal_state.get("jump_offset")
        if offset is None:
            self.reset(internal_state, rng, context)
            offset = internal_state["jump_offset"]

        sxy = float(self.params.get("sigma_xy", 0.05))
        sz = float(self.params.get("sigma_z", 0.10))
        noise = self._sample_gaussian(rng, sxy, sz)
        position = truth.position + offset + noise
        covariance = self._diag_covariance(sxy, sz)
        status = str(self.params.get("status", STATUS_FIX)).upper()
        if status not in (STATUS_FIX, STATUS_FLOAT):
            status = STATUS_FIX
        metadata = {
            "num_satellites": int(self.params.get("num_satellites", 10)),
            "hdop": float(self.params.get("hdop", 1.0)),
            "cn0_mean": float(self.params.get("cn0_mean", 38.0)),
            "correction_age": float(self.params.get("correction_age", 3.0)),
            "cycle_slip_count": int(self.params.get("cycle_slip_count", 1)),
            "hidden_jump_offset": np.asarray(offset).tolist(),
        }
        return self._make_measurement(
            truth, position, covariance, is_valid=True, status=status, metadata=metadata
        )
