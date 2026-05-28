---
id: v0_1_package_implementation
title: v0.1 Package Implementation Notes
type: implementation
date: 2026-05-28
status: done
components:
- core
- models
- profiles
- config
- io
- metrics
- visualization
tags:
- architecture
- rtk
- state-machine
- false-fix
- setup
summary: >
  Architecture and design choices for the v0.1 implementation of rtk_error_sim:
  hidden mode vs reported status separation, state-machine + duration-hold
  hybrid, scintillation-scaled transitions, and YAML config deep-merge with a
  per-from-mode override for state-machine transitions.
---

# v0.1 Package Implementation Notes

## Overview

Implemented the v0.1 scope of the RTK-GNSS positioning-level fault simulator
per `doc/rtk_gnss_positioning_fault_simulator_design.md` §22, plus the v0.2
items that fit naturally (Degraded Fix, Drift, Jump, Scintillation, CLI,
integrity metric). ROS 2 (v0.3), multi-agent (v0.4), and environment maps /
multipath (v0.5) are deferred.

## What was implemented

- `core/types.py` — `TruthState`, `GNSSMeasurement`, status/mode constants
- `core/state_machine.py` — `GNSSStateMachine` with per-second transition rates
  and optional minimum-duration holds per mode
- `core/simulator.py` — `RTKGNSSSimulator` (top-level entry point)
- `models/` — one module per hidden mode: NORMAL_FIX, DEGRADED_FIX, FLOAT,
  FALSE_FIX, OUTAGE (drop/invalid/hold_last), DRIFT, JUMP
- `profiles/scintillation.py` — No/Constant/Bursty profiles, with
  transition-scaling factors per target mode
- `config/{defaults,loader}.py` — baked-in defaults + YAML loader +
  `merge_with_defaults` deep-merge helper
- `io/{csv_reader,csv_writer}.py` — truth + measurement CSV format
- `metrics/error_metrics.py` — error vector / horizontal error / integrity
  violation / mode statistics (event counts and durations)
- `visualization/` — trajectory, error timeseries, mode timeline (matplotlib)
- `cli.py` — `rtk-error-sim run|plot`
- `configs/` — 4 preset YAMLs (open_sky_rtk, mining_open_pit,
  low_latitude_scintillation, aggressive_fault_injection)
- `examples/run_simple_simulation.py`, `examples/run_from_csv.py`
- `tests/test_smoke.py` — 14 tests covering import, reproducibility, noise
  scale, false-fix bias persistence, integrity flag, outage behaviours, CSV
  roundtrip, mode statistics
- `pyproject.toml`, `README.md`

## Architecture

### Hidden mode vs reported status

The simulator distinguishes two views of a single `GNSSMeasurement`:

- **Public view** (what a downstream autonomous system sees): `position`,
  `covariance`, `status`, `is_valid`, quality indicators
- **Evaluation view** (used by experiments / debugging): `mode` (hidden),
  `metadata["hidden_bias"]`, `metadata["hidden_drift"]`,
  `metadata["scintillation_intensity"]`, the true error

`GNSSMeasurement.public_view()` strips evaluation-only metadata fields. The
False Fix case is the headline reason for this split: reported `status=FIX`
and `sigma_xy=0.02m` while the actual error is multiple metres.

### State-machine + per-mode duration-hold hybrid

Pure Poisson transitions (`p_step = 1 - exp(-λ·dt)`) give unrealistic
distributions for events that have a characteristic duration in the real world
(False Fix, Outage, Drift, Jump). The hybrid: when entering a mode that has a
`duration_range` configured, the state machine samples a minimum duration and
forbids outgoing transitions until that duration elapses. After expiry, the
Poisson rates take over.

`JUMP` uses `duration_range: [0.0, 0.0]` together with very high outgoing
rates (e.g. `normal_fix: 50.0/s`) to behave as a single-step event.

### Internal state separation

The simulator owns a shared `internal_state: dict` that per-mode models read
and write. Examples: `false_fix_bias` (sampled on `reset`, persists for the
event), `drift_bias` (updated by AR(1) each step), `jump_offset`. When the
state machine transitions into a new mode, the simulator calls the new model's
`reset(internal_state, rng, context)` to give it a chance to seed per-event
state.

### Last-position handoff for hold_last outage

The simulator tracks the last valid position and passes it to every model
through `context["last_position"]`. Only `OutageModel`'s `hold_last` branch
uses it. This avoids coupling the model to the simulator's instance state.

## Implementation details

### Config deep-merge with a critical exception

`merge_with_defaults` deep-merges user YAML on top of `DEFAULT_CONFIG`. Deep
merge is intuitive for most things (override only the keys you care about), but
it backfires for `state_machine.transition_rate_per_sec.<from_mode>`: a user
writing `transition_rate_per_sec: {normal_fix: {}}` to *disable* outgoing
transitions would not actually disable them — the defaults would survive the
merge. Fix: special-case this single subtree to replace per-from-mode entries
wholesale. Other from-modes keep their defaults.

This was caught by a test that ran 2000 steps in a "stay in NORMAL_FIX"
config and saw the simulator transition out. The "stay forever" pattern is
also used in tests via `duration_range: [9999, 9999]` for modes that don't
have natural Poisson durations.

### Scintillation scales transition rates only

`BurstyScintillation` alternates between quiet (I=0) and burst intervals; the
intensity feeds into the state machine via `context["scintillation_intensity"]`
and `context["transition_scaling"]`. Adjusted rate per target:
`rate' = rate * (1 + alpha * max(I, env_risk))`. The simulator does *not* yet
modulate per-mode covariance with I — that is straightforward to add later
inside individual models if needed.

### Reproducibility

A single `np.random.default_rng(seed)` is owned by the simulator and passed to
the state machine, scintillation profile, and per-mode models. Seeded run
produces identical outputs (tested in `test_reproducibility_same_seed_same_output`).

## Verification

- `pytest -q` → 14 passed, 0 failed
- `python examples/run_simple_simulation.py` → 5 minute open-sky run, max
  horizontal error ~1.7 m during a brief float episode
- `rtk-error-sim run --config aggressive_fault_injection.yaml --summary`
  → emits per-mode time and False Fix event statistics
- `rtk-error-sim plot --truth ... --measurements ...` → writes
  `trajectory.png`, `error_timeseries.png`, `mode_timeline.png`
- Inspected a False Fix sample row directly: `status=FIX`, `cov_xx=4e-4`
  (σ_xy=0.02m), `|err|≈2.1m` — a ~100σ integrity violation, as designed.

## Lessons learned

### Deep merge is dangerous for transition tables

Deep-merging nested mappings is the right default for ergonomic configs, but
"empty dict means disable" only works if user values *replace* rather than
merge into defaults at the relevant level. Always special-case structures
where the *absence* of a key is meaningful. Bug surfaced as a flaky-looking
test that depended on which seed/length happened to trigger a transition.

### Rayleigh, not Gaussian, for 2D error magnitudes

For independent N(0, σ) noises on x and y, `|err_xy|` follows a Rayleigh
distribution with mean ≈ 1.2533·σ and std ≈ 0.6551·σ. A naive "std should be
about σ" assertion fails. Use the closed-form mean and std for bounds in
noise-scale tests.

### Pyright editor diagnostics lag behind file creation

While creating new package modules incrementally, Pyright reported "Import
could not be resolved" for files that *did* exist on disk. These are
editor-cache artifacts and resolve on next index. Runtime is the source of
truth — verify with `python -c "import ..."` and pytest, not the inline
warnings.

### One-step events via duration_range [0,0] + high exit rate

Modelling `JUMP` (cycle slip) as a one-step state is much simpler than a
special-case transient hook. With `duration_range: [0.0, 0.0]`, the state
machine allows an outgoing transition on the next step; with high outgoing
rates the transition fires immediately. The per-event jump offset is sampled
on `reset` and applied for that single step.

### Test patterns: "stay in mode forever"

Two patterns work for tests that want to lock the simulator into a single
mode:

1. Set `transition_rate_per_sec: {<mode>: {}}` (relies on the
   replace-not-merge fix above).
2. Set `duration_range: [9999.0, 9999.0]` so the duration hold never expires.

Pattern 2 is more robust because it does not depend on the deep-merge
behaviour and works even if a user later changes default rates.

## Related

- `doc/rtk_gnss_positioning_fault_simulator_design.md` — the design
  specification this implements
- `_memory/memory_system_setup.md` — institutional memory architecture
