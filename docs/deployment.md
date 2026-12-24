# Deploying the contracts on a vehicle

`autoware.launch.xml` is Autoware's general entry point. A real deployment
brings its own vehicle interface, sensor kit, map and parameters; this repo's
contracts are written so each of those plugs in without editing them. This page
says where each part goes.

## Layers

| layer | who writes it | where it lives | what it states |
|---|---|---|---|
| Autoware contracts | this repo | overlay `--contracts <this repo>` | the requirements on Autoware's own nodes, with AWF/GAP/REC provenance |
| Operating domain | the deployment's parameter files | its `autoware_launch` config, launch arguments | speed, stop profile, margins; read by the contracts (docs/odd.md) |
| Vehicle interface | the vehicle integrator | provider sidecar in `<vehicle_model>_launch` | the drive-by-wire node, its publish rates and its own safe state |
| Sensor kit | the sensor-kit integrator | provider sidecar in `<sensor_model>_launch` | driver nodes, rates, QoS |
| Map | the map provider | `map_path:=` | no contract; map servers are Autoware's |
| Platform | the deployment | `autoware_launch/launch/<stem>.system.<target>.yaml` | priorities, CPU isolation, reservations, realization mechanisms, measured per-hop transport (`measured.links`) |
| Safety case | the deployment | a copy of `tier4_system_launch/launch/system.contract.yaml` in its overlay | integrity from its own HARA, extra hazards |

## Operating domain: parameters, not contracts

Every speed-dependent requirement reads the deployment's parameters (docs/odd.md).
Raise `max_vel` in the planning parameters and `play_launch check` derives
the new FTTIs and stop settles and checks the reaction routes against them.
Nothing in this repo changes.

## Vehicle interface and sensor kit: provider sidecars

`tier4_vehicle_launch` includes `$(var vehicle_model)_launch/launch/vehicle_interface.launch.xml`,
and the sensing launch includes `$(var sensor_model)_launch`. The contracts
here for `sample_vehicle_launch` and `sample_sensor_kit_launch` describe
Autoware's samples and serve as templates.

A vehicle package ships its contract beside its launch file
(`share/<vehicle_model>_launch/launch/vehicle_interface.contract.yaml`), which
`play_launch` finds through the provider channel. Because this repo has no
contract for that package, nothing in the overlay shadows it.

The requirements Autoware places on the vehicle are written on Autoware's
side, so any vehicle contract is checked against them:

- status rates, bursts and ages: on the Autoware subscribers that read them
  (vehicle_velocity_converter, controller, gate, component_state_monitor);
  see GAP-VEH-002/003/006;
- the command stream the vehicle must supervise: `/control/command/control_cmd`
  with `on_silence` (GAP-VEH-001). The template states it as the external
  side; a real vehicle contract states its own subscriber with a
  `fault_reaction` that meets it.

## Platform file

Platform files are found per launch stem: `autoware.system.posix.yaml` for
`autoware.launch.xml`. The platform files here are chosen for this repo's
reference host (docs/requirements/platform.md, "Reference host"): CPUs 72-75
isolated for the command path and the MRM chain (REC-PLT-001), no
reservations (REC-PLT-003), and the facts measured on it. A deployment
replaces them with its own vehicle computer's in its own overlay, and boots
that computer with the isolation it states (the platform file only states it).

## Per-hop transport

A hop's transport is the deployment's, stated per hop class (GAP-PLT-004):
`same_process`, `same_host` and `cross_host`, one rlm link each. Every
subscriber that states `max_outage` names the link of its class, and its
`max_latency` is at least that link's bound. Two places carry the numbers:

- the design bound, the launch argument `hop_<class>` in ms (no default),
  which every contract's `links.<class>.max_transport` reads as
  `$(var hop_<class>) ms`. A deployment passes its own values on the
  command line (`AUTOWARE_DEPLOYMENT_ARGS` for `just check`); the sample
  passes `hop_same_process:=10 hop_same_host:=10`, with no source;
- the measurement, `measured.links.<class>: { max, n, run }`, in the
  platform file, from `play_launch measure` (#24). The platform files carry
  same_host from run M1 on the reference host (docs/requirements/platform.md,
  "Measurements"), 411.6 ms against the sample's 10 ms, so `play_launch check`
  reports each same_host link `link-measured-exceeds`; same_process was not
  crossed in that run and stays `link-unsourced`.

Every value that holds a hop is written over the same argument, so no
contract carries the sample's 10 ms: a subscriber's `max_latency` is
`$(var hop_<class>) ms`, an outage written as an age bound X is
`X - $(var hop_<class>) ms`, a publish age that crosses hops adds them
(the kinematic state's `11ms + $(var hop_same_host) ms`), and a chain budget adds
the hops of its route that name a link (`290ms + 3 * $(var hop_same_host) ms`, #131).

A deployment that moves nodes to another host, or runs composables isolated
(REC-PLT-002), changes the class of the hops it moves and renames the
subscribers' `link:` to match.

## Take jitter of polled inputs

A polled input is taken at nominal instants t_k = t_0 + k·P, P the period of
the node that reads it. The take jitter J is the latest a take may start
after its nominal instant, J = max_k (start_k − t_k): two takes are then at
most P + J apart, so a polled input's outage bound is P + J (GAP-PLT-009,
ruling of 2026-12-24 on #161). For a timer reader J is the timer's release
jitter; for a reader triggered by an input that arrives once per cycle (the
planners after behavior_path_planner) it is that input's arrival jitter.
Autoware documents no bound on either: lateness depends on the host, its
scheduling and its load, which the deployment chooses. Two places carry it,
as for the hops:

- the design bound, the launch argument `take_jitter` in ms (no default),
  which the planners' and mrm_handler's polled odometry, acceleration and
  emergency-stop status read as `1 s / <rate> + $(var take_jitter) ms`.
  The sample passes `take_jitter:=10`, with no source;
- the measurement, `measured.timers.<node>/<path>: { jitter, n, run }`, in
  the platform file, from `play_launch measure`. It is today each timer's
  largest gap between publishes less its period, which adds the callback's
  run-time spread and so overstates J. planning_simulator's platform file
  carries run M1's; on that host it reached hundreds of milliseconds, far
  over the sample's 10 ms.

## Sensor-kit facts read by nodes without the driver

Some sensor-kit facts are needed by nodes that also run in trees without the
sensor's driver, or for sensors no driver in the tree publishes. They are
launch arguments with no default, passed with the hop bounds
(`AUTOWARE_DEPLOYMENT_ARGS` for `just check`):

| argument | unit | what it states | read by | sample |
|---|---|---|---|---|
| `lidar_scan_period` | ms | the period of the kit's LiDAR scans, 60 s / rotation_speed (docs/odd.md) | the planners', AEB's and the tracker's publish ages and silences of the cloud-derived inputs (GAP-PER-003, GAP-PER-005, GAP-PLN-014, GAP-CTL-015); checked against each LiDAR driver's rotation where a driver runs (GAP-SEN-005) | `100` (600 rpm) |
| `camera_source_latency` | ms | a traffic light camera's exposure-to-publication time, the `external.source_latency` of its image and camera_info topics (rlm v0.3.56) | the decompressor's publish age (GAP-SEN-012) | unset (no camera) |

Set `camera_source_latency` when the deployment has traffic-light cameras: it
is the cameras' measured or datasheet exposure-to-publication time. Unset, the
check reports `publish-age-unbounded` at the decompressor (rlm v0.3.57: an
unset configuration in an `external.source_latency` makes the value unknown,
not `var-unset`). The sample kit runs no camera (AWF-SEN-017) and leaves it
unset, so the sample's traffic light decompressors report it.

`lidar_scan_period` must equal the period of the LiDARs the kit runs. Where a
driver runs (the real-vehicle tree), the first subscriber of each Velodyne
driver's cloud (the self crop box) states `min_rate` and `max_rate` both as
`1 / lidar_scan_period`, and the driver's scan timer derives the cloud's rate
from its `rotation_speed` (AWF-SEN-008): a period longer than the rotation is
`rate-hierarchy` (the cloud is faster than the subscriber's `max_rate`), a
shorter one `derived-rate-hierarchy` (slower than its `min_rate`), each
naming the LiDAR's `pointcloud_raw_ex` (GAP-SEN-005). The
IMU and the vehicle reports have no such argument: no register entry or AWF
document gives their source latency (GAP-SEN-002, GAP-VEH-003), so no
publish age is required of them.

The sample passes `lidar_scan_period:=100`.

## A deployment overlay

`--contracts` may be given more than once (play_launch ≥ 36e05ada, #36). The
roots are searched in the order given, and the first that has a contract or
platform file for a launch file supplies it, whole; files are never merged.
A deployment that changes a file of this repo (its safety case, its platform
file) keeps only the files it changes, laid out as here
(`<pkg>/launch/<stem>.contract.yaml`, `<pkg>/launch/<stem>.system.<target>.yaml`),
and passes its root first:

```
play_launch check --contracts my-vehicle-contracts --contracts autoware-contract \
    autoware_launch autoware.launch.xml ...
```

A replaced contract resolves the extensions its `use:` names from the `rlm/`
beside it, so a replaced safety case carries the `rlm/` directory it uses.
Contracts it adds for its own packages go in those packages. Values it only
tunes go in parameter files.

A deployment that needs a domain term rlm does not have (a grade, a
friction-limited deceleration, a different FTTI model) writes an rlx
extension in `rlm/` and names it in the safety case's `use:`, as
`rlm/vehicle.stop_ftti.rlx` does here.
