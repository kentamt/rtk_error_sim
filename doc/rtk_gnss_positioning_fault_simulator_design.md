# RTK-GNSS Positioning Fault Simulator Design Document

## 1. Overview

This document describes the design of a Python-based simulation package for generating realistic RTK-GNSS positioning errors for autonomous systems. The package does not simulate GNSS RF signals or raw satellite observations. Instead, it operates at the **positioning-solution level**: given the ground-truth pose of a vehicle, it generates a corrupted GNSS-like position measurement with a reported covariance, a reported GNSS status, and an internal fault mode.

The package is intended for research and development of autonomous vehicles, mobile robots, fleet coordination systems, and localisation algorithms that must operate under degraded GNSS conditions.

The main design goal is to represent realistic RTK-GNSS error modes such as:

- Normal RTK Fix
- Degraded Fix
- Float solution
- False Fix
- Cycle slip / jump
- Drift
- Outage
- Multipath-like local bias
- Scintillation-induced intermittent degradation

A key feature is the explicit separation between:

1. **The true error mode known only to the simulator**
2. **The status and covariance reported to the autonomous system**

This is particularly important for false Fix cases, where the receiver may report a confident Fix solution even though the actual position has a significant bias.

---

## 2. Scope

### 2.1 In Scope

The package simulates GNSS positioning output at the level of:

- Position in a local Cartesian frame
- Reported covariance
- GNSS status flag
- Fault mode
- Optional quality indicators such as HDOP, number of satellites, C/N0, correction age, and cycle slip count

The package should support:

- Single-agent and future multi-agent simulations
- CSV input/output
- YAML-based configuration
- Deterministic random seeds for reproducible experiments
- ROS 2 integration via a wrapper package
- Scenario presets for open-sky, mining, urban, and scintillation-prone environments

### 2.2 Out of Scope

The package does not simulate:

- GNSS RF signals
- Satellite constellation geometry in detail
- Raw pseudorange or carrier-phase observations
- Receiver tracking loops
- RTK ambiguity resolution algorithms internally
- RINEX processing
- Real-time GNSS correction services

These may be added later as optional modules, but the core package focuses on positioning-level fault injection.

---

## 3. Intended Use Cases

### 3.1 Autonomous Vehicle Localisation Testing

The package can be used to test whether a localisation stack remains robust when GNSS measurements become unreliable.

Example questions:

- What happens when RTK Fix becomes Float?
- Can the system detect false Fix?
- Does the vehicle over-trust reported covariance?
- Does localisation remain stable during temporary GNSS outage?

### 3.2 Fleet Coordination under Position Uncertainty

The package can simulate vehicles whose reported positions are uncertain or biased. This is useful for studying V2V-based coordination, safety-zone expansion, and uncertainty-aware fleet management.

Example questions:

- How should a fleet manager handle a vehicle with unreliable GNSS?
- Can nearby vehicles reduce the possible location interval of a GNSS-degraded vehicle?
- How does false Fix affect collision avoidance or road closure decisions?

### 3.3 Mining and Open-Pit Applications

The package is designed to support environments such as open-pit mines, where RTK-GNSS is widely used but may degrade due to:

- Ionospheric scintillation
- Local multipath near high walls
- Antenna blockage
- Correction service degradation
- Large moving machinery

---

## 4. System Architecture

The package is organised around a simple pipeline:

```text
Ground-truth pose
      ↓
GNSS fault state machine
      ↓
Error model
      ↓
Corrupted GNSS measurement
      ↓
Localisation / planner / fleet manager
```

The simulator receives a ground-truth state:

```text
x_true(t), v_true(t)
```

and outputs a simulated GNSS measurement:

```text
x_gnss(t), covariance_reported(t), status_reported(t), mode_hidden(t)
```

The autonomous system normally receives only:

```text
x_gnss(t), covariance_reported(t), status_reported(t)
```

The hidden mode is used for evaluation and debugging.

---

## 5. Package Structure

A proposed package structure is:

```text
rtk_error_sim/
  core/
    types.py
    simulator.py
    state_machine.py
    random.py
    exceptions.py

  models/
    base.py
    normal_fix.py
    degraded_fix.py
    float_solution.py
    false_fix.py
    outage.py
    drift.py
    jump.py
    multipath.py

  profiles/
    base.py
    scintillation.py
    environment_map.py
    temporal_profiles.py

  config/
    schema.py
    loader.py
    defaults.py

  io/
    csv_reader.py
    csv_writer.py
    dataset.py

  metrics/
    error_metrics.py
    integrity_metrics.py
    mode_metrics.py

  visualization/
    plot_trajectory.py
    plot_error_timeseries.py
    plot_mode_timeline.py

  ros2/
    node.py
    converters.py

  examples/
    run_from_csv.py
    run_simple_simulation.py
    plot_results.py

  configs/
    open_sky_rtk.yaml
    mining_open_pit.yaml
    low_latitude_scintillation.yaml
    aggressive_fault_injection.yaml
```

The core package should remain independent of ROS, CARLA, Gazebo, or any other simulator. Integration with those tools should be handled through wrappers.

---

## 6. Core Data Types

### 6.1 TruthState

`TruthState` represents the ground-truth state of the vehicle.

```python
@dataclass
class TruthState:
    t: float
    position: np.ndarray
    velocity: np.ndarray
    orientation: Optional[np.ndarray] = None
    frame_id: str = "map"
```

Fields:

| Field | Type | Description |
|---|---|---|
| `t` | `float` | Timestamp in seconds |
| `position` | `np.ndarray` | Ground-truth position, shape `(3,)` |
| `velocity` | `np.ndarray` | Ground-truth velocity, shape `(3,)` |
| `orientation` | optional | Optional orientation representation |
| `frame_id` | `str` | Coordinate frame name |

The recommended default coordinate frame is a local Cartesian map frame:

```text
x [m], y [m], z [m]
```

Latitude and longitude conversion can be added as an optional utility later.

### 6.2 GNSSMeasurement

`GNSSMeasurement` represents the simulated GNSS output.

```python
@dataclass
class GNSSMeasurement:
    t: float
    position: Optional[np.ndarray]
    covariance: Optional[np.ndarray]
    status: str
    mode: str
    is_valid: bool
    frame_id: str
    metadata: dict
```

Fields:

| Field | Type | Description |
|---|---|---|
| `t` | `float` | Timestamp |
| `position` | `np.ndarray` or `None` | Simulated GNSS position |
| `covariance` | `np.ndarray` or `None` | Reported covariance |
| `status` | `str` | Reported receiver status |
| `mode` | `str` | Hidden simulator mode |
| `is_valid` | `bool` | Whether a valid measurement is published |
| `frame_id` | `str` | Coordinate frame |
| `metadata` | `dict` | Additional quality indicators |

Example reported statuses:

```text
FIX
FLOAT
NO_FIX
INVALID
```

Example hidden modes:

```text
NORMAL_FIX
DEGRADED_FIX
FLOAT
FALSE_FIX
JUMP
DRIFT
OUTAGE
MULTIPATH
```

---

## 7. Important Design Principle: Reported Status vs Hidden Mode

The simulator must distinguish between the status reported to the autonomous system and the actual underlying fault mode.

For example:

```text
Hidden mode:          FALSE_FIX
Reported status:      FIX
Reported covariance:  small
Actual error:         large
```

This distinction is essential because false Fix is dangerous precisely because it appears reliable to the downstream system.

The package should therefore expose two views:

### 7.1 Public Measurement View

Used by the autonomous system:

```text
position
covariance
status
timestamp
quality indicators
```

### 7.2 Evaluation View

Used by experiments:

```text
hidden mode
actual bias
true error
fault duration
scintillation intensity
```

The public view should not include hidden information unless explicitly requested for debugging.

---

## 8. GNSS Error Modes

### 8.1 Normal Fix

Represents a normal RTK Fix solution.

Measurement model:

```text
x_meas = x_true + ε
ε ~ N(0, Σ_fix)
```

Typical parameters:

```yaml
sigma_xy: 0.02
sigma_z: 0.05
status: FIX
```

Characteristics:

- Small random error
- Small reported covariance
- High confidence
- No major bias

### 8.2 Degraded Fix

Represents a Fix solution with degraded accuracy.

Measurement model:

```text
x_meas = x_true + ε
ε ~ N(0, Σ_degraded)
```

Typical parameters:

```yaml
sigma_xy: 0.10
sigma_z: 0.25
status: FIX
```

Characteristics:

- Still reports Fix
- Larger noise than normal Fix
- May occur near weak multipath or mild ionospheric disturbance

### 8.3 Float Solution

Represents a loss of integer ambiguity resolution.

Measurement model:

```text
x_meas = x_true + ε
ε ~ N(0, Σ_float)
```

Typical parameters:

```yaml
sigma_xy: 0.8
sigma_z: 1.5
status: FLOAT
```

Characteristics:

- Larger uncertainty
- Reported covariance is also large
- Less dangerous than false Fix because the system is aware of degraded confidence

### 8.4 False Fix

Represents a wrong integer ambiguity Fix.

Measurement model:

```text
x_meas = x_true + b_false + ε
ε ~ N(0, Σ_reported_fix)
```

The important property is:

```text
actual error is large
reported covariance is small
reported status is FIX
```

Typical parameters:

```yaml
reported_sigma_xy: 0.02
reported_sigma_z: 0.05
bias_magnitude_range: [0.3, 2.0]
duration_range: [3.0, 20.0]
status: FIX
```

Characteristics:

- Position trajectory may look smooth
- Offset may persist for several seconds
- Downstream systems may over-trust the measurement
- Useful for testing integrity monitoring

### 8.5 Cycle Slip / Jump

Represents sudden discontinuity due to loss of carrier-phase continuity.

Measurement model:

```text
x_meas(t+) = x_meas(t-) + Δb
```

Typical parameters:

```yaml
jump_magnitude_range: [0.1, 3.0]
jump_duration: 1
status: FIX or FLOAT
```

Characteristics:

- Sudden position jump
- May be transient or may lead to false Fix
- Useful for testing jump detection

### 8.6 Drift

Represents slowly varying bias.

Measurement model:

```text
b_t = ρ b_{t-1} + η_t
x_meas = x_true + b_t + ε
```

Typical parameters:

```yaml
rho: 0.99
drift_noise_sigma: 0.01
max_bias: 1.0
status: FIX or FLOAT
```

Characteristics:

- Slowly increasing or varying error
- Difficult to detect over short time windows
- Can represent correction degradation or ionospheric residuals

### 8.7 Outage

Represents GNSS measurement loss.

Supported outage behaviours:

```text
drop       : publish no measurement
invalid    : publish invalid status
hold_last  : keep publishing the last available position
```

Typical parameters:

```yaml
duration_range: [1.0, 10.0]
behavior: drop
status: NO_FIX
```

Characteristics:

- Measurement may disappear
- Timestamp may become stale
- Hold-last behaviour is especially dangerous for autonomous systems

### 8.8 Multipath

Represents local environment-dependent bias.

Measurement model:

```text
x_meas = x_true + b_multipath(x_true) + ε
```

Characteristics:

- Bias depends on location
- May repeat at the same location
- Useful for urban, mining-wall, loading-area, or dump-area scenarios

---

## 9. State Machine Design

The simulator uses a discrete mode state machine.

```text
NORMAL_FIX
  ↓
DEGRADED_FIX
  ↓
FLOAT
  ↓
FALSE_FIX
  ↓
NORMAL_FIX
```

Additional transitions may include:

```text
NORMAL_FIX → OUTAGE
FLOAT → OUTAGE
OUTAGE → FLOAT
FLOAT → NORMAL_FIX
NORMAL_FIX → JUMP
JUMP → NORMAL_FIX
```

The state machine is responsible for:

- Selecting the current GNSS mode
- Sampling fault durations
- Initialising mode-specific internal states
- Resetting internal states after mode transitions
- Applying external disturbance factors such as scintillation intensity

---

## 10. Transition Probability Model

The simplest transition model uses probabilities per second.

For a simulation step with duration `dt`, the transition probability can be converted as:

```text
p_step = 1 - exp(-λ dt)
```

where `λ` is the event rate per second.

Example YAML:

```yaml
state_machine:
  transition_rate_per_sec:
    normal_fix:
      degraded_fix: 0.002
      float: 0.001
      outage: 0.0005

    degraded_fix:
      normal_fix: 0.05
      float: 0.01

    float:
      normal_fix: 0.10
      false_fix: 0.005
      outage: 0.01

    false_fix:
      normal_fix: 0.05
      float: 0.02

    outage:
      float: 0.20
```

This design is reproducible, configurable, and easy to extend.

---

## 11. Scintillation Model

Ionospheric scintillation is represented as an external disturbance intensity:

```text
I(t) ∈ [0, 1]
```

It does not directly simulate signal propagation. Instead, it modifies the probability and severity of GNSS faults.

When `I(t)` is high:

- Float probability increases
- Outage probability increases
- Cycle slip probability increases
- False Fix probability increases
- Reported C/N0 decreases
- Cycle slip count increases

Example:

```text
p_float     = p_float_base     * (1 + α_float I)
p_outage    = p_outage_base    * (1 + α_outage I)
p_false_fix = p_false_fix_base * (1 + α_false_fix I)
```

Example YAML:

```yaml
scintillation:
  enabled: true
  profile: bursty
  burst_duration_range: [20.0, 120.0]
  burst_interval_range: [300.0, 900.0]
  intensity_range: [0.5, 1.0]

  transition_scaling:
    float: 10.0
    outage: 15.0
    false_fix: 5.0
    jump: 8.0
```

This provides a practical way to simulate scintillation-like positioning degradation without GNSS signal simulation.

---

## 12. Environmental Error Map

The package should optionally support spatially dependent GNSS quality.

An environment map returns:

```text
q(x, y, z) ∈ [0, 1]
```

where:

```text
0 = open sky
1 = severe degradation
```

This can represent:

- High-wall areas in mines
- Urban canyons
- Loading zones
- Dumping zones
- Tree-covered areas
- Tunnels or bridges

The total disturbance level can be computed as:

```text
risk = max(scintillation_intensity, environment_quality)
```

or

```text
risk = 1 - (1 - scintillation_intensity)(1 - environment_quality)
```

The risk value can then scale transition probabilities and measurement noise.

---

## 13. Multi-Agent Extension

The initial version can support a single vehicle. However, the architecture should allow future multi-agent simulation.

For multiple vehicles:

```text
x_meas_i(t) = x_true_i(t) + b_global(t) + b_i(t) + ε_i(t)
```

where:

| Term | Meaning |
|---|---|
| `b_global(t)` | Common disturbance affecting multiple vehicles |
| `b_i(t)` | Vehicle-specific bias |
| `ε_i(t)` | Vehicle-specific random noise |

This distinction is important because:

- Ionospheric effects may affect multiple vehicles over a wide area
- Multipath is usually local and vehicle-specific
- Antenna blockage may be vehicle-specific
- Correction service outage may be fleet-wide

This extension is useful for studying V2V cooperation and fleet-level safety management.

---

## 14. Configuration Design

All major parameters should be controlled by YAML files.

Example minimal configuration:

```yaml
rate_hz: 10
frame_id: map
random_seed: 42

modes:
  normal_fix:
    sigma_xy: 0.02
    sigma_z: 0.05

  float:
    sigma_xy: 0.8
    sigma_z: 1.5

  false_fix:
    reported_sigma_xy: 0.02
    reported_sigma_z: 0.05
    bias_magnitude_range: [0.3, 2.0]
    duration_range: [3.0, 20.0]

  outage:
    duration_range: [1.0, 8.0]
    behavior: drop

state_machine:
  transition_rate_per_sec:
    normal_fix:
      float: 0.001
    float:
      normal_fix: 0.10
      false_fix: 0.005
      outage: 0.01
    false_fix:
      normal_fix: 0.05
    outage:
      float: 0.20

scintillation:
  enabled: true
  profile: bursty
  intensity_range: [0.5, 1.0]
```

---

## 15. Public API

The package should provide a simple Python API.

Example:

```python
from rtk_error_sim import RTKGNSSSimulator, TruthState
import numpy as np

sim = RTKGNSSSimulator.from_yaml(
    "configs/mining_open_pit.yaml",
    seed=42,
)

truth = TruthState(
    t=0.0,
    position=np.array([10.0, 5.0, 0.0]),
    velocity=np.array([2.0, 0.0, 0.0]),
)

measurement = sim.step(truth)

print(measurement.position)
print(measurement.covariance)
print(measurement.status)
print(measurement.mode)
```

For batch processing:

```python
measurements = sim.run(truth_trajectory)
```

---

## 16. Command-Line Interface

A command-line interface should be provided for CSV-based workflows.

Example:

```bash
rtk-error-sim run \
  --input truth_trajectory.csv \
  --config configs/mining_open_pit.yaml \
  --output gnss_measurements.csv \
  --seed 42
```

Example plotting command:

```bash
rtk-error-sim plot \
  --truth truth_trajectory.csv \
  --measurements gnss_measurements.csv \
  --output results/
```

---

## 17. CSV Format

### 17.1 Input CSV

Required fields:

```text
t,x,y,z,vx,vy,vz
```

Example:

```csv
t,x,y,z,vx,vy,vz
0.0,0.0,0.0,0.0,2.0,0.0,0.0
0.1,0.2,0.0,0.0,2.0,0.0,0.0
```

### 17.2 Output CSV

Recommended fields:

```text
t,x_meas,y_meas,z_meas,status,mode,is_valid,
cov_xx,cov_yy,cov_zz,
error_x,error_y,error_z,error_norm,
scintillation_intensity,num_satellites,hdop,cn0_mean,cycle_slip_count
```

The hidden mode and true error fields should be optional and intended for evaluation only.

---

## 18. ROS 2 Integration

The core package should not depend on ROS 2. ROS 2 support should be provided through a wrapper node.

### 18.1 Subscribed Topics

Possible input topics:

```text
/ground_truth/pose
/ground_truth/odom
```

Message types:

```text
geometry_msgs/PoseStamped
nav_msgs/Odometry
```

### 18.2 Published Topics

Possible output topics:

```text
/gnss/pose_corrupted
/gnss/odom_corrupted
/gnss/status
```

Message types:

```text
geometry_msgs/PoseWithCovarianceStamped
nav_msgs/Odometry
diagnostic_msgs/DiagnosticArray
```

For GNSS-style output, optional support can be added for:

```text
sensor_msgs/NavSatFix
```

However, the first implementation should use local Cartesian coordinates to avoid unnecessary coordinate conversion complexity.

---

## 19. Metrics

The package should include evaluation metrics.

### 19.1 Position Error

```text
e(t) = ||x_meas(t) - x_true(t)||
```

Horizontal error:

```text
e_xy(t) = sqrt((x_meas - x_true)^2 + (y_meas - y_true)^2)
```

### 19.2 Integrity Risk

A key metric is whether the actual error exceeds the reported uncertainty bound.

Example:

```text
actual error > k * reported_sigma
```

This is especially important for false Fix cases.

### 19.3 Mode Statistics

Useful statistics:

- Time spent in each mode
- Number of false Fix events
- Average false Fix duration
- Number of outages
- Average outage duration
- Number of jumps
- Maximum position error
- Percentage of time with overconfident covariance

### 19.4 Detection Metrics

If a downstream system tries to detect GNSS faults:

- False Fix detection rate
- False alarm rate
- Detection delay
- Missed detection rate
- Time-to-recovery

---

## 20. Visualisation

The package should provide simple plotting utilities.

Recommended plots:

### 20.1 Trajectory Plot

Shows:

- Ground-truth trajectory
- Simulated GNSS trajectory
- Fault periods highlighted by colour

### 20.2 Error Time Series

Shows:

- Horizontal error over time
- Reported uncertainty bound
- GNSS status
- Hidden mode

### 20.3 Mode Timeline

Shows:

```text
NORMAL_FIX | FLOAT | FALSE_FIX | OUTAGE | ...
```

as a coloured timeline.

### 20.4 Reported Uncertainty vs Actual Error

This plot is essential for demonstrating false Fix and overconfident measurements.

---

## 21. Preset Scenarios

The package should include default scenario configurations.

### 21.1 Open-Sky RTK

```text
Mostly Normal Fix
Rare Float
Rare outage
Very low false Fix probability
```

### 21.2 Mining Open-Pit

```text
Normal Fix in open areas
Multipath near high walls
Possible correction degradation
Moderate outage probability
```

### 21.3 Low-Latitude Scintillation

```text
Bursty degradation
Frequent Float during scintillation periods
Increased outage and cycle slip probability
Possible false Fix
```

### 21.4 Aggressive Fault Injection

```text
Frequent false Fix
Frequent outage
Large jumps
Useful for stress testing
```

---

## 22. Development Roadmap

### v0.1: Minimal Core

Features:

- Local Cartesian coordinate input
- Normal Fix
- Float
- False Fix
- Outage
- YAML configuration
- Deterministic random seed
- CSV input/output
- Basic plotting

### v0.2: Fault-Rich Simulation

Features:

- Degraded Fix
- Drift
- Jump / cycle slip
- Scintillation intensity profile
- Reported covariance vs actual error metrics
- CLI tools

### v0.3: Autonomous Systems Integration

Features:

- ROS 2 wrapper
- `PoseWithCovarianceStamped` output
- `Odometry` output
- Example integration with simulator ground truth
- Real-time streaming mode

### v0.4: Multi-Agent Simulation

Features:

- Multiple vehicles
- Shared global disturbance
- Vehicle-specific local faults
- Correlated ionospheric disturbance
- Fleet-level metrics

### v0.5: Environment-Aware Simulation

Features:

- Spatial GNSS quality map
- Multipath zones
- High-wall mining scenario
- Scenario editor utilities

---

## 23. Example Internal Flow

At each time step:

```text
1. Receive TruthState
2. Compute dt
3. Compute external disturbance intensity
   - scintillation intensity
   - environment quality factor
4. Update GNSS state machine
5. Select error model for current mode
6. Generate corrupted position
7. Generate reported covariance
8. Generate reported status
9. Generate optional metadata
10. Return GNSSMeasurement
```

---

## 24. Example Pseudocode

```python
class RTKGNSSSimulator:
    def __init__(self, config, seed=0):
        self.config = config
        self.rng = np.random.default_rng(seed)
        self.state_machine = GNSSStateMachine(config.state_machine, self.rng)
        self.models = self._build_models(config)
        self.scintillation = self._build_scintillation_profile(config)
        self.environment = self._build_environment_model(config)
        self.internal_state = {}
        self.last_t = None

    def step(self, truth: TruthState) -> GNSSMeasurement:
        dt = self._compute_dt(truth.t)

        scintillation_intensity = self.scintillation.intensity(
            t=truth.t,
            position=truth.position,
        )

        environment_risk = self.environment.quality_factor(
            position=truth.position,
        )

        context = {
            "dt": dt,
            "scintillation_intensity": scintillation_intensity,
            "environment_risk": environment_risk,
        }

        mode = self.state_machine.step(
            t=truth.t,
            dt=dt,
            context=context,
        )

        model = self.models[mode]

        measurement = model.apply(
            truth=truth,
            internal_state=self.internal_state,
            rng=self.rng,
            context=context,
        )

        return measurement
```

---

## 25. Testing Strategy

### 25.1 Unit Tests

Test each error model independently:

- Normal Fix covariance is correct
- Float noise magnitude is reasonable
- False Fix bias persists during event
- Outage behaviour matches configuration
- Drift evolves smoothly
- Jump creates discontinuity

### 25.2 State Machine Tests

Test that:

- Transition probabilities behave as expected
- Fault duration is respected
- Internal states reset correctly
- Scintillation increases fault rate

### 25.3 Reproducibility Tests

With the same random seed:

```text
same input + same config + same seed = same output
```

### 25.4 Statistical Tests

Over long simulations:

- Mode frequencies should approximately match configured probabilities
- Noise distributions should match configured standard deviations
- Fault durations should follow configured ranges

---

## 26. Documentation Requirements

The package should include:

- README
- Installation instructions
- Quick-start example
- Configuration reference
- Explanation of each error mode
- Example plots
- ROS 2 integration guide
- Citation or academic usage note

The README should clearly state:

```text
This package simulates RTK-GNSS positioning-solution errors.
It does not simulate GNSS RF signals, satellite observations, or RTK ambiguity resolution.
```

---

## 27. Recommended Initial Implementation Order

1. Define core data types
2. Implement Normal Fix model
3. Implement Float model
4. Implement False Fix model
5. Implement Outage model
6. Implement simple state machine
7. Add YAML loader
8. Add CSV input/output
9. Add plotting utilities
10. Add CLI
11. Add scintillation profile
12. Add ROS 2 wrapper
13. Add multi-agent support

---

## 28. Key Design Decisions

### 28.1 Use Local Cartesian Coordinates First

The package should initially use local `x, y, z` coordinates in metres. This keeps the package simple and directly useful for robotics and autonomous driving simulations.

Latitude/longitude support can be added later.

### 28.2 Keep Core Independent of ROS

ROS 2 integration should be a wrapper, not part of the core. This makes the package easier to test, publish, and reuse.

### 28.3 Treat False Fix as Overconfident Bias

False Fix should not simply be large Gaussian noise. It should be modelled as a biased measurement with small reported covariance.

### 28.4 Separate Hidden Mode from Reported Status

The hidden mode is for evaluation. The reported status is what downstream autonomy receives.

### 28.5 Make Everything Configurable

Research experiments require reproducibility. All relevant parameters should be configurable through YAML.

---

## 29. Summary

The proposed package is a positioning-level RTK-GNSS fault simulator for autonomous systems. It converts ground-truth vehicle poses into corrupted GNSS-like measurements with realistic fault modes.

The most important feature is the ability to simulate cases where the reported GNSS status and covariance are misleading, especially false Fix. This allows researchers to test localisation, planning, and fleet coordination systems under realistic GNSS degradation scenarios without requiring real GNSS signals or raw satellite observations.

The initial implementation should focus on a simple, reproducible, single-agent simulator with Normal Fix, Float, False Fix, and Outage modes. Later versions can add scintillation profiles, spatial error maps, ROS 2 integration, and multi-agent correlated disturbances.
