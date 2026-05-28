"""Common base class for per-mode error models."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Mapping

import numpy as np

from ..core.types import GNSSMeasurement, TruthState


class ErrorModel(ABC):
    """Base class for a per-mode GNSS error model.

    Subclasses set :attr:`mode_name` and :attr:`reported_status` and implement
    :meth:`apply`. ``reset`` is called by the simulator whenever the state
    machine transitions *into* this mode, giving the model a chance to sample
    persistent per-event state (e.g. a false-fix bias vector).
    """

    mode_name: str = "NORMAL_FIX"
    reported_status: str = "FIX"

    def __init__(self, params: Mapping[str, Any] | None = None) -> None:
        self.params: dict = dict(params or {})

    # ------------------------------------------------------------------ hooks

    def reset(
        self,
        internal_state: dict,
        rng: np.random.Generator,
        context: Mapping[str, Any],
    ) -> None:
        """Called once when entering this mode. Default: do nothing."""

    @abstractmethod
    def apply(
        self,
        truth: TruthState,
        internal_state: dict,
        rng: np.random.Generator,
        context: Mapping[str, Any],
    ) -> GNSSMeasurement:
        """Return a corrupted measurement for the given ground-truth pose."""

    # ------------------------------------------------------------------ utils

    @staticmethod
    def _diag_covariance(sigma_xy: float, sigma_z: float) -> np.ndarray:
        return np.diag([sigma_xy * sigma_xy, sigma_xy * sigma_xy, sigma_z * sigma_z])

    @staticmethod
    def _sample_gaussian(
        rng: np.random.Generator, sigma_xy: float, sigma_z: float
    ) -> np.ndarray:
        sigmas = np.array([sigma_xy, sigma_xy, sigma_z], dtype=float)
        return rng.normal(0.0, sigmas)

    def _make_measurement(
        self,
        truth: TruthState,
        position: np.ndarray | None,
        covariance: np.ndarray | None,
        is_valid: bool,
        status: str | None = None,
        metadata: dict | None = None,
    ) -> GNSSMeasurement:
        return GNSSMeasurement(
            t=truth.t,
            position=position,
            covariance=covariance,
            status=status if status is not None else self.reported_status,
            mode=self.mode_name,
            is_valid=is_valid,
            frame_id=truth.frame_id,
            metadata=metadata or {},
        )
