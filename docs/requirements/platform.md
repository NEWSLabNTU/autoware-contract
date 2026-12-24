# Platform requirements

Entries for `autoware_launch/launch/autoware.system.posix.yaml`: how the
contracts are realized on a Linux vehicle computer; and for
`autoware_launch/launch/autoware.system.zephyr.yaml`: how the MRM nodes are
realized on an RTOS safety island (GAP-PLT-006 to GAP-PLT-008). Autoware documents none of
this for production (it documents CPU isolation only for measurement, and
proposes RT executors only in discussions), so every entry is class 2 or 3.

## Class 2 — missing from AWF

### GAP-PLT-001 — priorities derived from the event chains
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/autoware.system.posix.yaml — priority_assignment
- **Statement:** Real-time priorities are derived by the `chain_aware` mapper from the contracts' event chains and path triggers; hand pins only where the derivation is overruled with a register entry.
- **Reason:** Autoware runs every node at SCHED_OTHER by default; under load the 30 ms controller and the MRM chain compete with perception and planning on equal terms. The only AWF material is a proposal (https://github.com/orgs/autowarefoundation/discussions/6813, CallbackIsolatedExecutor + SCHED_FIFO with MRM and vehicle-command callbacks on top). Deriving from the chains keeps the priorities consistent with the stated budgets instead of a second hand-maintained table.
- **Status:** adopted
- **Autoware 2.1.0 meets it:** n/a (deployment choice) (stock sets no scheduling policy; the callback-isolated container is used only for planning with use_agnocast=1)

### GAP-PLT-002 — RT priority band 10..45
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/autoware.system.posix.yaml — resources.rt_priority_band
- **Statement:** Autoware threads get SCHED_FIFO priorities in [10, 45].
- **Reason:** On PREEMPT_RT, hardware interrupts run as SCHED_FIFO threads at priority 50 by default; DDS traffic (Ethernet) and vehicle status (CAN) arrive through them, so an application band above 50 can starve the inputs the control loop needs. Below 10 is left for best-effort RT helpers (loggers, recorders) that must stay above SCHED_OTHER.
- **Status:** proposed; confirmed on the reference host (arm-a100, Ubuntu 5.15.0-176-generic, 2026-12-20): its 112 threaded IRQ handlers run SCHED_FIFO 50 (`ps -eo cls,rtprio,comm`), the per-CPU migration threads 99, nothing else above 45 (see "Reference host" below)
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

### GAP-PLT-003 — SCHED_RR timeslice stated
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/autoware.system.posix.yaml — resources.rr_timeslice
- **Statement:** The host's SCHED_RR timeslice is 100 ms (the Linux default, `/proc/sys/kernel/sched_rr_timeslice_ms`).
- **Reason:** `chain_aware` gives nodes with equal facts the same priority. The mapper derives SCHED_RR for such a tie group only when the slice is shorter than the group's shortest period. At the Linux default 100 ms no group qualifies (periods 1-100 ms), so equal-priority peers stay SCHED_FIFO (the check's `sched:other` warnings). The value is stated so the checker can say so; a deployment that wants round-robin among peers lowers `sched_rr_timeslice_ms` below the shortest period in each group.
- **Status:** adopted (a fact of the host; see #9). The reference host runs the Linux default (`/proc/sys/kernel/sched_rr_timeslice_ms` = 100, read 2026-12-20). `just explain` reports 15 such tie groups on autoware.launch.xml (the 16 LiDAR preprocessing nodes at 38, the planning stages at 23, the clamped band minimum at 10, …); each is this entry's consequence, explained here, not a defect: equal facts give equal priority, and at a 100 ms slice round-robin would rotate at most once per period, so SCHED_FIFO is kept and `check` says so.
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

### GAP-PLT-004 — per-hop transport is a deployment input, stated per hop class
- **Class:** 2 (missing from AWF)
- **Applies to:** every contract with a subscriber that states `max_outage` — `links:` (one link per hop class it uses) and that subscriber's `link` and `max_latency: $(var hop_<class>) ms` (#133), with every outage or publish age that holds a hop written over the same argument (`X - $(var hop_<class>) ms`, `11ms + $(var hop_same_host) ms`); the forwarding subscribers the publish-age walk crosses (rlm v0.3.55: per-LiDAR chains, obstacle segmentation, detection branches, localization input filters, stop_filter, twist2accel, the planning chain) — `max_latency: $(var hop_<class>) ms` without a link, so the walk charges the hop and event chains are charged as before; autoware_launch/launch/{autoware,planning_simulator,e2e_simulator,logging_simulator}.system.posix.yaml — `measured.links.same_host` from run M1 (below); planning_simulator.system.posix.yaml also its `measured.timers`, `measured.ages` and `measured.paths`
- **Statement:** The transport of one hop, from the publish to the subscriber's take, is bounded per hop class, and the bound of each class is the deployment's: `same_process` (publisher and subscriber in one process, a shared component container), `same_host` (two processes on one host) and `cross_host` (two hosts). Every subscriber that states `max_outage` names the link of its class (`sub.<e>.link`), and its `max_latency` is at least that link's `max_transport` (rlm `link-exceeds-latency`); a later sample counts as lost. Each target measures its classes and states them in its platform file (`measured.links.<class>`).
- **Reason:** Autoware documents no transport bound and no standard gives one: a hop's time depends on the middleware and its configuration, the host's load and scheduling, the network and the process layout, all of which the deployment chooses (ruling of 2026-12-19, #130). The entry used to state one 10 ms bound for every hop, with no source. A hop's class follows from the launch tree: `same_process` where both nodes are composables of one container under play_launch's default container mode, which runs a container's composables in its one process (REC-PLT-002's isolated mode makes those hops `same_host`); `same_host` for every other hop of the sample, because `autoware.launch.xml` starts every node, the vehicle interface and the sensor drivers included, on one host. No subscriber of the sample crosses hosts; `cross_host` is the class a deployment names for one that does. Each class's bound is the deployment's launch argument `hop_<class>` (ms, no default), read in every contract's `links:` block as `max_transport: $(var hop_<class>) ms` (rlm v0.3.53 reads a link's bound from the launch tree); a link is visible only to the contract that declares it and its inline includes, so each contract declares the classes it uses. The sample deployment passes `hop_same_process:=10 hop_same_host:=10`, carried over from the old statement: the value has no source and is not measured. Where a requirement was written as an age bound X, `max_outage` is X less the class's bound, so the two together keep X (written `X - $(var hop_<class>) ms` since #133, so no literal holds the sample's 10 ms; a publish age that crosses a hop adds `$(var hop_<class>) ms` the same way); where Autoware's own timeout parameter measures time since the last receipt, the outage stays bound to that parameter and the hop is added on top. A named link is charged wherever the hop is crossed: on every edge of an event chain into a subscriber that names it and on the guard edge of a hazard's reaction route, which the unnamed 10 ms never was.
- **Inputs:** GAP-PLT-001
- **Status:** proposed (restated 2026-12-19, #130, from "one hop delivers within 10 ms on one host". The class value is the launch argument `hop_<class>`; the sample passes 10 ms, unsourced. Measured 2026-12-20, #24: run M1 on the reference host saw same_host publish-to-take up to 411.60 ms over 77 267 takes, so every same_host link is `link-measured-exceeds` against the sample's 10 ms; same_process was not crossed in that run and stays `link-unsourced`. The measurement is a fact of the host and is not the bound: the bound stays the deployment's argument)
- **Autoware 2.1.0 meets it:** no on the reference host as measured (run M1: same_host 411.60 ms > 10 ms, with no RT scheduling applied, interception and event recording on, on a shared host that stalled the whole stack about 0.3 s at least once, #147); same_process unknown — measure

### GAP-PLT-005 — the scheduling warnings the derivation keeps, explained
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/{autoware,planning_simulator,e2e_simulator,logging_simulator}.system.posix.yaml — priority_assignment (the warnings of `just explain`)
- **Statement:** Every scheduling warning `play_launch check --explain` reports on these platform files is one of the four classes below, each with its cause; a warning of any other class, or of these classes for another cause, is a defect to fix (#9).
- **Reason:** `just explain` on autoware.launch.xml (2026-12-20, play_launch 1a87cccb) reports 470 scheduling warnings in four classes:
  1. **`sched:contradiction` (444).** A node with a faster rate or a tighter deadline sits below a slower one. chain_aware ranks route members by drain order and every other node first by criticality bucket, then by rate or deadline (GAP-PLT-001); a pair in which the winner is a chain member is suppressed by the tool as intended (2768 suppressed), so all 444 that remain are between two nodes on no route. They come from two causes, both of the derivation, neither of a contract: the criticality buckets (a Medium node at 15-17 above a faster Low or unlabelled one) and the clamp of class 3 (the bucket at 10 below slower nodes at 12-17). On autoware.launch.xml every one involves a node at priority 10, 12, 13, 15, 16 or 17.
  2. **`sched:band-too-narrow` (1).** The derivation needs 49 distinct priority classes and GAP-PLT-002's band [10, 45] holds 36, so the lowest classes, all non-chain, are clamped into 10. Widening the band is not the fix: its top is fixed below the threaded IRQs (GAP-PLT-002) and the classes are more than any band below 50 can hold without giving up the helpers' room under 10. The clamped bucket includes /system/mrm_handler, /system/mrm_emergency_stop_operator and /control/autonomous_emergency_braking, because chain_aware ranks no node of a hazard reaction route (#144); REC-PLT-001's isolated cores keep the MRM chain clear of everything ranked above it.
  3. **`sched:other` equal priorities (15 groups).** GAP-PLT-003.
  4. **`sched:other` "feasible ON INCOMPLETE EVIDENCE" (9 chains).** A chain's clock boundary (the controller's control, the AD API operation-mode timer, the behavior path planner's plan, the EKF's predict-update, the tracker's publish) has no measured cost, so the chain's slack ignores its execution. The fix is a measured `budget`; `play_launch measure` cannot cost a timer-triggered path (run M1 lists each as "timer-triggered — no input take to measure from", #145), and a written guess is not a measurement, so none is stated.
- **Inputs:** GAP-PLT-001, GAP-PLT-002, GAP-PLT-003, REC-PLT-001
- **Status:** adopted (2026-12-20, #9); classes 2 and 4 close with #144 and #145
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

### GAP-PLT-006 — the safety island hosts the MRM handler and the two MRM operators
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/autoware.system.zephyr.yaml — target, realization
- **Statement:** On a deployment with an RTOS safety island, /system/mrm_handler, /system/mrm_emergency_stop_operator and /system/mrm_comfortable_stop_operator run on the island (Zephyr, realized by nano-ros); every other node, the command gate included, runs on the Linux computer and is realized by autoware.system.posix.yaml. The island file states the island's realization: the handler's availability watchdog stays the handler's own timer check (AWF-SYS-002).
- **Reason:** A monitor must not share a failure mode with what it monitors (ISO 26262-9:2018 clause 7, dependent failures); GAP-SYS-017 already keeps the MRM chain out of the nominal control's process, and an island extends that to a separate processor, kernel and power domain, so a hang of the Linux computer leaves the minimal risk manoeuvre able to run. Autoware documents no island; its safety-island discussion (https://github.com/orgs/autowarefoundation/discussions/7288) is a proposal, not adopted. The subset is the one nano-ros has built and run on an island board: the three MRM components on an NXP S32K344 (Cortex-M7 at 160 MHz, Zephyr 4.4; nano-ros RFC-0108 sections 2 and I4, docs/design/0108-executor-preemption-levels.md at nano-ros 6089aae37f). The command gate (vehicle_cmd_gate) is not moved: in 2.1.0 it is a composable of /control/control_container with the controller (AWF-CTL-043) and arbitrates every command source, and no island build of it exists to measure; #26 lists it as a candidate, left for a later entry. The island's topics cross a link to the Linux computer, which the contracts' `same_host` links do not describe; a deployment with an island names its own link class (GAP-PLT-004) in its contracts overlay (docs/deployment.md).
- **Inputs:** GAP-SYS-017, AWF-SYS-002, GAP-PLT-004
- **Status:** proposed (#27). `just check-island` judges the whole tree with this file, because rlm judges one tree for one target: the Linux nodes' fault reactions read as unrealized there, so `hazard-unguarded` on mrm_state_lost (the gate's heartbeat) is that tool limit (#151), not a contract defect
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

### GAP-PLT-007 — the island's measured facts
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/autoware.system.zephyr.yaml — measured.timers
- **Statement:** The island file states what nano-ros measured on the island board, raw and without margin (measurement M2 below): the release jitter of the MRM handler's 10 Hz timer, which both of its contract paths (decide, publish) run on. Nothing else is stated: the operators' timers, the island's link to the Linux computer and every path's execution time were not measured, and stay unverified.
- **Reason:** A timer path's release wait is one period plus its release jitter (rlm K34, the polled reaction of GAP-SYS-007); a jitter the target does not state is unknown, never zero. A measured value is a fact of one target and one build, so it lives in that target's platform file, not in the contract (rlm contract-semantics 2.3 rule 6).
- **Inputs:** GAP-PLT-006, GAP-SYS-007
- **Status:** proposed (#27). With M2's 0.31 ms the handler's polled reaction takes 140.31 ms against GAP-SYS-007's 140 ms `within` (`reaction-within` in `just check-island`): GAP-SYS-007 says a measured jitter must be added to `within`, and the contract states one `within` for every target. Left failing, as measured
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

### GAP-PLT-008 — the island's priorities are derived by nano-ros
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/autoware.system.zephyr.yaml — priority_assignment
- **Statement:** `priority_assignment: manual` with no `overrides`: the island file pins no priority. nano-ros derives the island's ranks and preemption levels from the contracts (nano-ros RFC-0108: the island board ran three derived levels at ranks 5, 7 and 8 for the handler, the emergency operator and the comfortable operator).
- **Reason:** GAP-PLT-001's `chain_aware` mapper is a posix mapper and refuses a target without an RT priority band (`play_launch check --target zephyr`: "requires `resources.rt_priority_band` (target must be `posix`)"). A hand pin here would be a second priority table beside the one nano-ros derives, which drifts from the contracts.
- **Inputs:** GAP-PLT-001, GAP-PLT-006
- **Status:** proposed (#27)
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

### GAP-PLT-009 — a polled input's take jitter is a deployment input
- **Class:** 2 (missing from AWF)
- **Applies to:** behavior_planning.contract.yaml, motion_planning.contract.yaml, scenario_planning.contract.yaml, planning_validator.contract.yaml — the planners' sub.{odometry,acceleration}.max_outage; autoware_mrm_handler/launch/mrm_handler.contract.yaml — sub.{odometry,emergency_stop_status}.max_outage; each `1 s / <polling rate> + $(var take_jitter) ms` (110 ms in the sample)
- **Statement:** A node that polls a cache takes it at nominal instants t_k = t_0 + k·P. Its take jitter J is the latest a take may start after its nominal instant, J = max_k (start_k − t_k). Two takes are then at most P + J apart (an on-time take followed by one J late), so a polled input's outage bound is P + J; a skipped take leaves 2P and is an outage. J is the deployment's launch argument `take_jitter` (ms, no default).
- **Reason:** This is release jitter as real-time scheduling defines it, a task's release measured against its periodic grid (Liu and Layland's periodic task model; Buttazzo, Hard Real-Time Computing Systems), and as AUTOSAR's timing extensions state a periodic event, a period with a jitter. The grid is the right reference because an rclcpp timer does not drift: rcl schedules each call one period after the previous scheduled call, not after the call that ran late. Autoware documents no jitter (autoware-documentation@e4a457b mentions none) and no standard gives a value: lateness depends on the host, the executor, the scheduling and the load, which the deployment chooses (the principle of 2026-12-19, #130, as for the hops, GAP-PLT-004). For the timer readers (behavior_path_planner, mrm_handler) J is the timer's release jitter. The other planners take their caches in a path triggered by the trajectory or path that arrives once per planning cycle, so their J is that trigger's arrival jitter: behavior_path_planner's release jitter plus the spread of the paths upstream. No planning chain states a `max_jitter`, so the deployment's value stands for them too; a chain that states one replaces it for its readers. With one period and no allowance, every late take was an outage: run M8 (2026-12-24) saw about 3 400 on each of the 14 polled inputs in 12 min, most 102–103 ms against 100 ms. rlm's `outage-within-take-jitter` (rlm #120, after v0.3.66) warns where a stated outage is under the period plus the target's jitter.
- **Ruling (2026-12-24, #161):** the polled inputs' outage is one polling period plus the deployment's take jitter, defined against the nominal grid.
- **Inputs:** GAP-PLN-005, GAP-SYS-016, GAP-PLT-004
- **Status:** proposed (the value is the launch argument `take_jitter`; the sample passes 10 ms, unsourced. Measured: `play_launch measure` reports each timer's largest gap between publishes less its period (run M1's `measured.timers` in planning_simulator.system.posix.yaml; run M8: 6 to 900 ms on the periodic timers, mrm_handler's 272 ms). That includes the callback's own run-time spread, so it overstates J; measuring the take's start against the grid is play_launch #185. The measurement is a fact of the host and is not the bound)
- **Autoware 2.1.0 meets it:** no on the reference host as measured (run M8: gaps far over 10 ms, no RT scheduling applied, interception on)

## Class 3 — recommended

### REC-PLT-001 — isolate CPUs for the control and MRM chain
- **Class:** 3 (recommended)
- **Applies to:** autoware_launch/launch/{autoware,planning_simulator,e2e_simulator,logging_simulator}.system.posix.yaml — resources.isolated_cpus, overrides (core pins)
- **Statement:** On the vehicle computer, reserve at least two cores (`isolcpus`/cgroup v2 cpuset partition) for the control loop, the command gate, the MRM nodes and the vehicle interface, and pin them there with `overrides`.
- **Reason:** Perception (DNN, point-cloud filters) saturates all cores in bursts; priority alone does not bound cache and memory-bandwidth interference on the 30 ms control path. A second reason appeared with #144: the derived priorities put /system/mrm_handler and /system/mrm_emergency_stop_operator at the band minimum (GAP-PLT-005), so on shared cores every perception and planning thread preempts them; on cores of their own nothing does.
- **Choice for the reference host (#8):** `isolated_cpus: [72, 73, 74, 75]`, with `overrides` pinning the controller to 72, the gate to 73, the MRM handler and the comfortable-stop operator it calls to 74, and the emergency-stop operator to 75. Why these: the host (see "Reference host") has one socket, one NUMA node and no SMT, so no core shares a cache level or memory node with fewer others than any other core, and the choice is free of topology; CPU 0 carries boot-time housekeeping and is avoided; CPU 76 serves three of the eight eno1 NIC queues and is avoided; 72-75 are a contiguous block that carries only irqbalance-spread interrupts, which the deployment moves with `irqaffinity`. Four cores, not two, so that the command path (controller, gate) and the MRM chain run on separate cores: GAP-SYS-017 requires the MRM chain not to share a process or container with the nominal control it replaces, and separate cores extend that to CPU time. The vehicle interface of the sample (no timing facts, default task) is not pinned; a deployment pins its own. Per-node pins of the controller and the gate need REC-PLT-002's isolated container mode (both are composables of /control/control_container).
- **Realization:** the platform file states the set; play_launch treats `isolated_cpus` as advisory unless reservations create a partition, so the deployment boots with `isolcpus=72-75 nohz_full=72-75 irqaffinity=0-71` or creates a cgroup v2 cpuset partition. The reference host does not boot with them (no isolcpus in /proc/cmdline on 2026-12-20, a shared machine); this repo changes no system configuration, so runs on it so far are unisolated.
- **Status:** adopted for the reference host (2026-12-20, #8); a deployment states its own
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

### REC-PLT-002 — run composables isolated
- **Class:** 3 (recommended)
- **Applies to:** deployment (`play_launch launch --container-mode isolated`)
- **Statement:** Launch with play_launch's isolated container mode so each composable node's threads can be scheduled individually.
- **Reason:** Autoware's `/control/control_container` is a multi-threaded container holding the controller, the gate and the transition manager (AWF-CTL-043); in a shared container a per-node priority cannot be applied, so the gate's forward path inherits whatever the container thread runs at.
- **Status:** proposed
- **Autoware 2.1.0 meets it:** n/a (deployment choice) (stock control.launch.xml runs one multi-threaded /control/control_container)

### REC-PLT-003 — no SCHED_DEADLINE reservations on the reference host
- **Class:** 3 (recommended)
- **Applies to:** autoware_launch/launch/{autoware,planning_simulator,e2e_simulator,logging_simulator}.system.posix.yaml — reservations
- **Statement:** `reservations: off`: the real-time band runs SCHED_FIFO at the derived priorities, with no SCHED_DEADLINE runtime per task.
- **Reason:** A reservation's runtime must be a measured worst case (play_launch rt-scheduling guide §1.2.1: an invocation that overruns its runtime is throttled to the next period). Run M1 could not cost any timer-triggered path (#145), which includes every chain's clock boundary, so most runtimes would be guesses. play_launch's own measurement of reservations against fixed priority on vanilla rclcpp found reservations lose (rt-scheduling guide §1.2.2, reservations-result report), and the reference host's kernel is not PREEMPT_RT. Isolated cores (REC-PLT-001) bound interference on the control and MRM chain without a runtime per task.
- **Status:** adopted for the reference host (2026-12-20, #8); revisit when timer paths can be measured
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

### REC-PLT-004 — topics no safety argument reads stay undeclared
- **Class:** 3 (recommended)
- **Applies to:** autoware_launch/launch/{autoware,planning_simulator,e2e_simulator,logging_simulator}.system.posix.yaml — `target` (the runs judged on this platform); every contract's `topics:` and endpoint maps; the `graph-deviation-runtime` warnings of a run under `--enforce-rules`
- **Statement:** The contracts declare the interfaces a requirement in docs/requirements reads, and nothing else. The following topic classes are deliberately undeclared, so they are the only expected `graph-deviation-runtime` warnings of a planning-simulator run. In run M1 there were 358 warnings (299 publisher, 59 subscription):

  | Class | Example | Publishers | Subscriptions |
  |---|---|---|---|
  | debug, marker, virtual wall and processing-time outputs | `~/debug/*`, `*/virtual_wall/*`, `*/processing_time_ms` | 213 | 54 |
  | behavior path planner internals | module info, drivable lanes, path candidates and references | 36 | 0 |
  | RTC cooperation and auto-mode status | `/planning/cooperate_status/*`, `/planning/auto_mode_status/*` | 26 | 0 |
  | planning factors of modules the default preset disables | `/planning/planning_factors/{side_shift,out_of_lane,no_drivable_lane,...}` | 5 | 3 |
  | play_launch's own | `component_events` | 7 | 0 |
  | other internal outputs | velocity_smoother `closest_*` and `distance_to_stopline`; vehicle_cmd_gate `is_filter_activated(/flag)`; controller `estimated_steer_offset`; `/joint_states`; occupancy grid `oneshot` and `virtual_scan` outputs; prediction `maneuver` | 12 | 2 |

  The three planning-factor subscriptions are the AD API's. Their missing publishers are the dangling-entity deviations already recorded under AWF-PLN-036 (#61).
- **Reason:** A running ROS graph is a superset of what a launch tree declares, so play_launch reports an undeclared topic as a warning and never as an error (play_launch docs/guide/runtime-enforcement.md L223-L225 "`graph-deviation-runtime` is warn-only by design — a running graph is always a superset of what a launch file declares"). Declaring these topics would add bulk with no requirement behind it. rlm has no pattern form that could name a class of topics: `exclude_patterns` was removed in phase 70 (rlm format-reference.md). This entry therefore names the classes, and a new warning outside them is a topic to review.
- **Status:** adopted (2026-12-21, #150)
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

## Reference host

The host this repository's platform files are chosen for and its runs are measured on, read 2026-12-20 without changing any of its configuration:

| fact | value | how read |
|---|---|---|
| hostname | arm-a100 | `hostname` |
| CPU | 80 × Arm Neoverse-N1 (r3p1), 1 socket, 1 thread per core, 1.0-3.0 GHz, private 64 KiB L1d and 1 MiB L2 per core | `lscpu` |
| NUMA | 1 node (CPUs 0-79) | `lscpu`, /sys/devices/system/node |
| memory | 498 GiB | `free -g` |
| GPU | 2 × NVIDIA A100-PCIE-40GB | `nvidia-smi -L` |
| kernel | Linux 5.15.0-176-generic #186-Ubuntu SMP (not PREEMPT_RT) | `uname -a` |
| isolation | none: no isolcpus, nohz_full or irqaffinity on the command line; /sys/devices/system/cpu/isolated empty | /proc/cmdline |
| cgroups | v2, controllers cpuset cpu io memory hugetlb pids rdma misc | /sys/fs/cgroup/cgroup.controllers |
| RT threads | 112 threaded IRQ handlers at SCHED_FIFO 50, 80 migration threads at 99 | `ps -eo cls,rtprio,comm` |
| SCHED_RR slice | 100 ms | /proc/sys/kernel/sched_rr_timeslice_ms |
| IRQs | irqbalance spreads device interrupts over all CPUs (eno1 queues on 38, 48, 66, 76) | /proc/irq/*/effective_affinity_list |
| use | shared by several users; load average 8-12 during M1 | `uptime` |

## Measurements

Measured values are facts of one host and one run. They go in a platform file's `measured:`, where the checker compares the designed bounds with them; they never replace a bound.

### M1 — planning simulator, 2026-12-20
- **Host:** arm-a100 (above).
- **Software:** Autoware 2.1.0 (/opt/autoware/2.1.0), ROS 2 Humble, rmw_fastrtps_cpp, ROS_DOMAIN_ID 73 with ROS_LOCALHOST_ONLY=1; play_launch 1a87cccb (rlm v0.3.61) with its interception library; contracts at 1688688.
- **Method:** `play_launch launch --contracts <overlay> --enforce-rules warn --record-events --sched-apply off --disable-web-ui --run-for 7m autoware_launch planning_simulator.launch.xml map_path:=<sample-map-planning> vehicle_model:=sample_vehicle sensor_model:=sample_sensor_kit data_path:=<stub> rviz:=false obstacle_chain_margin_share:=0.5 hop_same_process:=10 hop_same_host:=10 lidar_scan_period:=100`, 04:58:45-05:05:45 UTC. Through the AD API: /api/localization/initialize at the sample-map-planning tutorial's initial pose (3752.34, 73736.09), a route to its goal (3758.96, 73689.29), /api/operation_mode/change_to_autonomous; the vehicle drove the route to ARRIVED. Then `play_launch measure --model <the same tree resolved with the overlay> <run>`: 3 633 895 message events over 420.3 s. No RT scheduling was applied (`--sched-apply off`; the RT helper has no CAP_SYS_NICE) and no CPU was isolated, so every node ran SCHED_OTHER on a shared host.
- **Overlay:** the run could not use this repository unchanged: `launch` refuses a tree with a contract error (the deliberate fault_diagnosed error, #142) and refuses launch parameters a contract's `params:` does not list (1988 of them, #143). The overlay was a copy of 1688688 without the fault_diagnosed hazard, without `params:` blocks, and with the topic monitors' `$(param update_rate)` read as its declared default 10.0. Every other requirement was enforced as written.
- **Results:** `measured:` of planning_simulator.system.posix.yaml (links, timers, ages, paths, pasted unchanged except the run label), and `measured.links.same_host` of the other three platform files. same_host publish-to-take max 411.60 ms (n 77 267); the largest gap of nearly every periodic timer exceeds its period by 220-340 ms (the lane departure checker's by 958 ms, the tracker's by 412 ms; the diagnostic graph logger's by only 4 ms), which shows at least one stall of most of the stack of about 0.3 s; path maxima include behavior_velocity_planner/plan 876.67 ms, path_optimizer/optimize 326.53 ms, map_based_prediction/predict 331.05 ms (cost 2.27 ms: the rest is waiting), motion_velocity_planner/plan 183.51 ms, planning_validator/validate 165.02 ms, velocity_smoother/smooth 45.27 ms, vehicle_cmd_gate forward_auto 0.89 ms. With these facts `just check-psim` reports 4 errors (was 1): the measured timer gaps, charged as release jitter, put the reaction paths of AEB's input check (442.20 ms > 200 ms) and of the tracker's publish (427.09 ms > 100 ms) over their `within`, and 13 link-, 18 age- and 8 path-measured-exceeds warnings. They stand as measured; a scheduled, isolated rerun replaces the facts. The violations are triaged in #146-#150 (#23).
- **Not measured:** same_process (no message crossed it), timer-triggered paths' costs (#145), the vehicle's actuation (#25).

### M3 and M4 — planning simulator with the diagnostic graph recorded, 2026-12-21
- **Host and software:** as in M1, with play_launch 1a87cccb (rlm v0.3.61) and contracts at f7a46df. The run overlay is built as in M1, and also leaves out M1's `measured:` block, so a run is judged as M1 was.
- **Method:** as in M1, with `--run-for 7m` (M3) and `--run-for 10m` (M4). The AD API calls retry with a 60 s timeout in M4. A bag records `/diagnostics_graph/{struct,status}`, `/system/operation_mode/availability`, `/system/fail_safe/mrm_state`, `/api/operation_mode/state`, `/vehicle/status/control_mode` and `/diagnostics`. Load average 24-44.
- **Results:**
  - M3: `/api/routing/clear_route` never answered, so the vehicle was never engaged. Every publish-stamp gap of the availability and graph-status messages is 90-110 ms (4187 messages), so the aggregator publishes once per 100 ms tick.
  - M4: engaged at +113 s and back in STOP at +211 s.
    - Availability never dropped after +107.3 s, no graph unit changed level after +110 s, and no MRM happened after start-up (#149).
    - At start-up, mrm_handler ran an emergency-stop MRM from +1.46 s to +5.96 s, because the simulator reports control mode AUTONOMOUS before the stop mode is available.
    - The chains `localization_state_to_api` (8069 ms, start-up), `route_state_to_api` (101 ms, at route set) and `tick_to_trajectory` (388 ms, first trajectory after the route) broke their bounds as in M1 (#148).
- **Not measured:** anything M1 did not measure. The `measured:` blocks are not updated from these runs.

### M5 — logging simulator with Autoware's sample bag, 2026-12-22
- **Host and software:** as in M1, with play_launch 1a87cccb (rlm v0.3.61) and contracts at f7a46df, the run overlay built as for M4. Middleware is rmw_cyclonedds_cpp on the loopback interface with a 10 MB minimum socket receive buffer: with rmw_fastrtps_cpp and ROS_LOCALHOST_ONLY=1 the top LiDAR driver took 25 of the bag's 288 scans and localization never initialized. Inference ran on an otherwise idle A100 (a MIG slice of the whole card). Load average 26-33 on 80 cores; no real-time scheduling (`--sched-apply off`).
- **Input:** `sample-rosbag.zip` of Autoware's demo artifacts (autoware 2.0.0, ansible role demo_artifacts; SHA-256 5f9d36353393b3d249212153c19049822b1298db56512aa045b4f7f6fc37cf88): 29.9 s, three Velodyne LiDARs, IMU, GNSS and vehicle status, no camera image and no rear LiDAR. Map sample-map-rosbag. Played at rate 1.0, not the 0.2 of Autoware's tutorial, because the bounds are in real time.
- **Method:** `play_launch launch --contracts <overlay> --enforce-rules warn --record-events --sched-apply off --disable-web-ui --run-for 4m autoware_launch logging_simulator.launch.xml map_path:=<sample-map-rosbag> vehicle_model:=sample_vehicle sensor_model:=sample_sensor_kit rviz:=false` with the sample deployment's arguments and Autoware's model files. The bag starts after all 84 composable nodes are loaded. Figures come from the interception events between +10 s and +29 s of the bag, that is after localization initialized (+9 s).
- **Results:**
  - Localization initialized from GNSS and scan matching and stayed converged: nearest-voxel likelihood at least 2.90 (Autoware's threshold is 2.3).
  - `raw_to_before_sync` of the top LiDAR: median 49.0 ms, 99th percentile 61.0 ms, maximum 73.9 ms, minimum 37.3 ms; all 190 scans exceed the 30 ms of GAP-SEN-008.
  - Largest gap between published pre-processed clouds: top 140.0 ms, left 124.8 ms, right 122.7 ms, against a 120 ms `max_outage`. The replayed input has gaps of its own (left scans 125.1 ms, right 113.0 ms, decoded top cloud 134.5 ms), so the bag replay causes part of this.
  - From the concatenated cloud, which the monitor cannot see, a latency is bracketed: the floor starts at the localization downsample output of the same cloud, the ceiling at the last LiDAR cloud before it. Clustering objects: median 83.5 to 105.1 ms, maximum 122.8 to 148.4 ms, bound 100 ms, certainly exceeded by 15 of 189. Obstacle point cloud: median 16.8 to 42.0 ms, maximum 40.1 to 75.6 ms, bound 35 ms, certainly exceeded by 2 of 189. Within bound even at the ceiling: scan matching pose (68.0 of 150 ms), centerpoint objects (41.0 of 100 ms) and occupancy grid (77.3 of 85 ms).
  - The two MRM hazards reported at +30.3 s are the end of the bag: its `/clock` stops, and with it every timer.
- **Not measured:** traffic lights (no image), planning and control beyond start-up (no route is set), the LiDAR driver (packets are replayed) and the rear LiDAR. The `measured:` blocks are not updated from this run.

### M2 — the safety island's handler tick, 2026-10-24
- **Source:** nano-ros RFC-0108 (docs/design/0108-executor-preemption-levels.md at nano-ros 6089aae37f), changelog entry of 2026-10-24: the island's final board round on nano-ros c602d4d504 "passes every planning act and the 300 ms overrun with SWT0 silent, and the handler's tick spread against its 100 ms grid is 0.30-0.31 ms, from 2.11-2.86 ms on one thread".
- **Target:** NXP S32K344 (Cortex-M7 at 160 MHz), Zephyr 4.4, nano-ros with derived preemption levels, the handler at rank 5 (RFC-0108 sections 2 and I4). The island's own port of the MRM nodes, not the Autoware build this repository checks; the sample count is not recorded.
- **Result:** `measured.timers` of autoware.system.zephyr.yaml: the handler's release jitter 0.31 ms (the top of the range), stated for decide and publish, the two contract paths of its one timer.
- **Not measured:** the operators' timers, every path's execution time, the island's link to the Linux computer.
