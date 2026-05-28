"""YAML config loader."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping, Union

from ..core.exceptions import ConfigError


def load_yaml_config(path: Union[str, Path]) -> dict:
    """Load a YAML config file and return it as a dict.

    The dict is *not* merged with defaults — pass it to
    :class:`rtk_error_sim.RTKGNSSSimulator` or
    :func:`rtk_error_sim.config.merge_with_defaults` for merging.
    """
    import yaml  # lazy

    with open(path, "r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, Mapping):
        raise ConfigError(f"Config file {path} did not parse to a mapping")
    return dict(data)
