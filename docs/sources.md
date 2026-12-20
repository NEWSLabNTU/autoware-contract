# Sources and Version Pins

Every `[AWF-…]` citation in this repository names a source as
`<repo>@<version>:<path>:L<line>`. This file fixes what those names mean.

## Autoware 2.1.0

Meta-repository `autowarefoundation/autoware` tag `2.1.0`
(commit `468e13cddad1ec93a0ae6fe6e88a3e8e35d58b70`, released 2026-11-10),
`repositories/autoware.repos`. The installed binaries come from the
`autoware-full-2-1-0` Debian package (`/opt/autoware/2.1.0`).

| citation name | repository | path in workspace | version |
|---|---|---|---|
| `agnocast` | github.com/autowarefoundation/agnocast | `core/agnocast` | `2.4.1` |
| `autoware_msgs` | github.com/autowarefoundation/autoware_msgs | `core/autoware_msgs` | `1.13.0` |
| `autoware_adapi_msgs` | github.com/autowarefoundation/autoware_adapi_msgs | `core/autoware_adapi_msgs` | `1.9.2` |
| `autoware_internal_msgs` | github.com/autowarefoundation/autoware_internal_msgs | `core/autoware_internal_msgs` | `1.16.0` |
| `autoware_cmake` | github.com/autowarefoundation/autoware_cmake | `core/autoware_cmake` | `1.4.0` |
| `autoware_utils` | github.com/autowarefoundation/autoware_utils | `core/autoware_utils` | `1.11.0` |
| `autoware_lanelet2_extension` | github.com/autowarefoundation/autoware_lanelet2_extension | `core/autoware_lanelet2_extension` | `1.3.0` |
| `autoware_core` | github.com/autowarefoundation/autoware_core | `core/autoware_core` | `1.10.0` |
| `autoware_rviz_plugins` | github.com/autowarefoundation/autoware_rviz_plugins | `core/autoware_rviz_plugins` | `0.6.0` |
| `autoware_simple_planning_simulator` | github.com/autowarefoundation/autoware_simple_planning_simulator | `core/autoware_simple_planning_simulator` | `1.1.0` |
| `autoware_system_designer` | github.com/autowarefoundation/autoware_system_designer | `core/autoware_system_designer` | `v0.4.2` |
| `autoware_cuda` | github.com/autowarefoundation/autoware_cuda | `core/cuda/autoware_cuda` | `1.0.0` |
| `cuda_blackboard` | github.com/autowarefoundation/cuda_blackboard | `core/cuda/cuda_blackboard` | `0.5.0` |
| `negotiated` | github.com/osrf/negotiated | `core/cuda/negotiated` | `eac198b55dcd052af5988f0f174902913c5f20e7` |
| `autoware_universe` | github.com/autowarefoundation/autoware_universe | `universe/autoware_universe` | `0.53.2` |
| `tier4_autoware_msgs` | github.com/tier4/tier4_autoware_msgs | `universe/external/tier4_autoware_msgs` | `1.0.0-alpha` |
| `morai_msgs` | github.com/MORAI-Autonomous/MORAI-ROS2_morai_msgs | `universe/external/morai_msgs` | `e2e75fc1603a9798773e467a679edf68b448e705` |
| `muSSP` | github.com/tier4/muSSP | `universe/external/muSSP` | `c79e98fd5e658f4f90c06d93472faa977bc873b9` |
| `pointcloud_to_laserscan` | github.com/tier4/pointcloud_to_laserscan | `universe/external/pointcloud_to_laserscan` | `d969ec699f84fad827fbadfa3001c9c657482fbe` |
| `eagleye` | github.com/MapIV/eagleye | `universe/external/eagleye` | `575136ebba99892946d36d8398f228aee2136af0` |
| `rtklib_ros_bridge` | github.com/MapIV/rtklib_ros_bridge | `universe/external/rtklib_ros_bridge` | `ef094407bba4f475a8032972e0c60cbb939b51b8` |
| `llh_converter` | github.com/MapIV/llh_converter | `universe/external/llh_converter` | `4fc2a2e1bc9dcf3e6ab0a8085d8257168e160342` |
| `managed_transform_buffer` | github.com/autowarefoundation/managed_transform_buffer | `universe/external/managed_transform_buffer` | `0.3.0` |
| `autoware_launch` | github.com/autowarefoundation/autoware_launch | `launcher/autoware_launch` | `0.53.0` |
| `sensor_component_description` | github.com/tier4/sensor_component_description | `sensor_component/external/sensor_component_description` | `03ba094851ec90febfcfc0adb20b64b0e19df7a8` |
| `nebula` | github.com/tier4/nebula | `sensor_component/external/nebula` | `v1.2.0` |
| `sync_tooling_msgs` | github.com/tier4/sync_tooling_msgs | `sensor_component/external/sync_tooling_msgs` | `v0.2.11` |
| `transport_drivers` | github.com/autowarefoundation/transport_drivers | `sensor_component/transport_drivers` | `39ebd8afe1bb9760a6cd6272e428468480f6de90` |
| `ros2_socketcan` | github.com/autowarefoundation/ros2_socketcan | `sensor_component/ros2_socketcan` | `e39a814180b03f00a5692b6951a5d4e9f0463486` |

`autoware_universe` is pinned to `0.53.2` by the release while its
`package.xml` files and the installed binaries still say `0.53.0`; the
source at `0.53.2` is what citations point into.

Local checkout used for authoring: `~/repos/autoware/2.1.0-ws/src/<path>`.
A citation's `<path>` is relative to the repository root, not the workspace.

## Documentation and discussions

| citation name | source | version |
|---|---|---|
| `autoware-documentation` | github.com/autowarefoundation/autoware-documentation | `main@e4a457b` (2026-12-08) |
| GitHub issue / PR / discussion | cited by full URL | as of the date in the register entry |

## Contract toolchain

| tool | role | version |
|---|---|---|
| ros-launch-manifest (rlm) | grammar, single-file checker, scheduling mappers | `v0.3.61` |
| play_launch | Linux realizer: `check`, `launch`, runtime monitors, `measure` | main ≥ `1a87cccb` (rlm v0.3.61) |
| nano-ros | RTOS realizer, real-time compiler (RFC-0151) | `origin/main` (reads rlm v0.3.43; the v0.3.44 timer-reaction rule K34 is not yet consumed) |
