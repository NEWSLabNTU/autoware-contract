# Roadmap — Autoware 2.1.0 contracts

Progress is tracked on GitHub; this page keeps only the principles and the
map from phases to tracking issues.

## Principles

1. **Fresh rewrite per the 2.1.0 launch tree.** 1.5.0 contracts (branch
   `autoware-1.5.0`) are reference only: 51 of their launch files were
   renamed or split in 2.1.0 and 35 node identities changed.
2. **Every value is tagged** AWF / GAP / REC ([provenance.md](provenance.md)).
3. **Portable contract, per-target platform file.** Nothing Linux- or
   RTOS-specific in a `.contract.yaml`.
4. **No vehicle constant in a contract.** Speed and stop profile are read from
   the deployment's parameters ([odd.md](odd.md)).
5. **Fix upstream, don't work around.** A grammar gap or checker bug goes to
   rlm / play_launch (pushed to main) or nano-ros (PR), tracked here as a
   C-upstream issue.

## Phases

| Phase | Tracking issue | Milestone |
|---|---|---|
| Scaffolding, requirement extraction | done (a45077a) | |
| Safety slice | #1 | 2.1.0: safety slice |
| End-to-end chains | #4 | 2.1.0: full tree |
| Planning | #10 | 2.1.0: full tree |
| Perception and sensing | #13 | 2.1.0: full tree |
| Map, AD API, remaining | #17 | 2.1.0: full tree |
| planning_simulator | #20 | 2.1.0: full tree |
| Linux platform file | #7 | 2.1.0: validated |
| Run-time validation | #22 | 2.1.0: validated |
| RTOS safety island | #26 | 2.1.0: RTOS island |

Autoware findings: issues #38–#45 (C-finding). Upstream tool issues: #28–#37
(C-upstream).

## Known Autoware changes after 2.1.0

- `mrm_handler` was replaced by `driving_mode_manager` upstream on
  2026-12-04 (autoware_universe PR #13679). The 2.2 contract will need a new
  MRM layer.
