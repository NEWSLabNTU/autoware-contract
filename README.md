# Autoware Contracts

Deployable real-time contracts for [Autoware](https://github.com/autowarefoundation/autoware)
**2.1.0**: what every launch scope communicates, at what quality, what each
route must achieve in time, and what the system owes when that quality is
lost.

The contracts are written in the
[ros-launch-manifest](https://github.com/NEWSLabNTU/ros-launch-manifest) (rlm)
grammar, **v0.3.48**, and are runtime-agnostic. They state no vehicle speed:
FTTIs and stop settles are derived from the deployment's own parameters
([docs/odd.md](docs/odd.md)), and the vehicle interface, sensor kit, map and
platform plug in per deployment ([docs/deployment.md](docs/deployment.md)). Two realizers consume them:

| realizer | target | what it does with a contract |
|---|---|---|
| [play_launch](https://github.com/NEWSLabNTU/play_launch) | Linux | `check` (static verdict), `launch --enforce-rules` (runtime monitors), scheduling (`SCHED_FIFO`/`SCHED_DEADLINE` per thread), `measure` |
| [nano-ros](https://github.com/NEWSLabNTU/nano-ros) | RTOS (Zephyr, FreeRTOS, NuttX, ThreadX) | real-time compiler: response-time analysis, monitors and kernel tables for an image |

## Where every requirement comes from

Every value in a contract is tagged with its class (see
[docs/provenance.md](docs/provenance.md)):

- **`[AWF-…]` — documented by Autoware.** Source, parameter files, launch
  files, the Autoware documentation or an AWF discussion states it. Carries a
  citation pinned to the 2.1.0 release ([docs/sources.md](docs/sources.md)).
- **`[GAP-…]` — missing from AWF, added by us.** Needed for a sound
  real-time design on a real vehicle; carries the reason.
- **`[REC-…]` — recommended.** Carries the reason.

Each ID has an entry in the register under
[docs/requirements/](docs/requirements/). `just lint` fails on an untagged
value or an unregistered tag.

**Auditing a requirement:** start at [docs/trace/README.md](docs/trace/README.md).
It links every register entry to its upstream source line (a permalink into
the pinned release) or its reason, and to every contract line that implements
it, and every contract line back to its requirement; status.md there maps the
latest check runs to requirement IDs. `just trace` regenerates it (`just lint`
fails when it is stale), `just trace-status` reruns the checks for the status
page.

## Layout

Three files per launch file, found by play_launch's overlay lookup
(`--contracts .`):

```
<package>/launch/<stem>.contract.yaml        portable contract (all targets)
<package>/launch/<stem>.system.<target>.yaml platform file: priorities, CPUs,
                                             realization, measured facts
```

`<stem>` is the launch file name without `.launch.xml` / `.launch.py`,
sub-directories flattened (`command_gate/command_gate.launch.xml` →
`autoware_control_launch/launch/command_gate.contract.yaml`). Scopes without
entities need no file.

`rlm/` holds the rlx extensions the contracts `use:` (`vehicle.braking`, a
copy of rlm's, and `vehicle.stop_ftti`, ours); each contract directory that
uses one links `rlm -> ../../rlm`, where the checker looks.

## Targets

- **Primary:** `autoware_launch/autoware.launch.xml` with `sample_vehicle` /
  `sample_sensor_kit` (180 nodes) — the real-vehicle tree.
- **Also checked:** the other entry files of `autoware_launch`, reusing the
  same leaf contracts: `planning_simulator.launch.xml`,
  `e2e_simulator.launch.xml` (AWSIM as the plant, rough traffic light path) and
  `logging_simulator.launch.xml` (replay; the control-mode request is served
  outside Autoware, #132).
- **CARLA has no entry file.** autoware_launch 2.1.0 ships no CARLA entry: CARLA
  is the `simulator_type:=carla` mode of `e2e_simulator.launch.xml`
  (autoware_launch@0.53.0:autoware_launch/launch/e2e_simulator.launch.xml:L9,
  L47-L48), run with `sensor_model:=carla_sensor_kit`. The stem's
  `e2e_simulator.contract.yaml` declares the AWSIM default, where the plant is
  outside the tree; in the CARLA mode the bridge, a raw vehicle command converter,
  relays and image republishers run inside it
  (`autoware_carla_interface.contract.yaml`, `carla_sensor_kit_launch`), and
  `just check-carla` checks that mode (#137).
- **Whole-image traffic light recognition** is a launch argument no entry file
  passes (`traffic_light_recognition/high_accuracy_detection_type:=whole_image_detection`,
  AWF-PER-022); `just check-tl-whole-image` checks `autoware.launch.xml` with it.

```bash
just lint         # provenance, trace report current
just trace        # regenerate docs/trace/ (requirement <-> source <-> contract)
just trace-status # run every check below and map its diagnostics to requirements
just check        # autoware.launch.xml
just check-psim   # planning_simulator.launch.xml
just check-e2e    # e2e_simulator.launch.xml
just check-logsim # logging_simulator.launch.xml
just check-tl-whole-image # autoware.launch.xml, whole-image traffic lights
just check-carla  # e2e_simulator.launch.xml simulator_type:=carla
just explain      # derived scheduling plan
```

## Status

One branch per Autoware release: `autoware-2.1.0` (this set) and
`autoware-1.5.0` (the earlier set, rlm v0.1.9 grammar); its design notes
are under [docs/archive/1.5.0/](docs/archive/1.5.0/). See
[docs/roadmap.md](docs/roadmap.md).

## License

Apache-2.0
