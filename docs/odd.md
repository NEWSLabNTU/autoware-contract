# Operational Design Domain

The speed a vehicle drives at, how hard it stops and how far it keeps from an
obstacle depend on the vehicle and the road, so the contracts do not write
them. They read them from the launch tree the deployment runs, and the checker
derives every speed-dependent requirement from what it reads. A deployment
changes its operating domain by its own parameter files; no contract edit and
no re-derivation by hand is needed.

## Where each value is read

| quantity | read from (node, parameter) | contract | sample value |
|---|---|---|---|
| top speed in autonomous mode | motion_velocity_planner `max_vel` | system `let: odd_speed`, command_gate `let: odd_speed` | 4.17 m/s |
| nominal stop deceleration | motion_velocity_planner `normal.min_acc` | system `let: nominal_decel` | -1.0 m/s^2 |
| nominal stop jerk | motion_velocity_planner `normal.min_jerk` | system `let: nominal_jerk` | -1.0 m/s^3 |
| obstacle stop margin | motion_velocity_planner `obstacle_stop.stop_planning.stop_margin` | system `let: stop_margin` | 5.0 m |
| obstacle chain's share of the margin | launch argument `obstacle_chain_margin_share` (no default; a deployment choice) | autoware `let: obstacle_budget` | 0.5 |
| LiDAR scan period | the sensor kit's top LiDAR driver `rotation_speed` (`/sensing/lidar/top/velodyne_ros_wrapper_node` in the sample kit) | autoware `let: scan_period`; the sensing and perception contracts that run beside the drivers | 600 rpm, 100 ms |
| LiDAR scan period, for nodes that also run without a LiDAR driver | launch argument `lidar_scan_period` (ms, no default; a sensor-kit fact the deployment passes) | the publish ages and silences of the obstacle cloud, the grid and the detections at the planners, AEB and the tracker (GAP-PER-003, GAP-PER-005, GAP-PLN-014, GAP-CTL-015) | 100 ms |
| emergency stop (MRM operator) | mrm_emergency_stop_operator `target_acceleration`, `target_jerk` | its settle | -2.5 m/s^2, -1.5 m/s^3 |
| comfortable stop (MRM operator) | mrm_comfortable_stop_operator `min_acceleration`, `min_jerk` | its settle | -1.0 m/s^2, -0.3 m/s^3 |
| gate fallback stop | vehicle_cmd_gate `emergency_acceleration` | command_gate `let: gate_decel` | -2.4 m/s^2 (step) |
| controller emergency stop | controller_node_exe `emergency_acc`, `emergency_jerk` | its settle | -5.0 m/s^2, -3.0 m/s^3 |

The motion_velocity_planner node is
`/planning/scenario_planning/lane_driving/motion_planning/motion_velocity_planner`;
`max_vel` and the nominal profile come from Autoware's common planning
parameters (AWF-SYS-037), the stop margin from obstacle_stop (AWF-SYS-038).

Why a launch argument for the scan period beside the driver read: the planners,
AEB and the tracker are also in `planning_simulator.launch.xml`'s tree, which
runs no LiDAR driver, so they cannot read `rotation_speed`. They read
`$(var lidar_scan_period) ms` instead, while the sensing and perception contracts
keep reading the driver. A deployment passes the period of the LiDAR its kit
runs (60 s / rotation_speed). Where a driver runs, the argument is checked
against each driver's rotation: the self crop box, the first subscriber of each
LiDAR's cloud, states `min_rate` and `max_rate` as `1 / lidar_scan_period`,
and the cloud's rate is derived from the driver's `rotation_speed`, so a period
off the rotation is a rate finding naming the LiDAR's `pointcloud_raw_ex`
(GAP-SEN-005, docs/deployment.md). A shorter one also shows in the publish-age
walk, which starts at the driver's `source_latency`, as `publish-age-exceeds`
at those consumers.

Why the planner's own limit and not a separate ODD number: the planner is what
holds the vehicle under that speed on the road. Reading it means a deployment
cannot raise its speed and keep an FTTI derived for a slower one. A deployment
whose ODD is slower than its planner limit lowers `max_vel`.

## What is derived

| requirement | derivation | sample result |
|---|---|---|
| GAP-SYS-001 FTTI of the system hazards | `rlm/vehicle.stop_ftti.rlx`: (d_nominal_stop(v) + stop_margin) / v | 3.774 s |
| GAP-SYS-008 emergency-stop settle | `rlm/vehicle.braking.rlx` (rlm's bundled extension) from the hazard's `entry_speed` | 2.501 s + 200 ms |
| GAP-SYS-009 comfortable-stop settle | vehicle.braking | 5.837 s + 330 ms |
| GAP-CTL-005 controller emergency settle | vehicle.braking | 1.67 s + 100 ms (AWF-CTL-045) |
| GAP-CTL-012 gate fallback settle | `odd_speed / gate_decel` in the contract | 1.74 s + 100 ms (AWF-CTL-045) |
| GAP-E2E-001 obstacle cloud to command | `stop_margin × share / odd_speed − (scan_period + 50 ms + 4 × hop_same_process + hop_same_host)` in the contract | 399.5 ms |

`play_launch check --explain` prints each derivation's trace (`ftti-derived`,
`settle-derived`) with the values it read, so a review of a deployment sees
its own numbers.

## What is still assumed

- Flat, dry road: no grade term and no friction limit in either extension. A
  deployment on grades adds them (a local extension, see docs/deployment.md).
- The actuation responses (100, 200, 330 ms) are Autoware's modelled delays,
  not the vehicle's: 100 ms is the PID longitudinal controller's
  `delay_compensation_time` (AWF-CTL-045), and
  200 ms and 330 ms are pipeline_latency_monitor offsets (AWF-SYS-039). A
  deployment replaces them with measured values (#25).
- Integrity (GAP-SYS-002, ASIL B) assumes urban driving at low speed with a
  safety operator; it is not derived from the speed and must be set from the
  deployment's own HARA.
