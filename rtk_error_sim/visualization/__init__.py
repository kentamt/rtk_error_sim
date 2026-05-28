"""Plotting helpers (require matplotlib, install via ``pip install rtk_error_sim[plot]``)."""

from .plot_trajectory import plot_trajectory
from .plot_error_timeseries import plot_error_timeseries
from .plot_mode_timeline import plot_mode_timeline

__all__ = ["plot_trajectory", "plot_error_timeseries", "plot_mode_timeline"]
