# Toolchain

## play_launch (Linux checker and realizer)

Needs play_launch main ≥ 1a87cccb, which embeds rlm v0.3.61 (a fault reaction may be a path that reads its input, #123; an exact join judged by a common source, not a window, #124; node keys take `$(var …)`, so a launch file included N times has one contract, #29; `args.<n>.default` refused, #34; a deviation of a cross-scope finding names the node by the contract's key, #84; `--contracts` repeatable, #36; a chain from a guarded topic charged its reaction's tick, #33; an endpoint dropped by its `if:` leaves its node's paths, #85; `in_mode:` ties a node path to a node-internal mode and judges an event chain in one, #122; an event chain may start at a service request, #121; `if:`/`unless:` on an endpoint, #85; `$(var …)` in a topic, service or action key, #83; the parser resolves `<log>` and an `$(eval)` that needs a builtin outside the safe set, #135; `max(…)` and `min(…)` in a contract value, so a bound reached by two routes is the larger of the two; a subscriber's min_rate above the derived rate is an error, like max_rate below it; each subscriber's publish age reported once; an unset launch configuration in an external producer's `source_latency` is unknown, reported as `publish-age-unbounded`, not `var-unset`; an external producer's `source_latency` read from the launch tree, a subscriber's publish age `max_publish_age` judged by walking upstream to the stamp's origin, `source_latency` at an origin, `outages`, a chain judged on its earliest route, lazy lets and no stale deviation under an item `if:` drops, a link bound read from the launch tree, linear reaction walk #78, routed chains #46/#47, a chain starts at the publication of its input #86, a path names the sampled inputs it reads #31/#120, a storing callback is a triggered hop, rates derived once). `planning_simulator.launch.xml` checks in about 20 s and `autoware.launch.xml` in about 40 s. Build from source on ROS 2 Humble:

```bash
git clone --recurse-submodules https://github.com/NEWSLabNTU/play_launch
cd play_launch
# cargo-ament-build >= 0.1.11 (0.1.9 cannot parse Rust edition 2024)
bash -c 'source /opt/ros/humble/setup.bash && \
  colcon build --symlink-install --cmake-args -DCMAKE_BUILD_TYPE=Release \
    --cargo-args --release \
    --packages-select play_launch_msgs play_launch_container play_launch --base-paths src'
just build-pyexec          # .launch.py support; Autoware 2.1.0 needs it
just build-interception    # only for runtime monitors (launch --enforce-rules)
```

Then, in this repository:

```bash
source /opt/ros/humble/setup.bash
source <play_launch>/install/setup.bash
source /opt/autoware/2.1.0/setup.bash
export PLAY_LAUNCH=<play_launch>/install/play_launch/lib/play_launch/play_launch
just check
```

Exit codes: 0 clean, 1 errors, 3 a contract file was refused (dropped whole).

## nano-ros (RTOS realizer)

The real-time compiler (RFC-0151) reads the same contracts plus a
`<stem>.system.<target>.yaml` platform file and its own `system.toml`
(WCET and timing profiles). Path names in our contracts are the join key for
WCET boundaries (`<node_fqn>/<path>`), so they are kept stable.

The safety island's platform file is
`autoware_launch/launch/autoware.system.zephyr.yaml` (the MRM handler and the
two MRM operators, docs/requirements/platform.md GAP-PLT-006). `just
check-island` judges the tree against it with play_launch (`--target zephyr`);
building and analysing an island image is nano-ros's, from the island's own
workspace.

## Autoware sources

```bash
git clone --depth 1 -b 2.1.0 https://github.com/autowarefoundation/autoware 2.1.0-ws
cd 2.1.0-ws && vcs import --shallow src < repositories/autoware.repos
```

Citations point into this tree; see [sources.md](sources.md).
