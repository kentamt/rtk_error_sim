"""Ionospheric-scintillation intensity profiles.

These profiles produce a scalar intensity I(t) in [0, 1] that the simulator
uses to scale fault-transition rates and (optionally) reported C/N0. They do
not simulate signal propagation.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Mapping, Optional

import numpy as np

from ..core.exceptions import ConfigError


class ScintillationProfile(ABC):
    """Base class for intensity profiles."""

    transition_scaling: Mapping[str, float] = {}

    @abstractmethod
    def intensity(self, t: float, position: Optional[np.ndarray] = None) -> float:
        """Return scintillation intensity in [0, 1] at time ``t``."""


class NoScintillation(ScintillationProfile):
    """No scintillation — intensity is always 0."""

    transition_scaling: Mapping[str, float] = {}

    def intensity(self, t: float, position: Optional[np.ndarray] = None) -> float:
        return 0.0


class ConstantScintillation(ScintillationProfile):
    """Constant intensity at the midpoint of ``intensity_range`` (or ``level``)."""

    def __init__(self, config: Mapping[str, Any]):
        if "level" in config:
            self._level = float(config["level"])
        else:
            lo, hi = config.get("intensity_range", [0.0, 0.0])
            self._level = 0.5 * (float(lo) + float(hi))
        self._level = max(0.0, min(1.0, self._level))
        self.transition_scaling = {
            str(k).lower(): float(v)
            for k, v in (config.get("transition_scaling") or {}).items()
        }

    def intensity(self, t: float, position: Optional[np.ndarray] = None) -> float:
        return self._level


class BurstyScintillation(ScintillationProfile):
    """Alternating quiet / burst intervals with intensities sampled per burst."""

    def __init__(self, config: Mapping[str, Any], rng: np.random.Generator):
        self._rng = rng
        self.burst_duration_range = tuple(
            float(x) for x in config.get("burst_duration_range", [20.0, 120.0])
        )
        self.burst_interval_range = tuple(
            float(x) for x in config.get("burst_interval_range", [300.0, 900.0])
        )
        self.intensity_range = tuple(
            float(x) for x in config.get("intensity_range", [0.5, 1.0])
        )
        self.transition_scaling = {
            str(k).lower(): float(v)
            for k, v in (config.get("transition_scaling") or {}).items()
        }
        self._state = "quiet"
        self._current_intensity = 0.0
        self._next_change: Optional[float] = None

    def _schedule_next(self, t: float) -> None:
        if self._state == "quiet":
            self._current_intensity = 0.0
            lo, hi = self.burst_interval_range
        else:
            lo_i, hi_i = self.intensity_range
            self._current_intensity = float(self._rng.uniform(lo_i, hi_i))
            lo, hi = self.burst_duration_range
        duration = lo if hi == lo else float(self._rng.uniform(lo, hi))
        self._next_change = t + max(duration, 1e-6)

    def intensity(self, t: float, position: Optional[np.ndarray] = None) -> float:
        if self._next_change is None:
            self._schedule_next(t)
        # Allow multiple boundaries within a single timestep (e.g. when dt is
        # large relative to the burst).
        while self._next_change is not None and t >= self._next_change:
            self._state = "burst" if self._state == "quiet" else "quiet"
            self._schedule_next(self._next_change)
        return self._current_intensity


def build_scintillation(
    config: Optional[Mapping[str, Any]], rng: np.random.Generator
) -> ScintillationProfile:
    """Factory: build a scintillation profile from YAML config."""
    if not config or not config.get("enabled", False):
        return NoScintillation()
    profile = str(config.get("profile", "bursty")).lower()
    if profile == "bursty":
        return BurstyScintillation(config, rng)
    if profile == "constant":
        return ConstantScintillation(config)
    if profile == "none":
        return NoScintillation()
    raise ConfigError(f"Unknown scintillation profile: {profile!r}")
