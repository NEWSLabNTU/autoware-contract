# Platform (Linux) requirements

Entries for `autoware_launch/launch/autoware.system.posix.yaml`: how the
contracts are realized on a Linux vehicle computer. Autoware documents none of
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
- **Status:** proposed (confirm against the target kernel's IRQ thread priorities)
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

### GAP-PLT-003 — SCHED_RR timeslice stated
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/autoware.system.posix.yaml — resources.rr_timeslice
- **Statement:** The host's SCHED_RR timeslice is 100 ms (the Linux default, `/proc/sys/kernel/sched_rr_timeslice_ms`).
- **Reason:** `chain_aware` gives nodes with equal facts the same priority. The mapper derives SCHED_RR for such a tie group only when the slice is shorter than the group's shortest period. At the Linux default 100 ms no group qualifies (periods 1-100 ms), so equal-priority peers stay SCHED_FIFO (the check's `sched:other` warnings). The value is stated so the checker can say so; a deployment that wants round-robin among peers lowers `sched_rr_timeslice_ms` below the shortest period in each group.
- **Status:** adopted (a fact of the host; see #9)
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

### GAP-PLT-004 — per-hop transport is a deployment input, stated per hop class
- **Class:** 2 (missing from AWF)
- **Applies to:** every contract with a subscriber that states `max_outage` — `links:` (one link per hop class it uses) and that subscriber's `link` and `max_latency: $(var hop_<class>) ms` (#133), with every outage or publish age that holds a hop written over the same argument (`X - $(var hop_<class>) ms`, `11ms + $(var hop_same_host) ms`); the forwarding subscribers the publish-age walk crosses (rlm v0.3.55: per-LiDAR chains, obstacle segmentation, detection branches, localization input filters, stop_filter, twist2accel, the planning chain) — `max_latency: $(var hop_<class>) ms` without a link, so the walk charges the hop and event chains are charged as before; autoware_launch/launch/autoware.system.posix.yaml and planning_simulator.system.posix.yaml — `measured.links` (not written: unmeasured)
- **Statement:** The transport of one hop, from the publish to the subscriber's take, is bounded per hop class, and the bound of each class is the deployment's: `same_process` (publisher and subscriber in one process, a shared component container), `same_host` (two processes on one host) and `cross_host` (two hosts). Every subscriber that states `max_outage` names the link of its class (`sub.<e>.link`), and its `max_latency` is at least that link's `max_transport` (rlm `link-exceeds-latency`); a later sample counts as lost. Each target measures its classes and states them in its platform file (`measured.links.<class>`).
- **Reason:** Autoware documents no transport bound and no standard gives one: a hop's time depends on the middleware and its configuration, the host's load and scheduling, the network and the process layout, all of which the deployment chooses (ruling of 2026-12-19, #130). The entry used to state one 10 ms bound for every hop, with no source. A hop's class follows from the launch tree: `same_process` where both nodes are composables of one container under play_launch's default container mode, which runs a container's composables in its one process (REC-PLT-002's isolated mode makes those hops `same_host`); `same_host` for every other hop of the sample, because `autoware.launch.xml` starts every node, the vehicle interface and the sensor drivers included, on one host. No subscriber of the sample crosses hosts; `cross_host` is the class a deployment names for one that does. Each class's bound is the deployment's launch argument `hop_<class>` (ms, no default), read in every contract's `links:` block as `max_transport: $(var hop_<class>) ms` (rlm v0.3.53 reads a link's bound from the launch tree); a link is visible only to the contract that declares it and its inline includes, so each contract declares the classes it uses. The sample deployment passes `hop_same_process:=10 hop_same_host:=10`, carried over from the old statement: the value has no source and is not measured. Where a requirement was written as an age bound X, `max_outage` is X less the class's bound, so the two together keep X (written `X - $(var hop_<class>) ms` since #133, so no literal holds the sample's 10 ms; a publish age that crosses a hop adds `$(var hop_<class>) ms` the same way); where Autoware's own timeout parameter measures time since the last receipt, the outage stays bound to that parameter and the hop is added on top. A named link is charged wherever the hop is crossed: on every edge of an event chain into a subscriber that names it and on the guard edge of a hazard's reaction route, which the unnamed 10 ms never was.
- **Inputs:** GAP-PLT-001
- **Status:** proposed (restated 2026-12-19, #130, from "one hop delivers within 10 ms on one host". Unmeasured on the sample: `link-unsourced` on each contract's links until a run is measured with `play_launch measure`, #24. The class value is the launch argument `hop_<class>`; the sample passes 10 ms, unsourced)
- **Autoware 2.1.0 meets it:** unknown — measure

## Class 3 — recommended

### REC-PLT-001 — isolate CPUs for the control and MRM chain
- **Class:** 3 (recommended)
- **Applies to:** autoware_launch/launch/autoware.system.posix.yaml — resources.isolated_cpus (not set)
- **Statement:** On the vehicle computer, reserve at least two cores (`isolcpus`/cgroup v2 cpuset partition) for the control loop, the command gate, the MRM nodes and the vehicle interface, and pin them there with `overrides`.
- **Reason:** Perception (DNN, point-cloud filters) saturates all cores in bursts; priority alone does not bound cache and memory-bandwidth interference on the 30 ms control path. Left unset here because the core layout is a property of the vehicle computer; add it in a deployment's own platform file.
- **Status:** proposed
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

### REC-PLT-002 — run composables isolated
- **Class:** 3 (recommended)
- **Applies to:** deployment (`play_launch launch --container-mode isolated`)
- **Statement:** Launch with play_launch's isolated container mode so each composable node's threads can be scheduled individually.
- **Reason:** Autoware's `/control/control_container` is a multi-threaded container holding the controller, the gate and the transition manager (AWF-CTL-043); in a shared container a per-node priority cannot be applied, so the gate's forward path inherits whatever the container thread runs at.
- **Status:** proposed
- **Autoware 2.1.0 meets it:** n/a (deployment choice) (stock control.launch.xml runs one multi-threaded /control/control_container)
