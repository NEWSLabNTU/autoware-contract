# Toolchain

## play_launch (Linux checker and realizer)

Needs play_launch main ≥ 2a9468b5 (linear reaction walk, #78), which embeds rlm
v0.3.48. Until rlm v0.3.49 is tagged, the rate-derivation fix (rlm 7384b7c) is
only on rlm main; without it a full check still finishes but runs slower. To get
it, add a `[patch."https://github.com/NEWSLabNTU/ros-launch-manifest.git"]` table
to play_launch's `.cargo/config.toml` pointing the six ros-launch-manifest-*
crates (check, model, derive, sched, types, rlx) at an rlm main checkout. With
both, `planning_simulator.launch.xml` checks in about 20 s and
`autoware.launch.xml` in about 40 s. Build from source on ROS 2 Humble:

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

## Autoware sources

```bash
git clone --depth 1 -b 2.1.0 https://github.com/autowarefoundation/autoware 2.1.0-ws
cd 2.1.0-ws && vcs import --shallow src < repositories/autoware.repos
```

Citations point into this tree; see [sources.md](sources.md).
