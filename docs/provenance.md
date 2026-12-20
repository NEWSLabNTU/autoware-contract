# Requirement Provenance

Every value this repository writes into a contract or platform file carries
its origin. There are exactly three classes, and every tag says which.

| class | tag | meaning | what the tag must carry |
|---|---|---|---|
| 1 | `[AWF-<SUB>-nnn]` | **Documented by Autoware**: the source code, parameter files, launch files, the Autoware documentation, or an AWF design discussion states it. | a citation |
| 2 | `[GAP-<SUB>-nnn]` | **Missing from AWF, added by us**: Autoware does not state it, but a real-time design on a real vehicle cannot be checked or deployed without it. | a reason |
| 3 | `[REC-<SUB>-nnn]` | **Recommended**: not strictly needed for a sound design, but we recommend it. | a reason |

A class-1 value restates Autoware; when Autoware changes, the citation shows
what to re-read. A class-2 value is a claim *we* make about what Autoware
lacks; its reason must say what goes wrong without it. A class-3 value is
advice; it can be dropped by a deployment without making the design unsound.

## Inline syntax

A tag is a YAML comment. It goes either at the end of the line it covers, or
in a comment block directly above it. A tag on a mapping key covers every
key nested under it.

```yaml
nodes:
  vehicle_cmd_gate:
    paths:
      gate:
        # [AWF-CTL-012] autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/config/vehicle_cmd_gate.param.yaml:L3 "update_rate: 10.0"
        trigger: { timer: { period: $(param vehicle_cmd_gate update_period) s } }
        # [GAP-CTL-004] the gate must forward within one control period, or the
        #   controller's 30 Hz output is resampled late at the actuator
        max_latency: { duration: 5ms, source: requirement }
    sub:
      # [AWF-CTL-020] autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L112 "rclcpp::QoS{1}"
      operator_heartbeat:
        qos: { reliability: reliable, depth: 1 }
```

Rules:

- **Citation form** (class 1): `<repo>@<version>:<path>:L<line>` with the
  names and versions of [sources.md](sources.md), followed by a short quote of
  the cited line. Docs: `autoware-documentation@e4a457b:<path>:L<line>`.
  Discussions: the full URL. A range is `L<a>-L<b>`.
- **Reason** (classes 2, 3): one line inline; the full argument lives in the
  register entry. A reason names the failure the value prevents (physics,
  code behaviour, or a standard), never just "good practice".
- **Mixed values.** When a bound is Autoware's value plus our margin, or our
  requirement derived from an Autoware value, tag it with the class that
  *decides* the number (usually GAP/REC) and cite the AWF input in the register.
- **`$(param …)` reads** carry the launch file and line automatically, but
  still take an `[AWF-…]` tag naming the parameter file line that sets the
  default, so the value is reviewable without running the resolver.
- **Hazards** carry the same ID natively, so it reaches every diagnostic:
  `requirement: { id: GAP-SYS-003, source: "<citation or reason>" }`.
- **Deviations** (warnings deliberately kept) start their `reason:` with the ID
  of the register entry that justifies them.

## What must be tagged

Every line (or an ancestor of it) that writes one of:

- requirement keys: `min_rate` / `max_rate` (on subscribers), `max_outage`,
  `max_publish_age`, `outages`,
  `max_latency`, `max_jitter`, `drop`, `miss`, `arrival_curve`,
  `max_response`, `fault_reaction`, `within`, `max_transport`,
  `integrity`, `ftti`, `settle`, `fallback`, `overrides`, `commands`,
  `independence`;
- design and fact keys with a value: timer `rate` / `period`, QoS
  `reliability` / `durability` / `depth` / `history` / `deadline` /
  `lease_duration`, client `timeout`, publisher `min_rate` / `max_rate`,
  `sampled`, `sync`, `source_latency` (publisher or `external:` topic).

Structure (nodes, endpoints, topic names and types, wiring) is not tagged:
the launch tree is its source and `play_launch check` verifies it.

`scripts/lint_provenance.py` enforces this, and that every ID used inline
has a register entry and every register entry is used.

## The register

`docs/requirements/<subsystem>.md` holds one entry per ID:

```markdown
### GAP-CTL-004 — command gate forwards within 5 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.paths.gate.max_latency
- **Statement:** …
- **Reason:** …
- **Inputs:** AWF-CTL-012 (gate period), AWF-CTL-001 (controller period)
- **Status:** adopted
- **Autoware 2.1.0 meets it:** no — the gate has no deadline handler; needs a code change (optional field)
```

**Requirements Autoware does not meet.** A class-2 or class-3 entry may
require behaviour Autoware 2.1.0 does not have (a new watchdog path, an age
check the node never makes). The contract still states it — that is the
point of a requirement — but the entry must say so in the field
`Autoware 2.1.0 meets it:` with one of `yes`, `no — <what must change>`,
`partly — <…>`, `unknown — measure` (the code may meet a budget nobody has
measured) or `n/a (deployment choice)`, so a reader can tell a
requirement the stock code satisfies from one a deployment must implement.
`play_launch check --against <run>` and the runtime monitors will flag the
gap on a stock build.

IDs are stable and never reused. A withdrawn entry keeps its ID with
`Status: withdrawn` and the reason.

Subsystem codes: `E2E` end-to-end, `API` AD API, `SEN` sensing, `LOC`
localization, `MAP` map, `PER` perception, `PLN` planning, `CTL` control,
`VEH` vehicle interface, `SYS` system / diagnostics / MRM, `PLT` platform
(scheduling, CPUs, clocks, links).

## The trace report

[docs/trace/](trace/README.md) is generated from the registers, the tags and
[sources.md](sources.md) by `just trace` (scripts/trace.py): one page per
register with each entry's source (AWF citations as permalinks to the cited
upstream lines, GAP/REC reasons and inputs) and every contract or platform-file
line, hazard and deviation that cites it; one page per contract file listing
what each tag covers. `just lint` (and the pre-push hook and CI) runs
`just trace --check`, so a change to a tag, a register entry or a contract's
layout must commit the regenerated pages. `docs/trace/status.md` maps the
diagnostics of the latest runs of every check recipe to requirement IDs; it is
regenerated by `just trace-status` (it runs the checks) and is not part of the
freshness check. `python3 scripts/trace.py --verify-sources <ws>/src` checks
every citation against a local Autoware checkout (file, line range, quote).

## Why comments and not a key

rlm refuses every key it does not define (a typo must not silently delete a
budget), and its extension mechanism may add only dimensioned keys under
`hazards`. The only native citation is `hazards.<h>.requirement`, used as
above. Comments survive `play_launch migrate --write`; the lint keeps them
from rotting.
