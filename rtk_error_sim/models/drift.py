"""Drift: slowly evolving bias from an AR(1) process, clamped to ``max_bias``."""

from __future__ import annotations

from typing import Any, Mapping

import numpy as np

from ..core.types import (
    MODE_DRIFT,
    STATUS_FIX,
    STATUS_FLOAT,
    GNSSMeasurement,
    TruthState,
)
from .base import ErrorModel


class DriftModel(ErrorModel):
    mode_name = MODE_DRIFT
    reported_status = STATUS_FIX

    def reset(
        self,
        internal_state: dict,
        rng: np.random.Generator,
        context: Mapping[str, Any],
    ) -> None:
        # Start drift from zero on each entry — the simulator treats DRIFT as a
        # bounded random walk for the duration of this event.
        internal_state["drift_bias"] = np.zeros(3, dtype=float)

    def apply(
        self,
        truth: TruthState,
        internal_state: dict,
        rng: np.random.Generator,
        context: Mapping[str, Any],
    ) -> GNSSMeasurement:
        rho = float(self.params.get("rho", 0.99))
        noise_sigma = float(self.params.get("drift_noise_sigma", 0.01))
        max_bias = float(self.params.get("max_bias", 1.0))
        z_scale = float(self.params.get("z_drift_scale", 0.5))

        bias = np.asarray(
            internal_state.get("drift_bias", np.zeros(3)), dtype=float
        )
        eta = rng.normal(0.0, noise_sigma, size=3)
        eta[2] *= z_scale
        bias = rho * bias + eta

        norm = float(np.linalg.norm(bias))
        if norm > max_bias and norm > 0.0:
            bias = bias * (max_bias / norm)
        internal_state["drift_bias"] = bias

        sxy = float(self.params.get("sigma_xy", 0.10))
        sz = float(self.params.get("sigma_z", 0.25))
        noise = self._sample_gaussian(rng, sxy, sz)
        position = truth.position + bias + noise
        covariance = self._diag_covariance(sxy, sz)

        status = str(self.params.get("status", STATUS_FIX)).upper()
        if status not in (STATUS_FIX, STATUS_FLOAT):
            status = STATUS_FIX

        metadata = {
            "num_satellites": int(self.params.get("num_satellites", 11)),
            "hdop": float(self.params.get("hdop", 1.1)),
            "cn0_mean": float(self.params.get("cn0_mean", 40.0)),
            "correction_age": float(self.params.get("correction_age", 4.0)),
            "cycle_slip_count": 0,
            "hidden_drift": bias.tolist(),
        }
        return self._make_measurement(
            truth, position, covariance, is_valid=True, status=status, metadata=metadata
        )
