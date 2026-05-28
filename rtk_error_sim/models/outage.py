"""Outage: measurement is dropped, marked invalid, or the last fix is held.

``hold_last`` is the most dangerous behaviour: the receiver keeps publishing the
last position with a small reported sigma, so a downstream consumer that only
checks status will silently use a stale position.
"""

from __future__ import annotations

from typing import Any, Mapping

import numpy as np

from ..core.types import (
    MODE_OUTAGE,
    STATUS_FIX,
    STATUS_INVALID,
    STATUS_NO_FIX,
    GNSSMeasurement,
    TruthState,
)
from .base import ErrorModel


class OutageModel(ErrorModel):
    mode_name = MODE_OUTAGE
    reported_status = STATUS_NO_FIX

    def apply(
        self,
        truth: TruthState,
        internal_state: dict,
        rng: np.random.Generator,
        context: Mapping[str, Any],
    ) -> GNSSMeasurement:
        behavior = str(self.params.get("behavior", "drop")).lower()

        if behavior == "drop":
            return self._make_measurement(
                truth,
                position=None,
                covariance=None,
                is_valid=False,
                status=STATUS_NO_FIX,
                metadata={"outage_behavior": "drop"},
            )

        if behavior == "invalid":
            return self._make_measurement(
                truth,
                position=None,
                covariance=None,
                is_valid=False,
                status=STATUS_INVALID,
                metadata={"outage_behavior": "invalid"},
            )

        if behavior == "hold_last":
            last_position = context.get("last_position")
            if last_position is None:
                # No prior measurement to hold — fall back to drop.
                return self._make_measurement(
                    truth,
                    position=None,
                    covariance=None,
                    is_valid=False,
                    status=STATUS_NO_FIX,
                    metadata={"outage_behavior": "hold_last", "fallback": "drop"},
                )
            sxy = float(self.params.get("hold_sigma_xy", 0.05))
            sz = float(self.params.get("hold_sigma_z", 0.10))
            covariance = self._diag_covariance(sxy, sz)
            position = np.asarray(last_position, dtype=float).copy()
            return self._make_measurement(
                truth,
                position=position,
                covariance=covariance,
                is_valid=True,
                # Reports FIX confidently — that is what makes hold_last
                # dangerous.
                status=STATUS_FIX,
                metadata={"outage_behavior": "hold_last", "stale": True},
            )

        raise ValueError(f"Unknown outage behavior: {behavior!r}")
