# End-to-end requirements register (E2E)

This register holds the end-to-end requirements of Autoware 2.1.0 (autoware_universe
0.53.2, autoware_launch 0.53.0): the event chains from the sensor data to the vehicle
command in `autoware_launch/launch/autoware.contract.yaml`, the contract of
`autoware.launch.xml`, which spans perception, planning and control. Subsystem
chains stay in their own registers and are inputs here: LiDAR to kinematic state
(GAP-LOC-006), trajectory and odometry to command (GAP-CTL-017), the MRM routes
(GAP-SYS-013). Citations use the names and versions of [../sources.md](../sources.md);
tagging rules are in [../provenance.md](../provenance.md). Every line number was re-read
in `~/repos/autoware/2.1.0-ws/src` and the documentation checkout at `e4a457b`.

Autoware states no end-to-end requirement. Its temporal performance metrics give
reference values and say they are not requirements (AWF-E2E-001); its response times for
perception and planning are "N/A" (AWF-E2E-002); its pipeline latency monitor reports
only above 1000 ms (AWF-SYS-030). Every bound below is therefore class 2. The
obstacle-to-command bound is not written as a number: the contract reads the
deployment's obstacle stop margin and ODD speed and the checker derives it
(docs/odd.md). Numbers quoted below are Autoware's sample configuration (planning
`max_vel` 4.17 m/s, AWF-SYS-037; `stop_margin` 5.0 m, AWF-SYS-038). `proposed` means
a HARA or a measurement (`play_launch measure`) on the target must confirm them.

## Class 1 — documented by Autoware

### AWF-E2E-001 — Autoware's temporal reference values are not requirements
- **Class:** 1 (AWF)
- **Applies to:** autoware_launch/launch/autoware.contract.yaml — header (why every chain bound is class 2)
- **Statement:** Autoware defines temporal performance metrics, not requirements; its reference values were observed in a 2023 simulation tutorial run, are not required values, and were not measured on Autoware 2.x.
- **Citation:** autoware-documentation@e4a457b:docs/tutorials/others/defining-temporal-performance-metrics.md:L21 "Then, this page specifically focuses on temporal performance metrics rather than requirements.", L60 "It is important to note that the reference value is not a required value", L64 "This page does not give values measured on Autoware 2.0.0."
- **Status:** adopted

### AWF-E2E-002 — top-level metrics: perception and planning response times are N/A, their rates 10 Hz
- **Class:** 1 (AWF)
- **Applies to:** autoware_launch/launch/autoware.contract.yaml — event_chains.{lidar_to_objects,objects_to_trajectory}.max_latency (input)
- **Statement:** The response time of the perception main body (AWOV-002) and from the start of planning to the trajectory's consumption in control (AWOV-010) have no reference value; detection reaches tracking at 10 Hz (AWOV-005), the trajectory is updated at 10 Hz (AWOV-011) and the control command at 33 Hz (AWOV-012).
- **Citation:** autoware-documentation@e4a457b:docs/tutorials/others/defining-temporal-performance-metrics.md:L85 "| AWOV-002 | **Response time** from CPA #0 to CPA #20 via CPA #18 | Response time in main body of Perception." (reference value "N/A"), L93 "| AWOV-010 | **Response time** from CPA #20 to CPA #23" (reference value "N/A"), L88 "Update rate of Detection result received by Tracking." (10 Hz), L94 "Update rate of Trajectory message from Planning." (10 Hz), L95 "Update rate of Control command." (33 Hz)
- **Status:** adopted

### AWF-E2E-003 — the tracker publishes on a 10 Hz cadence, delay-compensated to the publish time
- **Class:** 1 (AWF)
- **Applies to:** autoware_launch/launch/autoware.contract.yaml — event_chains.lidar_to_objects.max_latency (input)
- **Statement:** multi_object_tracker processes each detection on arrival but publishes on a timer (publish_on_timer, publish_rate 10 Hz, checked by a 100 Hz timer), with the objects predicted to the publish time (delay_compensation full). A detection processed just after a publish waits up to one 100 ms publish period.
- **Citation:** autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/object_recognition/tracking/multi_object_tracker/multi_object_tracker_node.param.yaml:L21 "publish_on_timer: true # {OVERRIDE}", L22 "publish_rate: 10.0", L28 "delay_compensation: full # {OVERRIDE}"; autoware_universe@0.53.2:perception/autoware_multi_object_tracker/src/multi_object_tracker_node.cpp:L296 "constexpr double timer_multiplier = 10.0;  // 10 times frequent for publish timing check"
- **Status:** adopted

### AWF-E2E-004 — planning runs at 10 Hz; the obstacle stop reads the objects it polls when a trajectory arrives
- **Class:** 1 (AWF)
- **Applies to:** autoware_launch/launch/autoware.contract.yaml — event_chains.objects_to_trajectory.max_latency (input)
- **Statement:** behavior_path_planner runs on a planning_hz = 10 Hz timer, which paces the lane-driving pipeline; motion_velocity_planner (which hosts the obstacle stop) runs once per input trajectory and reads the predicted objects and the obstacle cloud by polling. New objects are therefore read up to one planning cycle (100 ms) after they arrive.
- **Citation:** autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/lane_driving/behavior_planning/behavior_path_planner/behavior_path_planner.param.yaml:L10 "planning_hz: 10.0"; autoware_universe@0.53.2:planning/behavior_path_planner/autoware_behavior_path_planner/src/behavior_path_planner_node.cpp:L141-L144 "const auto planning_hz = declare_parameter<double>(\"planning_hz\");"; autoware_core@1.10.0:planning/motion_velocity_planner/autoware_motion_velocity_planner/src/node.cpp:L72-L73 "\"~/input/trajectory\", 1, std::bind(&MotionVelocityPlannerNode::on_trajectory, this, _1),"; autoware_core@1.10.0:planning/motion_velocity_planner/autoware_motion_velocity_planner/src/node.hpp:L71-L73 "autoware_utils_rclcpp::InterProcessPollingSubscriber<"
- **Status:** adopted

## Class 2 — missing from AWF

### GAP-E2E-001 — obstacle to command within the deployment's share of the stop margin at the ODD speed
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/autoware.contract.yaml — args.obstacle_chain_margin_share, let.{scan_period,cloud_age,obstacle_budget}, event_chains.lidar_to_control_cmd.max_latency
- **Statement:** From the first point of a LiDAR scan to `/control/command/control_cmd`: at most stop_margin × share / odd_speed. stop_margin and odd_speed are read from motion_velocity_planner (`obstacle_stop.stop_planning.stop_margin`, `max_vel`); share is the deployment's launch argument `obstacle_chain_margin_share`, with no default. The chain is stated from the concatenated cloud, so its bound is that less the cloud's publish age (GAP-SEN-006, the max_publish_age of its consumers since rlm v0.3.55: the scan period, the deployment's `lidar_scan_period` (tied to the LiDAR drivers' `rotation_speed` where they run, GAP-SEN-005; read from the top driver until #137), plus the per-LiDAR chains' 50 ms and the hops they cross, 4 × hop_same_process + hop_same_host, since #131). Sample deployment (share 0.5, 5.0 m, 4.17 m/s, 600 rpm, 10 ms hops): 599.5 − 200 = 399.5 ms.
- **Reason:** The obstacle stop plans its stop point stop_margin before the obstacle it sees and assumes braking starts now. Every millisecond between the cloud and the command that applies the stop is driven at up to odd_speed and comes out of that margin; with no bound the chain may consume all of it, and the vehicle stops at the obstacle. The deployment allots a share of the margin to the chain (ruling of 2026-12-19, #76: it depends on the vehicle, so it is a deployment parameter; Autoware states none and no standard gives one; the sample deployment uses 0.5); the rest is kept for what follows the command and is also not modelled by the planner: the actuation delay (Autoware's own 200 ms vehicle-interface offset, AWF-SYS-039: 0.83 m at 4.17 m/s), the localization error of the ego pose, and the brake's deviation from the planned profile. Autoware's own monitor allows 1000 ms from the tracker to the vehicle, its offsets included (AWF-SYS-030), which at 4.17 m/s is 4.17 m of the 5.0 m margin. Written as an expression of values read from the launch tree, so a faster ODD or a smaller margin tightens the bound by its parameter files (docs/odd.md). The scan's first point is where the obstacle is seen (the cloud's stamp, AWF-SEN-009), so the time from it to the concatenated cloud is driven toward the obstacle too and is charged here (#76). The segments GAP-E2E-002..004 allocate 250 ms + (290 ms + 3 × hop_same_host) + (40 ms + hop_same_host) from the cloud, 620 ms at the sample deployment; the sample leaves 399.5 ms, so it misses by 220.5 ms (590, 449.5 and 140.5 ms before #131 added the hops to the cloud's publish age and to the segments). That is a finding about the sample sensor kit, ODD and hop bounds, recorded as a deviation on the chain, not hidden by re-allocating the segments: perception and planning have no 220 ms to give without changing Autoware's 10 Hz cadences.
- **Inputs:** AWF-SYS-037 (max_vel), AWF-SYS-038 (stop_margin), AWF-SYS-039 (actuation offset), AWF-SYS-030 (Autoware's 1000 ms threshold), AWF-SEN-008 (scan period), AWF-SEN-009 (stamp at the first point), GAP-SEN-006, GAP-E2E-002, GAP-E2E-003, GAP-E2E-004
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (no end-to-end deadline in code; the pipeline latency monitor reports only above 1000 ms and does not start an MRM, GAP-SYS-018)

### GAP-E2E-002 — LiDAR to objects within 250 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/autoware.contract.yaml — event_chains.lidar_to_objects.max_latency
- **Statement:** From `/sensing/lidar/concatenated/pointcloud` to `/perception/object_recognition/objects`: at most 250 ms.
- **Reason:** Perception's share of GAP-E2E-001; Autoware has no response-time value for it (AWOV-002 "N/A", AWF-E2E-002). Arithmetic: detection (centerpoint and the clustering branch) within one 10 Hz LiDAR period, 100 ms, or it falls behind its input (AWOV-005, 10 Hz) + up to one tracker publish period, 100 ms (AWF-E2E-003) + tracking and map-based prediction, 50 ms = 250 ms. The tracker's delay compensation predicts tracked objects to the publish time; it does not make a newly appeared obstacle visible earlier, so the wait still counts.
- **Inputs:** AWF-E2E-002, AWF-E2E-003, GAP-E2E-001
- **Status:** proposed (confirm with `play_launch measure` once perception has contracts, #13)
- **Autoware 2.1.0 meets it:** unknown — measure

### GAP-E2E-003 — objects to trajectory within 290 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/autoware.contract.yaml — event_chains.objects_to_trajectory.max_latency = 290 ms + 3 × hop_same_host (320 ms in the sample)
- **Statement:** From `/perception/object_recognition/objects` to `/planning/trajectory` (planning_validator's output, the trajectory control reads): at most 290 ms + the three same_host hops of its route (320 ms at the sample deployment).
- **Reason:** Planning's share of GAP-E2E-001; Autoware has no response-time value for it (AWOV-010 "N/A", AWF-E2E-002). Arithmetic: up to one 10 Hz planning cycle before the objects are read (100 ms, AWF-E2E-004) + the lane-driving pipeline from behavior planning through path optimization, motion velocity planning, scenario selection, velocity smoothing and validation, 190 ms = 290 ms. Autoware's latency monitor charges planning 100 ms beyond what the validator reports (AWF-SYS-039), so 190 ms of work is less than twice that offset. The 290 ms are compute and waiting; the route crosses three hops that name a link (into the scenario selector, the velocity smoother and the validator, same_host), which the checker charges since #130 and the bound adds from the deployment since #131 (GAP-PLT-004, GAP-PLN-004).
- **Inputs:** AWF-E2E-002, AWF-E2E-004, AWF-SYS-039, GAP-E2E-001
- **Status:** proposed (confirm with `play_launch measure` once planning has contracts, #10)
- **Autoware 2.1.0 meets it:** unknown — measure

### GAP-E2E-004 — trajectory to command within 40 ms plus the planning-to-control hop, as the obstacle chain's control share
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/autoware.contract.yaml — event_chains.trajectory_to_control_cmd.max_latency = 40 ms + hop_same_host (50 ms in the sample)
- **Statement:** From `/planning/trajectory` to `/control/command/control_cmd`: at most 40 ms + hop_same_host (50 ms at the sample deployment) at the whole-system level.
- **Reason:** Control's share of GAP-E2E-001: control's own bound, 40 ms (GAP-CTL-017: one 30 ms control period of sampling + controller 7 ms + gate 2 ms + local hops) + the planning-to-control hop, read from the deployment (hop_same_host, GAP-PLT-004; a literal 10 ms before #131), which control's chain does not charge. Stated with the same ends as control.contract.yaml's trajectory_to_command, so `latency-bound-overflow` checks that the subsystem bound (40 ms) stays inside the system's allocation (40 ms + hop_same_host).
- **Inputs:** GAP-CTL-017, AWF-E2E-002 (AWOV-012, 33 Hz), GAP-E2E-001
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (as GAP-CTL-017)

## Class 3 — recommended

### REC-E2E-001 — set the pipeline latency monitor's threshold from the derived bound
- **Class:** 3 (recommended)
- **Applies to:** autoware_launch/launch/autoware.contract.yaml — event_chains.lidar_to_control_cmd (comment)
- **Statement:** Set pipeline_latency_monitor `latency_threshold_ms` to GAP-E2E-001's margin share at the ODD speed (stop_margin × share / odd_speed) plus the vehicle-interface offset the monitor adds itself (200 ms, AWF-SYS-039): 599.5 + 200 ≈ 800 ms at the sample deployment, instead of 1000 ms.
- **Reason:** The monitor is Autoware's only run-time view of the perception-to-control latency. At 1000 ms (AWF-SYS-030) it stays silent over a pipeline that already violates GAP-E2E-001, so the violation is visible only to an external measurement. Its span (tracker to control, plus fixed offsets) is not the contract's (cloud to command), so it is an early warning, not the check; the contract's runtime monitor (`max-latency-runtime`) is.
- **Inputs:** AWF-SYS-030, AWF-SYS-039, GAP-E2E-001
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — the threshold is 1000 ms; a parameter change in the deployment's autoware_launch config

## Notes: what `play_launch check` judges today (play_launch 2b268667, rlm v0.3.49)

- `lidar_to_control_cmd` and `lidar_to_objects` are declared only where sensing and
  perception are launched (`if: $(var launch_sensing) and $(var launch_perception)`):
  planning_simulator.launch.xml includes autoware.launch.xml with both false (its objects
  come from the simulator), where they used to be reported `chain-unrouted`.
- `mrm_request_to_mrm_state` (GAP-API-003, register api.md) is declared here because its
  ends lie in the AD API and the system's MRM handler; from the API scope its output was
  invisible. Since rlm v0.3.59 (#121) it starts at the server's take of the request and is
  judged (see GAP-API-003).
- GAP-E2E-001 starts at the concatenated cloud and takes the cloud's age (GAP-SEN-006, from
  the sensor kit's scan period) off its bound (#76): 399.5 ms at the sample deployment against
  the 620 ms of GAP-E2E-002..004. The chain is judged in gate mode AUTO (`in_mode`, rlm v0.3.59,
  #122), so the gate's EXTERNAL-mode forward_external is off its routes; its two findings are
  recorded as deviations on the sample deployment: 1104 ms (1030 ms of sampling, 1000 ms of it
  the planning validator's cloud read up to its 1.0 s latency_checker threshold, GAP-PLN-004,
  #128) and, without that wait, the 220.5 ms deficit of the segments (#76). Since rlm
  v0.3.55 the cloud's age is its publish age; since #131 it carries the hops the walk crosses
  (4 × hop_same_process + hop_same_host), 200 ms at the sample's unsourced 10 ms, and the chain
  takes all of it off.
