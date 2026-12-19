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
`autoware.launch.xml`. A deployment replaces the sample (REC-PLT-001 asks
for isolated CPUs, which only the deployment can choose) in its own overlay.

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
  platform file, from `play_launch measure` (#24). The sample has none, so
  `play_launch check` reports each link `link-unsourced`.

A deployment that moves nodes to another host, or runs composables isolated
(REC-PLT-002), changes the class of the hops it moves and renames the
subscribers' `link:` to match.

## A deployment overlay

`play_launch check` takes one `--contracts` root. A deployment that changes
any file of this repo (its safety case, its platform file) keeps a copy of
this repo as its overlay, for example as a git branch or submodule, and edits
there. Contracts it adds for its own packages go in those packages. Values it
only tunes go in parameter files.

A deployment that needs a domain term rlm does not have (a grade, a
friction-limited deceleration, a different FTTI model) writes an rlx
extension in `rlm/` and names it in the safety case's `use:`, as
`rlm/vehicle.stop_ftti.rlx` does here.
