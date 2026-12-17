# Upstream Issues

**Frozen 2026-12-17.** The open rows below moved to GitHub issues: T11–T13,
T15–T19, T22, T23 are #28–#37 (C-upstream); A1–A8 are #38–#45 (C-finding).
The rows stay as history; new items are filed as issues.

Issues found while writing these contracts, in the tools (rlm, play_launch,
nano-ros) and in Autoware itself. Autoware defects found per subsystem are also
listed at the end of each register file under docs/requirements/.

## Tools

| # | project | issue | status |
|---|---|---|---|
| T1 | play_launch | reaction walk followed every output of a reacting path (status topics) and charged the wrong settle; MRM route read 727 ms instead of 180 ms | fixed, play_launch #0115 (39a6e892); downstream-watchdog half is documented rlm semantics |
| T2 | play_launch, rlm | chain routes started/ended at whole nodes, so a sampled cache read by an event path was charged an unrelated timer (odometry→command 200 ms instead of ~40 ms) | fixed in play_launch #0116; rlm derive counterpart in progress (v0.3.45) |
| T3 | rlm, play_launch | `services.<s>: { external: server }` dropped by rlm's condition cleanup, so clients reported 0 servers | worked around in play_launch #0119; rlm root fix in progress (v0.3.45) |
| T4 | play_launch | `/diagnostics` counted as data flow for criticality | intended (#0120); rlm design entry for a "not data flow" marker in progress |
| T5 | play_launch | mode in a parent scope invisible to `cli.on_timeout.enters` | fixed, #0117 |
| T6 | play_launch | `$(param)` evaluated on a node dropped by `if:`/`unless:` | fixed, #0118 |
| T7 | play_launch | `sync-budget` on fire-on-every-arrival fusion (gyro_odometer) | intended (#0121): such a node writes no `sync:`; contract changed |
| T8 | rlm | a fault reaction could not be a timer path (watchdogs in gate and mrm_handler) | implemented, rlm v0.3.44 (K34, design issue 60); play_launch consumer in progress |
| T9 | rlm | count / frequency expression refused ("needs a unit") | fixed, rlm v0.3.44 |
| T10 | rlm | `sync.max_interval: $(param x) s` reported missing | fixed, rlm v0.3.44 |
| T11 | rlm | no `if:`/`unless:` on endpoints | open design issue 61 |
| T12 | rlm | one contract cannot describe a launch file included N times (topic_state_monitor ×14) | open design issue 62; absolute keys in the parent contract meanwhile |
| T13 | rlm | external sides cannot carry requirements (vehicle stamp bound, response time) | open design issue 63; kept in the vehicle register |
| T14 | rlm | detection mechanism only in the platform file | by design (issue 64); `autoware.system.posix.yaml` states it |
| T15 | rlm, play_launch | a timer path is assumed to read every sampled input of its node; the gate's heartbeat timer gives `/localization/kinematic_state` a false 200 ms route to `control_cmd` (3 spurious warnings on `odometry_to_command`) | open: needs rlm design issue 65 (path-level `reads:`) |
| T16 | play_launch | reaction walk follows every output of the reaction path (status, gear) into other nodes' timers; forced `mrm_handler` to be split into `decide` + `publish` | open (remainder of T1) |
| T17 | play_launch | `chain-latency` never judges `system.gate_heartbeat_stop` in the full tree although a minimal repro is judged | open, cause unknown |
| T18 | rlm | `args.<n>.default` accepted silently although not in the grammar | open (noted in play_launch #0122) |
| T19 | nano-ros | does not consume rlm v0.3.44 K34 (timer-path reaction cost) | PR pending |
| T20 | rlm (rlx) | `rlx prove` ignores `--timeout-ms` and hangs on a non-linear worst-case claim (vehicle.stop_ftti "decreasing in nominal_decel, nominal_jerk"); the claim was dropped from the extension | fixed in rlm v0.3.46 (c0c59b1): each claim proved in a child process killed past its timeout, reported worst-case-unknown |
| T21 | rlm | a safe state's `settle: { duration: <expression> }` is refused at parse ("required") although the format reference lets a braces `duration` read a value; blocked command_gate's derived settle (GAP-CTL-012) | fixed in rlm v0.3.46 (c0c59b1), play_launch d88ca5d8 |
| T23 | rlm v0.3.48 | vocabulary change (nano-ros #6880): subscriber `max_age` retired for `max_latency` + `max_outage` (+ `availability`), `drop` retired, `lossless`/`depends_on` on topics. Our contracts have 29 `max_age`, 0 `drop`, no `links`, so every `max_age` migrates to `max_outage` with an unbudgeted-latency warning; each needs a real `max_latency` and `max_outage` from its register entry | waiting for the v0.3.48 tag, then `play_launch migrate` and review |
| T22 | play_launch | one `--contracts` root only; a deployment that changes one file of this repo must carry a copy of the whole overlay (docs/deployment.md) | open, design question |

## Autoware

Each register under [requirements/](requirements/) ends with an
"Upstream defects found" section carrying the citations. The ones that change
what the contract can promise:

| # | component | defect | consequence for the contract |
|---|---|---|---|
| A1 | diagnostic graph / topic monitors | a silent monitored stream reaches MRM only after ~1.2 s (1.0 s monitor timeout + ticks) | `fault_diagnosed` misses the derived 3.7 s FTTI by ~0.5 s at 4.17 m/s (GAP-SYS-006, REC-SYS-002) |
| A2 | mrm_emergency_stop_operator | when idle it republishes the last nominal control command; a dead operator can leave the gate forwarding it | GAP-SYS-015, GAP-SYS-017 |
| A3 | mrm_handler, controller, gate | polled inputs (odometry, steering, operator status) never checked for age | GAP-SYS-016, GAP-CTL-004, GAP-CTL-006 |
| A4 | vehicle_cmd_gate | `control_cmd` published transient_local against the volatile interface spec | AWF-SYS-006 (documented by AWF) |
| A5 | lane_departure_checker | pose timeout computed as `stamp - now`; never fires | control register |
| A6 | autonomous_emergency_braking | reports OK when an input is missing | GAP-CTL-015 |
| A7 | ndt / pose_initializer | blocking service calls with no overall timeout | GAP-LOC-008 |
| A8 | ekf_localizer | `tf_rate` documented, never used | localization register |
