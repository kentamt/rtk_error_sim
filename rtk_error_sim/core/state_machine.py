"""Discrete-mode GNSS state machine.

For each step of duration ``dt`` the probability of transitioning to a target
mode is ``p_step = 1 - exp(-lambda * dt)`` where ``lambda`` is the configured
event rate per second. Scintillation / environment risk scales the rates per
target mode via ``rate' = rate * (1 + alpha * risk)``.

Optional ``duration_range`` per mode lets the simulator hold a mode for a
sampled minimum duration before any outgoing transition is allowed (useful for
False Fix, Outage, and Jump, whose realistic durations are not well captured by
a memoryless Poisson process alone).
"""

from __future__ import annotations

import math
from typing import Any, Dict, Mapping, Optional, Tuple

import numpy as np

from .exceptions import ConfigError
from .types import ALL_MODES, MODE_NORMAL_FIX


class GNSSStateMachine:
    """Markov-style mode selector with optional minimum-duration holds."""

    def __init__(
        self,
        config: Mapping[str, Any],
        rng: np.random.Generator,
        duration_ranges: Optional[Mapping[str, Tuple[float, float]]] = None,
    ) -> None:
        transitions_cfg = config.get("transition_rate_per_sec") or {}
        self.transitions: Dict[str, Dict[str, float]] = {}
        for from_mode, targets in transitions_cfg.items():
            key = str(from_mode).upper()
            if not isinstance(targets, Mapping):
                raise ConfigError(
                    f"transition_rate_per_sec.{from_mode} must be a mapping"
                )
            self.transitions[key] = {
                str(t).upper(): float(rate) for t, rate in targets.items()
            }

        initial = str(config.get("initial_mode", MODE_NORMAL_FIX)).upper()
        if initial not in ALL_MODES:
            raise ConfigError(f"initial_mode {initial!r} is not a known GNSS mode")
        self.current_mode: str = initial

        self.duration_ranges: Dict[str, Tuple[float, float]] = {}
        if duration_ranges:
            for mode, rng_pair in duration_ranges.items():
                lo, hi = float(rng_pair[0]), float(rng_pair[1])
                if hi < lo:
                    raise ConfigError(
                        f"duration_range for {mode} has hi < lo: {rng_pair}"
                    )
                self.duration_ranges[str(mode).upper()] = (lo, hi)

        self._rng = rng
        self._mode_entered_at: Optional[float] = None
        self._mode_duration: Optional[float] = None

    # ------------------------------------------------------------------ utils

    def _sample_duration(self, mode: str) -> Optional[float]:
        rng_pair = self.duration_ranges.get(mode)
        if rng_pair is None:
            return None
        lo, hi = rng_pair
        if hi == lo:
            return lo
        return float(self._rng.uniform(lo, hi))

    def _ensure_entered(self, t: float) -> None:
        if self._mode_entered_at is None:
            self._mode_entered_at = t
            self._mode_duration = self._sample_duration(self.current_mode)

    # ------------------------------------------------------------------ step

    def step(self, t: float, dt: float, context: Mapping[str, Any]) -> str:
        """Advance the state machine and return the new mode.

        ``context`` may contain ``scintillation_intensity`` and
        ``environment_risk`` (both in [0, 1]) and ``transition_scaling`` (a
        ``{mode -> alpha}`` mapping). Missing entries default to neutral.
        """
        self._ensure_entered(t)
        assert self._mode_entered_at is not None  # for type checkers

        elapsed = t - self._mode_entered_at
        if (
            self._mode_duration is not None
            and elapsed < self._mode_duration
        ):
            return self.current_mode

        rates = self.transitions.get(self.current_mode)
        if not rates or dt <= 0.0:
            return self.current_mode

        intensity = float(context.get("scintillation_intensity", 0.0))
        env_risk = float(context.get("environment_risk", 0.0))
        risk = max(intensity, env_risk)
        scaling = context.get("transition_scaling") or {}
        scaling_lc = {str(k).lower(): float(v) for k, v in scaling.items()}

        adjusted: Dict[str, float] = {}
        for target, rate in rates.items():
            alpha = scaling_lc.get(target.lower(), 0.0)
            adjusted[target] = max(0.0, rate * (1.0 + alpha * risk))

        # Draw an independent Bernoulli per candidate transition. If multiple
        # fire in the same step, pick one weighted by their rates.
        candidates: list[str] = []
        for target, rate in adjusted.items():
            if rate <= 0.0:
                continue
            p = 1.0 - math.exp(-rate * dt)
            if self._rng.random() < p:
                candidates.append(target)

        if not candidates:
            return self.current_mode

        weights = np.array([adjusted[c] for c in candidates], dtype=float)
        weights_sum = weights.sum()
        if weights_sum <= 0.0:
            new_mode = candidates[0]
        else:
            weights /= weights_sum
            new_mode = candidates[int(self._rng.choice(len(candidates), p=weights))]

        self.current_mode = new_mode
        self._mode_entered_at = t
        self._mode_duration = self._sample_duration(new_mode)
        return self.current_mode

    # ----------------------------------------------------------------- views

    @property
    def time_in_mode(self) -> Optional[float]:
        if self._mode_entered_at is None:
            return None
        return self._mode_entered_at

    @property
    def mode_duration(self) -> Optional[float]:
        return self._mode_duration
