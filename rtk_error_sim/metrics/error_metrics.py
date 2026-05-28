"""Position-error and integrity metrics."""

from __future__ import annotations

from collections import Counter
from typing import Any, Dict, Iterable, List, Optional

import numpy as np

from ..core.types import GNSSMeasurement, TruthState


def error_vector(truth: TruthState, meas: GNSSMeasurement) -> Optional[np.ndarray]:
    """Return ``meas.position - truth.position``, or ``None`` if no measurement."""
    if not meas.is_valid or meas.position is None:
        return None
    return meas.position - truth.position


def norm_error(truth: TruthState, meas: GNSSMeasurement) -> Optional[float]:
    """3D position error magnitude in metres."""
    err = error_vector(truth, meas)
    if err is None:
        return None
    return float(np.linalg.norm(err))


def horizontal_error(truth: TruthState, meas: GNSSMeasurement) -> Optional[float]:
    """Horizontal (xy-plane) position error magnitude in metres."""
    err = error_vector(truth, meas)
    if err is None:
        return None
    return float(np.linalg.norm(err[:2]))


def integrity_violation(
    truth: TruthState, meas: GNSSMeasurement, k: float = 3.0
) -> Optional[bool]:
    """True if the *actual* horizontal error exceeds ``k * reported sigma_xy``.

    Returns ``None`` if no measurement / no covariance is available.
    """
    if not meas.is_valid or meas.position is None or meas.covariance is None:
        return None
    actual = horizontal_error(truth, meas)
    if actual is None:
        return None
    # average xy variance, take sqrt for a representative horizontal sigma
    sigma_xy = float(np.sqrt(0.5 * (meas.covariance[0, 0] + meas.covariance[1, 1])))
    return actual > k * sigma_xy


def mode_statistics(
    measurements: Iterable[GNSSMeasurement],
    dt: float = 0.1,
) -> Dict[str, dict]:
    """Compute time-in-mode, false-fix counts, outage durations, etc.

    ``dt`` is the assumed sampling interval used to convert step counts to
    seconds. If the measurements have varying ``t`` you can pass the average dt
    or just leave the default — the per-mode *step counts* are still accurate.
    """
    measurements = list(measurements)
    if not measurements:
        return {"mode_steps": {}, "mode_seconds": {}, "events": {}}

    # Per-step mode tallies
    mode_counts: Counter[str] = Counter(m.mode for m in measurements)

    # Walk the timeline to identify event boundaries.
    events: Dict[str, List[float]] = {}
    current_mode = measurements[0].mode
    current_start = measurements[0].t
    for m in measurements[1:]:
        if m.mode != current_mode:
            events.setdefault(current_mode, []).append(m.t - current_start)
            current_mode = m.mode
            current_start = m.t
    events.setdefault(current_mode, []).append(
        measurements[-1].t - current_start
    )

    # Use real elapsed time where possible.
    if len(measurements) >= 2:
        observed_dt = (measurements[-1].t - measurements[0].t) / max(
            1, len(measurements) - 1
        )
        if observed_dt > 0.0:
            dt = observed_dt

    summary: Dict[str, Any] = {
        "mode_steps": dict(mode_counts),
        "mode_seconds": {k: v * dt for k, v in mode_counts.items()},
        "events": {
            k: {
                "count": len(v),
                "total_seconds": float(sum(v)),
                "mean_seconds": float(np.mean(v)) if v else 0.0,
                "max_seconds": float(max(v)) if v else 0.0,
            }
            for k, v in events.items()
        },
        "total_steps": len(measurements),
        "dt": dt,
    }
    return summary
