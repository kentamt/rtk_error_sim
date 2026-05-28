"""Baked-in default configuration and a deep-merge helper.

The default scenario is a benign open-sky RTK setting: mostly Normal Fix,
occasional Float, very rare Outage or False Fix. Override any keys in your
YAML file — they are merged on top of these defaults.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping


DEFAULT_CONFIG: dict = {
    "rate_hz": 10.0,
    "frame_id": "map",
    "random_seed": 0,
    "initial_mode": "NORMAL_FIX",
    "modes": {
        "normal_fix": {
            "sigma_xy": 0.02,
            "sigma_z": 0.05,
            "num_satellites": 14,
            "hdop": 0.7,
            "cn0_mean": 45.0,
            "correction_age": 1.0,
        },
        "degraded_fix": {
            "sigma_xy": 0.10,
            "sigma_z": 0.25,
            "num_satellites": 10,
            "hdop": 1.2,
            "cn0_mean": 38.0,
            "correction_age": 3.0,
        },
        "float": {
            "sigma_xy": 0.8,
            "sigma_z": 1.5,
            "num_satellites": 8,
            "hdop": 2.0,
            "cn0_mean": 35.0,
            "correction_age": 5.0,
        },
        "false_fix": {
            "reported_sigma_xy": 0.02,
            "reported_sigma_z": 0.05,
            "bias_magnitude_range": [0.3, 2.0],
            "z_bias_scale": 0.5,
            "duration_range": [3.0, 20.0],
            "num_satellites": 12,
            "hdop": 0.9,
            "cn0_mean": 42.0,
            "correction_age": 2.0,
        },
        "outage": {
            "behavior": "drop",
            "duration_range": [1.0, 8.0],
            "hold_sigma_xy": 0.05,
            "hold_sigma_z": 0.10,
        },
        "drift": {
            "rho": 0.99,
            "drift_noise_sigma": 0.01,
            "max_bias": 1.0,
            "z_drift_scale": 0.5,
            "sigma_xy": 0.10,
            "sigma_z": 0.25,
            "status": "FIX",
            "duration_range": [30.0, 120.0],
        },
        "jump": {
            "jump_magnitude_range": [0.1, 3.0],
            "z_jump_scale": 0.3,
            "sigma_xy": 0.05,
            "sigma_z": 0.10,
            "status": "FIX",
            "duration_range": [0.0, 0.0],  # one-step event
        },
    },
    "state_machine": {
        "transition_rate_per_sec": {
            "normal_fix": {
                "degraded_fix": 0.002,
                "float": 0.001,
                "outage": 0.0005,
                "jump": 0.0005,
            },
            "degraded_fix": {
                "normal_fix": 0.05,
                "float": 0.01,
            },
            "float": {
                "normal_fix": 0.10,
                "false_fix": 0.002,
                "outage": 0.01,
                "jump": 0.005,
            },
            "false_fix": {
                "normal_fix": 0.05,
                "float": 0.02,
            },
            "outage": {
                "float": 0.20,
            },
            "drift": {
                "normal_fix": 0.05,
                "float": 0.01,
            },
            "jump": {
                # one-step event: high rate so it leaves immediately
                "normal_fix": 50.0,
                "float": 5.0,
            },
        },
    },
    "scintillation": {
        "enabled": False,
        "profile": "bursty",
        "burst_duration_range": [20.0, 120.0],
        "burst_interval_range": [300.0, 900.0],
        "intensity_range": [0.5, 1.0],
        "transition_scaling": {
            "float": 10.0,
            "outage": 15.0,
            "false_fix": 5.0,
            "jump": 8.0,
        },
    },
}


def merge_with_defaults(user_cfg: Mapping[str, Any]) -> dict:
    """Deep-merge ``user_cfg`` on top of :data:`DEFAULT_CONFIG`.

    Mappings are merged recursively, with one important exception: under
    ``state_machine.transition_rate_per_sec``, a user-provided dict for a given
    ``from_mode`` *replaces* the default transitions for that mode wholesale.
    This lets you write ``transition_rate_per_sec: {normal_fix: {}}`` to disable
    all outgoing transitions from ``normal_fix`` without having to enumerate
    every default target with a zero rate. Other ``from_mode`` entries keep
    their defaults.

    Lists and scalars are replaced wholesale.
    """
    base = deepcopy(DEFAULT_CONFIG)
    merged = _deep_merge(base, dict(user_cfg))
    user_sm = user_cfg.get("state_machine") if user_cfg else None
    if isinstance(user_sm, Mapping):
        user_trans = user_sm.get("transition_rate_per_sec")
        if isinstance(user_trans, Mapping):
            merged_trans = merged["state_machine"]["transition_rate_per_sec"]
            for from_mode, targets in user_trans.items():
                merged_trans[from_mode] = deepcopy(targets)
    return merged


def _deep_merge(base: dict, overlay: Mapping[str, Any]) -> dict:
    for key, value in overlay.items():
        if (
            isinstance(value, Mapping)
            and key in base
            and isinstance(base[key], Mapping)
        ):
            _deep_merge(base[key], value)
        else:
            base[key] = deepcopy(value)
    return base
