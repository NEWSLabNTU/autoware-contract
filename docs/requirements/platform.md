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
- **Reason:** `chain_aware` gives nodes with equal facts the same priority; without a stated timeslice play_launch keeps them SCHED_FIFO, where the first one to run can starve its peers for a whole callback chain.
- **Status:** adopted (change with the host setting)
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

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
