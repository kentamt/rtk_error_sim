# rtk_error_sim

Positioning-level RTK-GNSS fault simulator for autonomous systems.

> This package simulates RTK-GNSS **positioning-solution** errors.
> It does **not** simulate GNSS RF signals, raw satellite observations,
> or RTK ambiguity resolution.

It transforms a stream of ground-truth poses into a stream of corrupted
GNSS-like measurements that carry a *reported* status and covariance plus a
*hidden* simulator mode used for evaluation. The headline feature is **false
Fix**: the position is biased but the receiver reports a confident `FIX`
with a small covariance. Naive downstream code that only checks `status`
will overtrust it. That is the whole point.

See [`doc/rtk_gnss_positioning_fault_simulator_design.md`](doc/rtk_gnss_positioning_fault_simulator_design.md) for the full design spec.

---

## What it looks like

A 4-minute simulation using the `aggressive_fault_injection` preset:

![Race-circuit trajectory with fault modes overlaid](doc/figures/trajectory.png)

- Black: ground truth
- Blue: NORMAL_FIX (RTK Fix)
- **Red: FALSE_FIX** — reported `FIX` with σ_xy = 0.02 m while the actual
  position is biased by 0.5 – 4 m. The red curve sits *just outside* the
  truth line — exactly what a downstream integrity monitor should catch
- Orange FLOAT, purple DRIFT, magenta JUMP (cycle slip), gray OUTAGE
  (`hold_last` behaviour: position frozen, status still `FIX`)

Regenerate with `python examples/plot_results.py --save doc/figures/`.

---

## Install

```bash
pip install -e .          # core (numpy, PyYAML)
pip install -e .[plot]    # + matplotlib for visualisation utilities
pip install -e .[dev]     # + pytest, matplotlib
```

---

## 60-second taster

```python
import numpy as np
from rtk_error_sim import RTKGNSSSimulator, TruthState
from rtk_error_sim.metrics import horizontal_error, integrity_violation

sim = RTKGNSSSimulator.from_yaml("configs/aggressive_fault_injection.yaml", seed=17)

for i in range(50):
    truth = TruthState(
        t=i * 0.1,
        position=np.array([i * 0.5, 0.0, 0.0]),
        velocity=np.array([5.0, 0.0, 0.0]),
    )
    measurement = sim.step(truth)

    # What a downstream consumer sees
    print(measurement.status, measurement.position)

    # What an evaluation harness sees
    err = horizontal_error(truth, measurement)
    violation = integrity_violation(truth, measurement, k=3.0)
    print(f"  hidden mode={measurement.mode}  |err|={err}  3σ-violation={violation}")
```

A `FALSE_FIX` row looks like:

```
FIX [10.31 1.84 -0.02]
  hidden mode=FALSE_FIX  |err|=1.84  3σ-violation=True
```

— reported `FIX`, actual error past the 3σ envelope.

---

## CLI

```bash
rtk-error-sim run  --input truth.csv --config configs/mining_open_pit.yaml \
                   --output measurements.csv --seed 42 --summary

rtk-error-sim plot --truth truth.csv --measurements measurements.csv \
                   --output results/
```

Input CSV needs `t,x,y,z,vx,vy,vz`. Output CSV columns are documented in
`rtk_error_sim/io/csv_writer.py:HEADER`.

---

## Hidden mode vs reported status

Every `GNSSMeasurement` carries two views. `GNSSMeasurement.public_view()`
strips the hidden fields.

| Public (what the autonomous system sees) | Evaluation (hidden) |
|---|---|
| `position`, `covariance`, `status`, `is_valid`, quality indicators | `mode`, `metadata["hidden_bias"]`, `metadata["hidden_drift"]`, `metadata["scintillation_intensity"]` |

Mode → reported status mapping:

| Hidden mode | Reported status | Reported σ_xy | What it represents |
|---|---|---|---|
| `NORMAL_FIX`   | `FIX`            | small  | RTK Fix (the happy path) |
| `DEGRADED_FIX` | `FIX`            | medium | Fix with degraded accuracy |
| `FLOAT`        | `FLOAT`          | large  | Integer ambiguity not resolved — *honestly* reports degraded confidence |
| `FALSE_FIX`    | **`FIX`** (!)    | small  | Wrong integer ambiguity → biased position, confident report |
| `JUMP`         | `FIX` / `FLOAT`  | small  | Cycle slip → one-step position discontinuity |
| `DRIFT`        | `FIX` / `FLOAT`  | medium | Slowly varying bias (AR(1) random walk) |
| `OUTAGE`       | `NO_FIX` (drop), `INVALID`, or `FIX` (hold_last) | — | Dropped, marked invalid, or stale position re-published |

---

## Preset scenarios

| File | Profile |
|---|---|
| `configs/open_sky_rtk.yaml` | Mostly Normal Fix, rare Float, negligible False Fix |
| `configs/mining_open_pit.yaml` | Hold-last outages, occasional drift, Float near high walls |
| `configs/low_latitude_scintillation.yaml` | Bursty scintillation that hugely increases Float / Outage / False Fix |
| `configs/aggressive_fault_injection.yaml` | Stress test — frequent False Fix, large jumps, frequent outage |

YAML keys are documented inline in
[`rtk_error_sim/config/defaults.py`](rtk_error_sim/config/defaults.py); every
key falls back to a sensible default if you omit it. Three non-obvious
behaviours:

- `modes.<mode>.duration_range` forces a minimum hold in that mode — useful
  for events that have a characteristic duration (False Fix, Outage).
- `modes.jump.duration_range: [0.0, 0.0]` plus high outgoing rates makes
  JUMP a single-step event.
- A user-supplied `state_machine.transition_rate_per_sec.<from_mode>`
  *replaces* the default transitions for that mode wholesale; write
  `{normal_fix: {}}` to disable all outgoing transitions from `NORMAL_FIX`.

---

## API at a glance

```python
from rtk_error_sim import RTKGNSSSimulator, TruthState, GNSSMeasurement
from rtk_error_sim.io import read_truth_csv, write_measurements_csv
from rtk_error_sim.metrics import (
    horizontal_error, integrity_violation, mode_statistics,
)
```

| Entry point | Use it for |
|---|---|
| `RTKGNSSSimulator.from_yaml(path, seed=...)` | Build a simulator from a YAML preset |
| `sim.step(truth)` / `sim.run(trajectory)` | Advance one step / batch process |
| `integrity_violation(truth, meas, k=3.0)` | True iff actual error > k·reported σ |
| `mode_statistics(measurements)` | Event counts, per-mode time, mean / max event durations |

---

## Integration pattern: drive your localisation stack

```python
sim = RTKGNSSSimulator.from_yaml("configs/mining_open_pit.yaml", seed=42)

ekf = MyEKF()
for truth in truth_trajectory:        # from your simulator's ground truth
    gnss = sim.step(truth)
    if gnss.is_valid:
        ekf.update_gnss(
            position=gnss.position,
            covariance=gnss.covariance,
            status=gnss.status,        # so the EKF can downweight FLOAT
        )
    log(truth, gnss, ekf.predict_and_get_state())
```

For an integrity-monitor evaluation, use `measurement.mode` as ground truth
and `integrity_violation` as the per-sample label.

---

## Scope

v0.1 (today): NORMAL_FIX / DEGRADED_FIX / FLOAT / FALSE_FIX / JUMP / DRIFT /
OUTAGE, YAML config, deterministic seeds, bursty scintillation, CSV I/O,
CLI, matplotlib visualisation, single-agent.

Planned (see design doc): ROS 2 wrapper (v0.3), multi-agent + correlated
disturbances (v0.4), environment quality map + Multipath model (v0.5).

Not in scope: RF / signal-level simulation, raw satellite observations,
RTK ambiguity resolution.

---

## Development

```bash
pip install -e .[dev]
pytest -q                                  # 14 tests, ~0.2 s
python examples/plot_results.py            # opens matplotlib windows
python examples/plot_results.py --save doc/figures/   # save PNGs instead
```

Before non-trivial work, check `_memory/TOC.md` for architectural decisions
and lessons learned. Capture new findings via `/documentmemory`.

---

## Licence

MIT — see [`LICENSE`](LICENSE).
