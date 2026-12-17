# Roadmap — Autoware 2.1.0 contracts

Restart decided 2026-12-16. Targets: Autoware 2.1.0, rlm v0.3.46 (v0.3.48 migration pending, upstream.md T23),
play_launch main ≥ d88ca5d8, nano-ros `origin/main` (RFC-0151 real-time compiler).

## Principles

1. **Fresh rewrite per the 2.1.0 launch tree.** 1.5.0 contracts (branch
   `autoware-1.5.0`) are reference only: 51 of their launch files were
   renamed or split in 2.1.0 and 35 node identities changed.
2. **Every value is tagged** AWF / GAP / REC ([provenance.md](provenance.md)).
3. **Portable contract, per-target platform file.** Nothing Linux- or
   RTOS-specific in a `.contract.yaml`.
4. **Fix upstream, don't work around.** A grammar gap or checker bug goes to
   rlm / play_launch (pushed to main) or nano-ros (PR), and is logged in
   [upstream.md](upstream.md).

## Phases

| # | Phase | Scope | State |
|---|---|---|---|
| 0 | Scaffolding | branch, archive tag, provenance convention, lint, sources pin, toolchain | done |
| 1 | Requirement extraction | AWF items with citations, GAP/REC candidates: control, system/MRM, vehicle, localization, system-level docs and discussions | done (raw, in review) |
| 2 | Safety-critical slice | control, command gate, MRM + diagnostics + monitors, vehicle boundary, localization; hazards, capabilities, modes | in progress |
| 3 | End-to-end | `autoware_launch/launch/autoware.contract.yaml`: event chains (planning→actuation, MRM reaction), E2E register | next |
| 4 | Linux platform file | `autoware.system.posix.yaml`: priority assignment, RT band, isolated CPUs, realization of fault reactions; `play_launch check --explain` clean | |
| 5 | Planning | autoware_planning_launch tree (rule-based default; diffusion planner variant guarded) | |
| 6 | Perception + sensing | lidar pipeline, object recognition, traffic light, occupancy grid; sensor drivers as boundary | |
| 7 | Map, AD API, remaining monitors | component_map, default_adapi, rviz adaptors, evaluators | |
| 8 | planning_simulator | simulator-only scopes; same leaf contracts | |
| 9 | Runtime validation | `play_launch launch --enforce-rules`, `measure` → `measured:` in the platform file; GAP numbers marked *proposed* confirmed or revised | |
| 10 | RTOS slice | safety-island subset (gate filter, MRM handler/operators) as a nano-ros image: `<stem>.system.zephyr.yaml`, endpoint inventory, arrival curves, WCET join keys | |

## Known Autoware changes after 2.1.0

- `mrm_handler` was replaced by `driving_mode_manager` upstream on
  2026-12-04 (autoware_universe PR #13679). The 2.2 contract will need a new
  MRM layer.
