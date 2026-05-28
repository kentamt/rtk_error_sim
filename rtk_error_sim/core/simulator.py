"""High-level RTK-GNSS fault simulator.

The simulator ties together the state machine, per-mode error models, and the
external-disturbance (scintillation) profile. It consumes :class:`TruthState`
samples and emits :class:`GNSSMeasurement` samples.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, List, Mapping, Optional, Sequence, Union

import numpy as np

from ..config.defaults import DEFAULT_CONFIG, merge_with_defaults
from ..models import DEFAULT_MODEL_CLASSES, ErrorModel
from ..profiles.scintillation import build_scintillation
from .exceptions import ConfigError, UnknownModeError
from .state_machine import GNSSStateMachine
from .types import (
    ALL_MODES,
    MODE_NORMAL_FIX,
    GNSSMeasurement,
    TruthState,
)


PathLike = Union[str, Path]


class RTKGNSSSimulator:
    """Positioning-level RTK-GNSS fault simulator.

    The simulator is stateful: each call to :meth:`step` advances the hidden
    state machine and may transition to a new mode. For reproducibility, pass
    an explicit ``seed`` or include ``random_seed`` in the YAML config.
    """

    def __init__(
        self,
        config: Optional[Mapping[str, Any]] = None,
        seed: Optional[int] = None,
    ) -> None:
        self.config = merge_with_defaults(config or {})
        if seed is None:
            seed = self.config.get("random_seed", 0)
        self.rng = np.random.default_rng(seed)
        self.frame_id = str(self.config.get("frame_id", "map"))
        self.rate_hz = float(self.config.get("rate_hz", 10.0))
        if self.rate_hz <= 0.0:
            raise ConfigError("rate_hz must be positive")
        self.default_dt = 1.0 / self.rate_hz

        # Build per-mode error model instances from the modes config.
        self.models: dict[str, ErrorModel] = self._build_models(
            self.config.get("modes") or {}
        )

        # Collect duration ranges from the modes config and pass them to the
        # state machine so it can enforce realistic minimum holds.
        duration_ranges = {}
        for mode_name, mode_cfg in (self.config.get("modes") or {}).items():
            if not isinstance(mode_cfg, Mapping):
                continue
            dr = mode_cfg.get("duration_range")
            if dr is not None:
                duration_ranges[str(mode_name).upper()] = (float(dr[0]), float(dr[1]))

        sm_cfg = dict(self.config.get("state_machine") or {})
        sm_cfg.setdefault(
            "initial_mode", self.config.get("initial_mode", MODE_NORMAL_FIX)
        )
        self.state_machine = GNSSStateMachine(
            sm_cfg, self.rng, duration_ranges=duration_ranges
        )

        self.scintillation = build_scintillation(
            self.config.get("scintillation"), self.rng
        )

        self.internal_state: dict = {}
        self.last_t: Optional[float] = None
        self._last_position: Optional[np.ndarray] = None

        # Initialise the starting mode so its model sees a reset().
        initial = self.state_machine.current_mode
        if initial not in self.models:
            raise UnknownModeError(
                f"initial_mode {initial!r} has no registered model"
            )
        self.models[initial].reset(self.internal_state, self.rng, {})

    # ------------------------------------------------------------ constructors

    @classmethod
    def from_yaml(
        cls, path: PathLike, seed: Optional[int] = None
    ) -> "RTKGNSSSimulator":
        """Build a simulator from a YAML configuration file."""
        import yaml  # imported lazily to keep import cost low

        with open(path, "r", encoding="utf-8") as handle:
            cfg = yaml.safe_load(handle) or {}
        if not isinstance(cfg, Mapping):
            raise ConfigError(f"Config file {path} did not parse to a mapping")
        return cls(cfg, seed=seed)

    @classmethod
    def with_defaults(cls, seed: Optional[int] = None) -> "RTKGNSSSimulator":
        """Build a simulator from baked-in defaults (open-sky-ish)."""
        return cls(DEFAULT_CONFIG, seed=seed)

    # ----------------------------------------------------------------- build

    def _build_models(
        self, modes_cfg: Mapping[str, Any]
    ) -> dict[str, ErrorModel]:
        instances: dict[str, ErrorModel] = {}
        for mode_name, model_cls in DEFAULT_MODEL_CLASSES.items():
            params = modes_cfg.get(mode_name.lower()) or modes_cfg.get(mode_name) or {}
            if not isinstance(params, Mapping):
                raise ConfigError(
                    f"modes.{mode_name.lower()} must be a mapping, "
                    f"got {type(params).__name__}"
                )
            instances[mode_name] = model_cls(params)
        # Allow user to override / register additional modes via the
        # ``modes`` config that don't match a default class. We warn silently
        # by simply ignoring them (kept simple for v0.1).
        return instances

    # ------------------------------------------------------------------ step

    def step(self, truth: TruthState) -> GNSSMeasurement:
        """Advance one step and return a corrupted GNSS measurement."""
        if not isinstance(truth, TruthState):
            raise TypeError(
                f"step() expected TruthState, got {type(truth).__name__}"
            )

        if self.last_t is None:
            dt = self.default_dt
        else:
            dt = max(0.0, truth.t - self.last_t)
        self.last_t = truth.t

        intensity = float(self.scintillation.intensity(truth.t, truth.position))
        env_risk = 0.0  # environment map is v0.5; placeholder for the API.

        context = {
            "dt": dt,
            "scintillation_intensity": intensity,
            "environment_risk": env_risk,
            "transition_scaling": dict(self.scintillation.transition_scaling),
            "last_position": self._last_position,
        }

        prev_mode = self.state_machine.current_mode
        new_mode = self.state_machine.step(truth.t, dt, context)
        if new_mode not in self.models:
            raise UnknownModeError(
                f"State machine transitioned into mode {new_mode!r} "
                f"which has no registered model. Known modes: "
                f"{sorted(self.models)}"
            )
        if new_mode != prev_mode:
            self.models[new_mode].reset(self.internal_state, self.rng, context)

        measurement = self.models[new_mode].apply(
            truth, self.internal_state, self.rng, context
        )

        if measurement.is_valid and measurement.position is not None:
            self._last_position = measurement.position.copy()

        measurement.metadata.setdefault("scintillation_intensity", intensity)
        measurement.metadata.setdefault("environment_risk", env_risk)
        return measurement

    # ----------------------------------------------------------------- batch

    def run(
        self, trajectory: Iterable[TruthState]
    ) -> List[GNSSMeasurement]:
        """Run the simulator over a sequence of truth states."""
        return [self.step(t) for t in trajectory]

    # ------------------------------------------------------------------ misc

    @property
    def current_mode(self) -> str:
        return self.state_machine.current_mode

    @staticmethod
    def known_modes() -> Sequence[str]:
        return tuple(ALL_MODES)
