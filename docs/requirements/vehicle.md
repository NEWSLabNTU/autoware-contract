# Vehicle interface requirements (VEH)

This register holds the requirements on the boundary between Autoware 2.1.0 and
the vehicle, and on the first Autoware node behind it. The default real-vehicle
launch (`sample_vehicle`) runs no vehicle interface node, so the drive-by-wire
side is declared external in
`sample_vehicle_launch/launch/vehicle_interface.contract.yaml`: what the vehicle
must do with the commands, and what status it must deliver, are stated there and
on the Autoware subscribers that read the status. Citations use the names and
versions of [../sources.md](../sources.md); the tagging rules are in
[../provenance.md](../provenance.md). Numbers in class 2 and 3 entries are ours and
carry their derivation; `proposed` means a HARA or a measurement on the target
vehicle must confirm them.

Entries marked **(simulator-only)** (AWF-VEH-015..026, GAP-VEH-010/011, REC-VEH-003)
hold for `planning_simulator.launch.xml`, where `autoware_simple_planning_simulator` stands
in for the vehicle interface (and, in `full_motion`, for localization) and dummy
publishers stand in for detection, traffic light recognition and the doors. They state
what the simulator does and what it must do so that the planning simulator exercises the
stack under the vehicle's requirements; none of them applies to a vehicle.

## Class 1 — documented by Autoware

### AWF-VEH-001 — the vehicle interface I/O set
- **Class:** 1 (AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — topics, services
- **Statement:** The vehicle interface consumes `/control/command/{control,gear,hazard_lights,turn_indicators}_cmd` and the `/control/control_mode_request` service, and publishes `/vehicle/status/{control_mode,gear_status,hazard_lights_status,steering_status,turn_indicators_status,velocity_status}` (actuation status, battery and doors optional).
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/vehicle-interface.md:L40 "`/control/control_mode_request` (service)"; same file:L60 "`/vehicle/status/velocity_status`"
- **Status:** adopted

### AWF-VEH-002 — status QoS: depth 1, reliable, volatile
- **Class:** 1 (AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — topics./vehicle/status/*.qos
- **Statement:** Every status topic of the vehicle interface is depth 1, reliable, volatile.
- **Citation:** autoware_core@1.10.0:common/autoware_component_interface_specs/include/autoware/component_interface_specs/vehicle.hpp:L39-L41 "static constexpr size_t depth = 1;" (velocity); L49 steering, L58 gear, L67 turn indicators, L76 hazard lights, L85 control mode "static constexpr auto reliability = RMW_QOS_POLICY_RELIABILITY_RELIABLE;"
- **Status:** adopted

### AWF-VEH-003 — status design rate 10 Hz, no rate in the spec
- **Class:** 1 (AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — header (reference for GAP-VEH-002)
- **Statement:** The interface list gives 10 Hz as the design rate of velocity and steering status; the spec package defines no rate.
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/vehicle-status-velocity-status.md:L7 "rate: 10 (design value)"; autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/vehicle/index.md:L108 "The real rate depends on the vehicle interface."
- **Status:** adopted

### AWF-VEH-004 — the AWF sample vehicle-interface design publishes all status at 50 Hz
- **Class:** 1 (AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — header (reference for GAP-VEH-002)
- **Statement:** The system-designer description of the sample vehicle interface reports every status topic from one 50 Hz process.
- **Citation:** autoware_launch@0.53.0:vehicle/sample_vehicle_launch/sample_vehicle_launch/design/node/SampleVehicleInterface.node.yaml:L66 "- periodic: 50 # Hz"
- **Status:** adopted

### AWF-VEH-005 — steering consumers do not check the age of the status
- **Class:** 1 (AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — header (reason for GAP-VEH-003)
- **Statement:** The controller and the command gate read the latest steering angle and do not check its age.
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/vehicle-status-steering-status.md:L23 "read the latest steering angle and do not check its age."
- **Status:** adopted

### AWF-VEH-006 — control command at about 33 Hz (ctrl_period 0.03 s)
- **Class:** 1 (AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — header (input of GAP-VEH-001)
- **Statement:** The controller computes a command every `ctrl_period` = 0.03 s and the gate forwards it at once, so control_cmd arrives at about 33 Hz.
- **Citation:** autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/trajectory_follower/trajectory_follower_node.param.yaml:L20 "ctrl_period: 0.03"; autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/control-command-control-cmd.md:L7 "rate: 33"
- **Status:** adopted

### AWF-VEH-007 — command timeout leads to an emergency stop (no number)
- **Class:** 1 (AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — topics./control/command/control_cmd.external
- **Statement:** The vehicle executes an emergency stop when commands stop arriving; AWF gives no time.
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/control-command-control-cmd.md:L43 "Command Timeout: If the command is not sent frequently enough to control the current vehicle speed, the vehicle executes an emergency stop."
- **Status:** adopted

### AWF-VEH-008 — command QoS: depth 1, reliable, volatile (spec); the gate publishes transient_local
- **Class:** 1 (AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — topics./control/command/* (comment; QoS left to the gate's contract)
- **Statement:** The spec defines control_cmd as depth 1, reliable, volatile; AWF documents that the default gate publishes it transient_local and leaves compatibility to the integrator.
- **Citation:** autoware_core@1.10.0:common/autoware_component_interface_specs/include/autoware/component_interface_specs/control.hpp:L37-L39 "static constexpr size_t depth = 1;"; autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/control-command-control-cmd.md:L27 "defines this topic with `volatile` durability"
- **Status:** adopted

### AWF-VEH-009 — status stamp is the receive time or the hardware (VCU) time
- **Class:** 1 (AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — header (input of GAP-VEH-005)
- **Statement:** A status `stamp` is the time the status was received or the hardware time; for periodic publication the latest time.
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/vehicle-status-control-mode.md:L49 "The `stamp` field is the status received time or hardware time such as VCU."
- **Status:** adopted

### AWF-VEH-010 — VelocityReport frame must be base_link (code-derived)
- **Class:** 1 (AWF)
- **Applies to:** autoware_vehicle_velocity_converter/launch/vehicle_velocity_converter.contract.yaml — header
- **Statement:** vehicle_velocity_converter copies the report header into the twist, and gyro_odometer drops both of its input queues when the twist frame differs from the transformed IMU frame (`output_frame: base_link`). The interface page does not say so.
- **Citation:** autoware_core@1.10.0:sensing/autoware_vehicle_velocity_converter/src/vehicle_velocity_converter.cpp:L33 "twist_with_covariance_msg.header = msg.header;"; autoware_core@1.10.0:localization/autoware_gyro_odometer/src/gyro_odometer.cpp:L124 "vehicle_twist_queue_.front().header.frame_id == gyro_queue_.front().header.frame_id;"
- **Status:** adopted

### AWF-VEH-011 — the only in-Autoware status detectors are 5 Hz / 1 Hz rate monitors
- **Class:** 1 (AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — header (reason for GAP-VEH-001/002)
- **Statement:** `topic_state_monitor` warns below 5 Hz and errors below 1 Hz or after 1.0 s of silence, for velocity and steering status only.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/component_state_monitor/topics.yaml:L140-L142 "warn_rate: 5.0"; same file:L153-L155 "timeout: 1.0"
- **Status:** adopted

### AWF-VEH-012 — the default real-vehicle launch runs no vehicle interface node
- **Class:** 1 (AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — header (why every vehicle topic is external)
- **Statement:** `sample_vehicle_launch` includes nothing in `vehicle_interface.launch.xml`; the real interface comes with the vehicle model.
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/vehicle/index.md:L33 "`sample_vehicle_launch` runs no vehicle interface node."
- **Status:** adopted

### AWF-VEH-013 — vehicle_velocity_converter QoS
- **Class:** 1 (AWF)
- **Applies to:** autoware_vehicle_velocity_converter/launch/vehicle_velocity_converter.contract.yaml — nodes.autoware_vehicle_velocity_converter_node.{sub,pub}.*.qos
- **Statement:** The converter subscribes `velocity_status` and publishes `twist_with_covariance` with `rclcpp::QoS{10}` (reliable, keep-last 10).
- **Citation:** autoware_core@1.10.0:sensing/autoware_vehicle_velocity_converter/src/vehicle_velocity_converter_node.cpp:L29 "\"velocity_status\", rclcpp::QoS{10},"; same file:L34 "\"twist_with_covariance\", rclcpp::QoS{10});"
- **Status:** adopted

### AWF-VEH-014 — response speed is a non-goal of the AWF vehicle design
- **Class:** 1 (AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — header (reason for GAP-VEH-007)
- **Statement:** The vehicle component design defines neither response accuracy nor response speed.
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/vehicle/index.md:L18 "- This design does not define the response speed."
- **Status:** adopted

### AWF-VEH-015 — (simulator-only) the simple planning simulator is the vehicle interface, and in full_motion localization too
- **Class:** 1 (AWF)
- **Scope:** simulator-only (planning_simulator.launch.xml)
- **Applies to:** autoware_simple_planning_simulator/launch/simple_planning_simulator.contract.yaml — header, topics, services
- **Statement:** In the planning simulator one node takes `/control/command/{control,gear,turn_indicators,hazard_lights}_cmd`, serves `/control/control_mode_request` and publishes `/vehicle/status/{velocity,steering,gear,turn_indicators,hazard_lights}_status` and `/vehicle/status/control_mode`. With `motion_publish_mode: full_motion` (the default, localization not launched) it also publishes `/localization/kinematic_state`, `/localization/acceleration` and the map->base_link `/tf`; with `pose_only` it publishes the pose for the localization modules instead.
- **Citation:** autoware_simple_planning_simulator@1.1.0:autoware_simple_planning_simulator/launch/simple_planning_simulator.launch.py:L46 "(\"input/ackermann_control_command\", \"/control/command/control_cmd\"),", L55 "(\"input/control_mode_request\", \"/control/control_mode_request\"),", L56 "(\"output/twist\", \"/vehicle/status/velocity_status\"),", L75-L79 "elif LaunchConfiguration(\"motion_publish_mode\").perform(context) == \"full_motion\":" ... "(\"output/odometry\", \"/localization/kinematic_state\"),"; autoware_launch@0.53.0:tier4_universe_launch/tier4_simulator_launch/launch/simulator.launch.xml:L126 "<let name=\"motion_publish_mode\" value=\"full_motion\" unless=..."
- **Status:** adopted

### AWF-VEH-016 — (simulator-only) simulator QoS: depth 1 in and out, the vector map latched depth 10
- **Class:** 1 (AWF)
- **Scope:** simulator-only
- **Applies to:** autoware_simple_planning_simulator/launch/simple_planning_simulator.contract.yaml — sub.*.qos, pub.*.qos
- **Statement:** Every command and state input is `QoS{1}` (reliable, volatile); every output, `/tf` included, is `QoS{1}`; the vector map is `QoS(10).transient_local()`.
- **Citation:** autoware_simple_planning_simulator@1.1.0:autoware_simple_planning_simulator/src/simple_planning_simulator/simple_planning_simulator_core.cpp:L113-L114 "\"input/vector_map\", rclcpp::QoS(10).transient_local(),", L158-L160 "\"input/ackermann_control_command\", QoS{1},", L163-L177 "create_publisher<ControlModeReport>(\"output/control_mode_report\", QoS{1});" ... "pub_tf_ = create_publisher<tf2_msgs::msg::TFMessage>(\"/tf\", QoS{1});"
- **Status:** adopted

### AWF-VEH-017 — (simulator-only) one 25 ms timer integrates the model and publishes every status
- **Class:** 1 (AWF)
- **Scope:** simulator-only
- **Applies to:** autoware_simple_planning_simulator/launch/simple_planning_simulator.contract.yaml — paths.simulate.trigger, sub.*.sampled, pub.{odometry,acceleration}.source_latency = 0 ms (stamped at publication)
- **Statement:** The input callbacks only store the latest message; a timer of `timer_sampling_time_ms` = 25 ms (40 Hz) integrates the vehicle model with the stored command and publishes odometry, pose, velocity, acceleration, IMU, control mode, gear, turn indicators, hazard lights, `/tf` and steering, each stamped with the publish time. Before an initial pose arrives it publishes only the control mode.
- **Citation:** autoware_launch@0.53.0:vehicle/sample_vehicle_launch/sample_vehicle_description/config/simulator_model.param.yaml:L7 "timer_sampling_time_ms: 25"; autoware_simple_planning_simulator@1.1.0:autoware_simple_planning_simulator/src/simple_planning_simulator/simple_planning_simulator_core.cpp:L186-L189 "on_timer_ = rclcpp::create_timer(", L455-L458 "if (!is_initialized_) {" "publish_control_mode_report();", L505-L519 "publish_odometry(current_odometry_);" ... "publish_steering(current_steer_);", L822 "msg.header.stamp = get_clock()->now();"
- **Status:** adopted

### AWF-VEH-018 — (simulator-only) the control-mode request is answered inline
- **Class:** 1 (AWF)
- **Scope:** simulator-only
- **Applies to:** autoware_simple_planning_simulator/launch/simple_planning_simulator.contract.yaml — srv.control_mode_request (input of GAP-VEH-010)
- **Statement:** The simulator serves `/control/control_mode_request`: MANUAL and AUTONOMOUS set the mode at once and succeed, any other mode fails; the next tick applies it.
- **Citation:** autoware_simple_planning_simulator@1.1.0:autoware_simple_planning_simulator/src/simple_planning_simulator/simple_planning_simulator_core.cpp:L138-L140 "srv_mode_req_ = create_service<ControlModeCommand>(", L674-L679 "if (m == ControlModeCommand::Request::MANUAL) {" ... "response->success = true;"
- **Status:** adopted

### AWF-VEH-019 — (simulator-only) the simulator has no command timeout
- **Class:** 1 (AWF)
- **Scope:** simulator-only
- **Applies to:** autoware_simple_planning_simulator/launch/simple_planning_simulator.contract.yaml — sub.ackermann_control_command, header (input of REC-VEH-003)
- **Statement:** The control command callback stores the message and every tick applies the stored command, however old: when the command stops, the simulated vehicle keeps its last acceleration and steering.
- **Citation:** autoware_simple_planning_simulator@1.1.0:autoware_simple_planning_simulator/src/simple_planning_simulator/simple_planning_simulator_core.cpp:L158-L160 "[this](const Control::ConstSharedPtr msg) { current_input_command_ = *msg; });", L471-L473 "if (current_control_mode_.mode == ControlModeReport::AUTONOMOUS) {" ... "set_input(current_input_command_, acc_by_slope);"
- **Status:** adopted

### AWF-VEH-020 — (simulator-only) dummy perception: a 100 ms timer, latched depth-1 outputs
- **Class:** 1 (AWF)
- **Scope:** simulator-only
- **Applies to:** autoware_dummy_perception_publisher/launch/dummy_perception_publisher.contract.yaml — sub, pub, paths.publish
- **Statement:** `dummy_perception_publisher` publishes the detected objects and the obstacle point cloud from a 100 ms timer with `QoS{1}.transient_local()`; it keeps the RViz objects and the predicted objects from queues of 100. The timer waits up to 0.5 s for the map->base_link TF at the current time and returns for 5 s after a missing TF.
- **Citation:** autoware_simple_planning_simulator@1.1.0:autoware_dummy_perception_publisher/src/node.cpp:L89-L93 "rclcpp::QoS qos{1};" "qos.transient_local();", L94-L95 "\"input/object\", 100,", L102-L103 "timer_ = rclcpp::create_timer(" "this, get_clock(), 100ms,", L143-L144 "if ((this->now() - failed_tf_time).seconds() < 5.0) {", L156-L157 "ros_base_link2map = tf_buffer_.lookupTransform(" "/*target*/ \"base_link\", /*src*/ \"map\", current_time, rclcpp::Duration::from_seconds(0.5));"; autoware_simple_planning_simulator@1.1.0:autoware_dummy_perception_publisher/src/predicted_object_movement_plugin.cpp:L67-L68 "\"input/predicted_objects\", 100,"
- **Status:** adopted

### AWF-VEH-021 — (simulator-only) dummy traffic lights: a 10 Hz timer that takes its inputs
- **Class:** 1 (AWF)
- **Scope:** simulator-only
- **Applies to:** autoware_dummy_traffic_light_publisher/launch/dummy_traffic_light_publisher.contract.yaml — sub, pub, paths.publish
- **Statement:** `dummy_traffic_light_publisher` publishes the traffic signals from a `publish_rate` = 10 Hz timer with `QoS(1)`; the vector map (latched) and the manual signals are taken inside the timer from subscriptions without callbacks.
- **Citation:** autoware_universe@0.53.2:simulator/autoware_dummy_traffic_light_publisher/config/dummy_traffic_light_publisher.param.yaml:L4 "publish_rate: 10.0  # Hz"; autoware_universe@0.53.2:simulator/autoware_dummy_traffic_light_publisher/src/dummy_traffic_light_publisher_node.cpp:L92 "// Pub/Sub/Timer (subscriptions use take() in onTimer instead of callbacks)", L93-L94 "\"~/output/traffic_signals\", rclcpp::QoS(1));", L103-L104 "\"~/input/vector_map\", rclcpp::QoS{1}.transient_local(),", L107-L108 "\"~/input/traffic_signals\", rclcpp::QoS(1),"
- **Status:** adopted

### AWF-VEH-022 — (simulator-only) door simulator: two services, a 5 Hz latched status
- **Class:** 1 (AWF)
- **Scope:** simulator-only
- **Applies to:** autoware_vehicle_door_simulator/launch/vehicle_door_simulator.contract.yaml — srv, pub, paths.publish
- **Statement:** The door simulator serves the door command and layout services and publishes the door status `QoS(1).transient_local()` from a 5 Hz timer.
- **Citation:** autoware_universe@0.53.2:simulator/autoware_vehicle_door_simulator/src/dummy_doors.cpp:L27-L30 "srv_command_ = create_service<SetDoorCommand>(" ... "\"~/doors/layout\"", L32-L33 "create_publisher<DoorStatusArray>(\"~/doors/status\", rclcpp::QoS(1).transient_local());", L35-L36 "const auto period = rclcpp::Rate(5.0).period();"
- **Status:** adopted

### AWF-VEH-023 — (simulator-only) laserscan-based occupancy grid: virtual scan, exact-time join, sensor-data QoS
- **Class:** 1 (AWF)
- **Scope:** simulator-only (in this tree; the vehicle tree uses the pointcloud-based grid, AWF-PER-005)
- **Applies to:** autoware_probabilistic_occupancy_grid_map/launch/laserscan_based_occupancy_grid_map.contract.yaml — sub, pub, paths (`sync: { policy: exact }` on paths.update; since rlm v0.3.61, #124, sync-feasibility judges an exact join by its common source, so the former deviation is gone)
- **Statement:** `pointcloud_to_laserscan` turns the obstacle cloud into a virtual scan (sensor-data QoS in and out; it subscribes only while the scan has a subscriber); the grid node joins the scan and the obstacle cloud with an exact-time synchronizer (keep-last 1, sensor-data QoS) and publishes the grid depth 1. The scan carries the cloud's header, so every scan has the cloud it was made from at the identical stamp: the exact-time join needs equal stamps, not a window spanning the input period.
- **Citation:** pointcloud_to_laserscan@d969ec699f84fad827fbadfa3001c9c657482fbe:src/pointcloud_to_laserscan_node.cpp:L215 "scan_msg->header = cloud_msg->header;", L146-L149 "\"~/output/laserscan\", rclcpp::SensorDataQoS());", L190-L197 "if (subscription_count > 0) {" ... "qos.keep_last(input_queue_size_);"; autoware_universe@0.53.2:perception/autoware_probabilistic_occupancy_grid_map/src/laserscan_based_occupancy_grid_map/laserscan_based_occupancy_grid_map_node.cpp:L64-L65 "this, \"~/input/laserscan\", rclcpp::SensorDataQoS{}.keep_last(1).get_rmw_qos_profile());", L78-L79 "sync_ptr_ =" "std::make_shared<Sync>(SyncPolicy(3), laserscan_sub_, obstacle_pointcloud_sub_, passthrough_);", L88 "create_publisher<OccupancyGrid>(\"~/output/occupancy_grid_map\", 1);"; laserscan_based_occupancy_grid_map_node.hpp:L85 "using SyncPolicy = message_filters::sync_policies::ExactTime<LaserScan, PointCloud2, PointCloud2>;"
- **Status:** adopted

### AWF-VEH-024 — (simulator-only) dummy diag publisher: fixed diagnostics on an update_rate timer
- **Class:** 1 (AWF)
- **Scope:** simulator-only
- **Applies to:** autoware_dummy_diag_publisher/launch/dummy_diag_publisher_node.contract.yaml — pub.diagnostics.qos, paths.publish.trigger
- **Statement:** `dummy_diag_publisher` (planning simulator only: `launch_dummy_diag_publisher` is true there, false in autoware.launch.xml) has no input. On a timer at `update_rate` (10 Hz, the launch default; no parameter file sets it) it publishes one `DiagnosticArray` on `/diagnostics` with `QoS(1)` (reliable, volatile, depth 1), stamped now, hardware_id `dummy_diag`, one status per active `required_diags` entry (OK unless configured or set by a parameter at run time). autoware_launch's list fakes the diagnostics of the monitors the planning simulator does not launch: the point cloud map topic monitor, NDT scan matching, the localization error monitor, the EKF, the pose topic monitor and the obstacle point cloud topic monitor.
- **Citation:**
  - autoware_universe@0.53.2:simulator/autoware_dummy_diag_publisher/src/dummy_diag_publisher_core.cpp:L208 "update_rate_ = this->get_parameter_or(\"update_rate\", 10.0);", L217-L219 "const auto period_ns = rclcpp::Rate(update_rate_).period();" "timer_ = rclcpp::create_timer(", L222 "pub_ = create_publisher<diagnostic_msgs::msg::DiagnosticArray>(\"/diagnostics\", rclcpp::QoS(1));", L128-L139 "if (e.is_active) {" ... "array.header.stamp = this->now();" "pub_->publish(array);"
  - autoware_universe@0.53.2:simulator/autoware_dummy_diag_publisher/launch/dummy_diag_publisher.launch.xml:L4 "<arg name=\"update_rate\" default=\"10.0\"/>"; dummy_diag_publisher_node.launch.xml:L10 "<param name=\"update_rate\" value=\"$(var update_rate)\"/>"
  - autoware_launch@0.53.0:autoware_launch/launch/planning_simulator.launch.xml:L22 "<arg name=\"launch_dummy_diag_publisher\" default=\"true\" description=\"launch dummy diag publisher\"/>"; autoware_launch@0.53.0:autoware_launch/launch/autoware.launch.xml:L40 "<arg name=\"launch_dummy_diag_publisher\" default=\"false\" description=\"launch dummy diag publisher\"/>"
  - autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/dummy_diag_publisher.param.yaml:L19 "\"topic_state_monitor_pointcloud_map: map_topic_status\": default", L23 "\"ndt_scan_matcher: scan_matching_status\": default", L26, L29, L32, L36
- **Status:** adopted

### AWF-VEH-025 — (simulator-only) the simulator's manual-driving and engage inputs have no publisher in the launch tree
- **Class:** 1 (AWF)
- **Scope:** simulator-only
- **Applies to:** autoware_simple_planning_simulator/launch/simple_planning_simulator.contract.yaml — topics./vehicle/command/manual_control_cmd, /vehicle/command/manual_gear_command, /vehicle/engage (external: pub)
- **Statement:** The simulator subscribes `/vehicle/command/manual_control_cmd`, `/vehicle/command/manual_gear_command` and `/vehicle/engage` (the vehicle's driver controls), and no node of planning_simulator.launch.xml or autoware.launch.xml publishes them. In Autoware 2.1.0 the manual control command comes from tools started by hand (`simple_trajectory_follower.launch.xml` remaps its output there), engage from the joystick controller; nothing publishes the manual gear. The simulator starts engaged without any engage message (`initial_engage_state`, true in the planning simulator).
- **Citation:**
  - autoware_simple_planning_simulator@1.1.0:autoware_simple_planning_simulator/launch/simple_planning_simulator.launch.py:L48 "(\"input/manual_ackermann_control_command\", \"/vehicle/command/manual_control_cmd\"),", L50 "(\"input/manual_gear_command\", \"/vehicle/command/manual_gear_command\"),", L54 "(\"input/engage\", \"/vehicle/engage\"),", L97 "\"initial_engage_state\": LaunchConfiguration(\"initial_engage_state\"),"
  - autoware_simple_planning_simulator@1.1.0:autoware_simple_planning_simulator/src/simple_planning_simulator/simple_planning_simulator_core.cpp:L105 "simulate_motion_ = declare_parameter<bool>(\"initial_engage_state\");"
  - autoware_universe@0.53.2:control/autoware_trajectory_follower_node/launch/simple_trajectory_follower.launch.xml:L11 "<remap from=\"~/output/control_cmd\" to=\"/vehicle/command/manual_control_cmd\"/>"
  - autoware_universe@0.53.2:control/autoware_joy_controller/launch/joy_controller.launch.xml:L13 "<arg name=\"output_vehicle_engage\" default=\"/vehicle/engage\"/>"
  - autoware_launch@0.53.0:autoware_launch/launch/planning_simulator.launch.xml:L24 "<arg name=\"initial_engage_state\" default=\"true\" description=\"/vehicle/engage state after starting Autoware\"/>"
- **Status:** adopted

### AWF-VEH-026 — (simulator-only) outputs nobody in the planning simulator reads
- **Class:** 1 (AWF)
- **Scope:** simulator-only
- **Applies to:** autoware_simple_planning_simulator/launch/simple_planning_simulator.contract.yaml — topics./vehicle/status/actuation_status and /simulation/debug/localization/pose_estimator/pose_with_covariance (external: sub), deviations (topics./control/command/emergency_cmd)
- **Statement:** Three planning-simulator topics have a publisher and no subscriber in the tree. (1) `/vehicle/status/actuation_status`: the simulator creates the publisher always but publishes only for the ACTUATION_CMD vehicle models (not the sample vehicle's), and no node of Autoware 2.1.0 subscribes it (calibration and logging tools only). (2) `/simulation/debug/localization/pose_estimator/pose_with_covariance`: in full_motion the simulator's pose is remapped to this debug name; RViz shows the NDT name. (3) `/control/command/emergency_cmd`: the command gate publishes it for the vehicle interface; the planning simulator launches no vehicle interface (`launch_vehicle_interface` false with `vehicle_simulation`) and the simulator that stands in for it subscribes no emergency command. Autoware leaves (3) dangling in this tree; it is kept as a deviation.
- **Citation:**
  - autoware_simple_planning_simulator@1.1.0:autoware_simple_planning_simulator/src/simple_planning_simulator/simple_planning_simulator_core.cpp:L176-L177 "pub_actuation_status_ =" "create_publisher<ActuationReportStamped>(\"output/actuation_status\", QoS{1});", L521-L523 "if (vehicle_model_ptr_->shouldPublishActuationStatus()) {" "publish_actuation_status();"; L113-L160 (its subscriptions: no emergency command)
  - autoware_simple_planning_simulator@1.1.0:autoware_simple_planning_simulator/launch/simple_planning_simulator.launch.py:L63 "(\"output/actuation_status\", \"/vehicle/status/actuation_status\"),", L75-L82 "elif LaunchConfiguration(\"motion_publish_mode\").perform(context) == \"full_motion\":" ... "\"/simulation/debug/localization/pose_estimator/pose_with_covariance\","
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L68 "create_publisher<VehicleEmergencyStamped>(\"output/vehicle_cmd_emergency\", durable_qos);"
  - autoware_launch@0.53.0:autoware_launch/launch/planning_simulator.launch.xml:L59 "<let name=\"launch_vehicle_interface\" value=\"false\" if=\"$(var vehicle_simulation)\"/>"
- **Status:** adopted (emergency_cmd kept as a deviation: unread in the planning simulator)

### AWF-VEH-027 — the steering offset the controller reads comes from a calibration tool neither tree launches
- **Class:** 1 (AWF)
- **Applies to:** tier4_vehicle_launch/launch/vehicle.contract.yaml — topics./vehicle/calibration/steer_offset_estimator/steering_offset_update (external: pub)
- **Statement:** The trajectory follower subscribes `/vehicle/calibration/steer_offset_estimator/steering_offset_update` (latched, depth 1). Its producer is `autoware_steer_offset_estimator` (`~/output/steering_offset_update`, latched), a vehicle calibration tool with its own launch file that neither autoware.launch.xml nor planning_simulator.launch.xml includes; without it the controller keeps its configured offset.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_launch/launch/trajectory_follower/trajectory_follower.launch.xml:L14 "<arg name=\"input/steering_offset_update\" default=\"/vehicle/calibration/steer_offset_estimator/steering_offset_update\"/>"
  - autoware_universe@0.53.2:control/autoware_trajectory_follower_node/src/controller_node.cpp:L111 "\"~/input/steering_offset_update\", rclcpp::QoS{1}.transient_local(),"
  - autoware_universe@0.53.2:vehicle/autoware_steer_offset_estimator/src/node.cpp:L69-L70 "pub_steer_offset_update_ = this->create_publisher<Float32Stamped>(" "\"~/output/steering_offset_update\", rclcpp::QoS{1}.transient_local());"; autoware_universe@0.53.2:vehicle/autoware_steer_offset_estimator/launch/steer_offset_estimator.launch.xml:L24 "<remap from=\"~/output/steering_offset_update\" to=\"~/steering_offset_update\"/>"
- **Status:** adopted

## Class 2 — missing from AWF

### AWF-VEH-028 — the simulator entries run no vehicle interface; the simulator or the log is the plant side
- **Class:** 1 (AWF)
- **Applies to:** autoware_launch/launch/e2e_simulator.contract.yaml — topics (commands, status), services./control/control_mode_request; autoware_launch/launch/logging_simulator.contract.yaml — topics (status), services./control/control_mode_request, deviations (commands)
- **Statement:** Both simulator entries default `launch_vehicle_interface` to false. In the e2e simulator AWSIM (the default `simulator_type`) needs no interface node because it publishes the Autoware messages itself, so it takes the commands, publishes the status and serves the control-mode request where the vehicle interface would. The logging simulator replays a recorded log in `system_run_mode` logging_simulation: the status comes from the log and nothing takes the commands. In every entry the control-mode request is served outside Autoware: the component interface spec defines it as a control/system -> vehicle request, so its client (the operation mode transition manager) is internal and its server is the vehicle side (the vehicle interface, AWSIM, or whatever runs beside a replay).
- **Citation:** autoware_launch@0.53.0:autoware_launch/launch/e2e_simulator.launch.xml:L32 "<arg name=\"launch_vehicle_interface\" default=\"false\"/>"; same file:L45 "<!-- AWSIM does not require a simulator interface since it publishes autoware_msgs directly -->"; autoware_launch@0.53.0:autoware_launch/launch/logging_simulator.launch.xml:L27 "<arg name=\"launch_vehicle_interface\" default=\"false\"/>"; same file:L65 "<arg name=\"system_run_mode\" value=\"logging_simulation\"/>"; autoware_core@1.10.0:common/autoware_component_interface_specs/include/autoware/component_interface_specs/control.hpp:L78-L81 "struct ControlModeRequest  // new - control/system->vehicle control-mode request" ... "static constexpr char name[] = \"/control/control_mode_request\";"
- **Status:** adopted

### AWF-VEH-029 — the CARLA bridge: one synchronous loop per CARLA tick, sensors gated on whole ticks
- **Class:** 1 (AWF)
- **Applies to:** autoware_carla_interface/launch/autoware_carla_interface.contract.yaml — nodes.autoware_carla_interface (sub and pub QoS, sampled commands, paths tick/scan/camera/gnss and their periods), nodes.multi_camera_combiner, the topic relays
- **Statement:** With simulator_type 'carla', e2e_simulator.launch.xml includes autoware_carla_interface.launch.xml, whose bridge node connects to the CARLA server and, in synchronous mode, ticks the world every fixed_delta_seconds (0.05 s) of simulation time. In each tick it publishes /clock, the vehicle status (velocity, steering, control mode, gear, turn indicators, hazard lights) and the sensor data the tick delivered. Each sensor and the status are gated to a frequency_hz on whole ticks (a publication when at least 1/frequency_hz has passed since the last one): the status (50 Hz) and the IMU (50 Hz) publish every tick, 20 Hz; the LiDAR and the cameras (11 Hz) every second tick, 10 Hz; the GNSS pose (2 Hz) every tenth. Status publishers are depth 1; a sensor publisher takes its mapping's profile, reliable depth 1 or best-effort depth 10 (the LiDAR). The command subscriptions (actuation, gear, turn indicators, hazard lights; depth 1) store the command; the next tick hands it to CARLA, outside the ROS graph. CAM_FRONT is relayed to the traffic light camera, and image_transport republishers compress every camera; a combiner publishes an RViz mosaic of the six compressed images on a 10 Hz timer. The LiDAR and camera messages are converted and published on per-sensor worker threads that the loop does not wait for before the next tick, so the bridge bounds no sensor's publish age (no source_latency is stated for them; the consumers' publish ages are reported unbounded in CARLA mode). At the default step the status (20 Hz) and the IMU (20 Hz) are slower than Autoware's consumers require (the velocity converter's 30 Hz, the IMU corrector's 50 Hz): reported as derived-rate-hierarchy errors in CARLA mode, a deployment fixes it with a smaller fixed_delta_seconds.
- **Citation:**
  - autoware_launch@0.53.0:autoware_launch/launch/e2e_simulator.launch.xml:L47-L48 "<group scoped=\"false\" if=\"$(equals $(var simulator_type) 'carla')\">" "<include file=\"$(find-pkg-share autoware_carla_interface)/launch/autoware_carla_interface.launch.xml\"/>"
  - autoware_universe@0.53.2:simulator/autoware_carla_interface/launch/autoware_carla_interface.launch.xml:L16 "<arg name=\"fixed_delta_seconds\" default=\"0.05\" description=\"Time step for CARLA, FPS=1/value\"/>", L157-L158 (the relays), L161-L208 (the republishers), L211 (the combiner)
  - autoware_universe@0.53.2:simulator/autoware_carla_interface/src/autoware_carla_interface/carla_autoware.py:L388 "settings.fixed_delta_seconds = self.fixed_delta_seconds"
  - autoware_universe@0.53.2:simulator/autoware_carla_interface/src/autoware_carla_interface/carla_ros.py:L252 "self.clock_publisher = self.ros2_node.create_publisher(Clock, \"/clock\", 10)", L270-L295 (status publishers, depth 1), L311-L358 (command and initialpose subscriptions, depth 1; the latched one transient_local), L1960 "self.clock_publisher.publish(obj_clock)", L1966 "self._publish_sensor_data(key, measurement, self._frame_time(frame))", L1972 "self.ego_status()"
  - autoware_universe@0.53.2:simulator/autoware_carla_interface/src/autoware_carla_interface/modules/sensor_manager.py:L85 "frequency_hz=50.0,", L95 "frequency_hz=2.0,", L208 "return time_diff >= (1.0 / sensor.frequency_hz) - self._tolerance(sensor)"
  - autoware_universe@0.53.2:simulator/autoware_carla_interface/src/autoware_carla_interface/modules/ros_publisher_manager.py:L67-L68 "qos = QoSProfile(depth=1)" "qos.reliability = ReliabilityPolicy.RELIABLE", L73-L74 "qos = QoSProfile(depth=10)" "qos.reliability = ReliabilityPolicy.BEST_EFFORT"
  - autoware_universe@0.53.2:simulator/autoware_carla_interface/config/sensor_mapping.yaml:L16-L17 "frequency_hz: 11" "qos_profile: best_effort", L35-L36 "frequency_hz: 11" "qos_profile: reliable", L119-L120 "frequency_hz: 50" "qos_profile: reliable", L136-L137 "frequency_hz: 2" "qos_profile: reliable"
  - autoware_universe@0.53.2:simulator/autoware_carla_interface/src/autoware_carla_interface/multi_camera_combiner_node.py:L63-L68 (subscriptions, depth 10), L75 "self.timer = self.create_timer(0.1, self.publish_combined_image)"
- **Status:** adopted

### AWF-VEH-030 — CARLA's raw_vehicle_cmd_converter: control_cmd in, actuation_cmd out, per command
- **Class:** 1 (AWF)
- **Applies to:** autoware_carla_interface/launch/autoware_carla_interface.contract.yaml — nodes.autoware_raw_vehicle_cmd_converter
- **Statement:** The CARLA launch runs a raw_vehicle_cmd_converter with the interface's own parameter file: accel and brake through CARLA's maps, steering passed through (convert_steer_cmd false). Each control_cmd (depth 1) triggers the conversion, which reads the stored steering status (depth 1) and the polled odometry and publishes the actuation command (depth 1, stamped with the control command's stamp) and the control component latency (depth 1).
- **Citation:**
  - autoware_universe@0.53.2:simulator/autoware_carla_interface/launch/autoware_carla_interface.launch.xml:L140-L146 "<node pkg=\"autoware_raw_vehicle_cmd_converter\" exec=\"autoware_raw_vehicle_cmd_converter_node\" name=\"autoware_raw_vehicle_cmd_converter\" output=\"screen\">"
  - autoware_universe@0.53.2:simulator/autoware_carla_interface/config/raw_vehicle_cmd_converter.param.yaml:L8 "convert_steer_cmd: false"
  - autoware_universe@0.53.2:vehicle/autoware_raw_vehicle_cmd_converter/src/node.cpp:L99-L100 "sub_steering_ = create_subscription<Steering>(" "\"~/input/steering\", 1, ...", L114-L115 "sub_control_cmd_ = create_subscription<Control>(" "\"~/input/control_cmd\", 1, ...", L117 "pub_actuation_cmd_ = create_publisher<ActuationCommandStamped>(\"~/output/actuation_cmd\", 1);", L120-L121 "create_publisher<Float64Stamped>(\"~/output/control_component_latency\", 1);", L134 "if (!current_odometry_ || !control_cmd_ptr_ || !current_steer_ptr_) {", L206 "actuation_cmd.header.stamp = control_cmd.stamp;", L290-L295 "void RawVehicleCommandConverterNode::onControlCmd(" ... "publishActuationCmd();"
- **Status:** adopted

### AWF-VEH-031 — the CARLA bridge takes no emergency command and serves no control-mode request
- **Class:** 1 (AWF)
- **Applies to:** autoware_launch/launch/e2e_simulator.contract.yaml — topics and services (the AWSIM boundary, not declared in CARLA mode); autoware_carla_interface/launch/autoware_carla_interface.contract.yaml — header
- **Statement:** In CARLA mode nothing subscribes /control/command/emergency_cmd and nothing serves /control/control_mode_request: the bridge subscribes only the actuation, gear, turn-indicator and hazard-light commands, and reports the control mode AUTONOMOUS at every tick whatever was requested. A mode change request from the operation mode transition manager therefore gets no answer (it is cancelled by the transition manager's transition_timeout, AWF-CTL-026), and a vehicle emergency command reaches nothing.
- **Citation:**
  - autoware_universe@0.53.2:simulator/autoware_carla_interface/src/autoware_carla_interface/carla_ros.py:L309-L358 (the bridge's subscriptions: actuation_cmd, initialpose, turn_indicators_cmd, hazard_lights_cmd, gear_cmd; no service), L1488 "out_ctrl_mode.mode = ControlModeReport.AUTONOMOUS"
- **Status:** adopted

### AWF-VEH-032 — CARLA mode feeds the traffic light camera back into itself
- **Class:** 1 (AWF)
- **Applies to:** autoware_carla_interface/launch/autoware_carla_interface.contract.yaml — nodes.traffic_light_image_relay, nodes.traffic_light_republish (the causal-dag-global warning in CARLA mode)
- **Statement:** In CARLA mode two nodes publish /sensing/camera/traffic_light/image_raw: the interface's relay of CAM_FRONT and the rough traffic light detector's image decompressor (enable_image_decompressor defaults to true). The interface's traffic_light_republish compresses that topic into /sensing/camera/traffic_light/image_raw/compressed, which the decompressor reads, so every decompressed image is compressed and decompressed again: a loop with no delay element that repeats each camera frame for as long as it runs, and the classifiers read each frame more than once. One of the two must go: the republisher (the decompressor then has no input) or the decompressor (enable_image_decompressor false where the camera publishes raw images).
- **Citation:**
  - autoware_universe@0.53.2:simulator/autoware_carla_interface/launch/autoware_carla_interface.launch.xml:L157 "<node pkg=\"topic_tools\" exec=\"relay\" name=\"traffic_light_image_relay\" args=\"/sensing/camera/CAM_FRONT/image_raw /sensing/camera/traffic_light/image_raw\"/>", L203-L208 (traffic_light_republish, in:=/sensing/camera/traffic_light/image_raw, out/compressed:=/sensing/camera/traffic_light/image_raw/compressed)
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_launch/launch/traffic_light_recognition/traffic_light_detector_rough.launch.xml:L8 "<arg name=\"enable_image_decompressor\" default=\"true\" description=\"decompress the compressed camera image into the raw image topic\"/>", L26 "<let name=\"camera/image\" value=\"/sensing/camera/$(var camera_namespace)/image_raw\"/>"
- **Status:** adopted

### GAP-VEH-001 — the vehicle stops by itself after 100 ms without control_cmd
- **Class:** 2 (missing from AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — topics./control/command/control_cmd.external.on_silence.after
- **Statement:** The drive-by-wire side detects 100 ms without `/control/command/control_cmd` and starts its own bounded-deceleration stop (its safe state), without help from the Autoware computer.
- **Reason:** AWF states the reaction but no time (AWF-VEH-007). The only Autoware-side detectors are the 1 s topic monitor (AWF-VEH-011) and the gate's 0.5 s heartbeat, and both run on the computer whose failure silences the command. 100 ms = 3 nominal periods of 30 ms (AWF-VEH-006) + 10 ms jitter margin: two lost commands are tolerated, a third is a fault. At the ODD speed (docs/odd.md) the vehicle covers 0.1 s x odd_speed unsupervised before it brakes (0.42 m at the sample 4.17 m/s), against 1 s x odd_speed with a 1 s detector. Ordering with the gate: the gate's own command watchdog (GAP-CTL-007) publishes its stop at most 90 + 2 ms after the last command, which leaves about 8 ms for transport and the DBW receive path. Whether that covers the hop is the deployment's: the DBW's link class (same_host, or cross_host for a separate controller) has no bound but the one the deployment states (GAP-PLT-004). The DBW's stop may therefore act first; that is safe, and it means the gate's watchdog stop is the backup on this path, not the primary reaction.
- **Inputs:** AWF-VEH-006, AWF-VEH-007, AWF-VEH-011
- **Status:** proposed (confirm against the HARA's FTTI for loss of command and the DBW's own command watchdog)
- **Autoware 2.1.0 meets it:** no — 2.1.0 ships no vehicle interface (sample_vehicle_launch vehicle_interface.launch.xml only declares vehicle_id); the DBW must add its own 100 ms command watchdog

### GAP-VEH-002 — velocity (and steering) status at 30 Hz or more
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_vehicle_velocity_converter/launch/vehicle_velocity_converter.contract.yaml — nodes.autoware_vehicle_velocity_converter_node.sub.velocity_status.min_rate
- **Statement:** The vehicle publishes velocity status (and steering status, for the control consumers) at no less than 30 Hz.
- **Reason:** The 10 Hz design value (AWF-VEH-003) lets the twist that gyro_odometer fuses into the 50 Hz EKF lag 100 ms, and the steering angle the 30 ms controller samples be up to 3 control periods old. 30 Hz = 1 / 33 ms gives one status per controller period; the AWF sample design already publishes 50 Hz (AWF-VEH-004). The steering consumers live in the control contracts, which should reuse this ID on their `steering_status` subscribers.
- **Inputs:** AWF-VEH-003, AWF-VEH-004, AWF-VEH-006
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — no stock vehicle interface publishes status; the integrator's VI must publish velocity and steering at >= 30 Hz (topics.yaml only checks warn 5 Hz / error 1 Hz)

### GAP-VEH-003 — status age at receipt at most 100 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_vehicle_velocity_converter/launch/vehicle_velocity_converter.contract.yaml — nodes.autoware_vehicle_velocity_converter_node.sub.velocity_status.max_outage
- **Statement:** A velocity (or steering) report is received at most 100 ms after its publication (max_latency + max_outage). Its age at publication (measurement or CAN receive to publication, AWF-VEH-009) is the vehicle interface's and is not bounded here, so no max_publish_age is written.
- **Reason:** Only gyro_odometer checks the twist's age (relative to the IMU, 0.2 s, AWF-LOC-018); vehicle_velocity_converter, the controller and the gate's steering input check none (AWF-VEH-005). gyro_odometer pairs the vehicle twist with the IMU within a 0.2 s window (AWF-LOC-018): bounding both sources at 100 ms (this entry and GAP-SEN-002) keeps the spread under the window with 2x margin. A stale steering angle feeds the gate's steering limits and the MPC state.  Spans (rlm v0.3.55): the vehicle's capture-to-publish time is the status topic's `external.source_latency`, a fact of the vehicle; rlm v0.3.55 takes it only as a literal on the external topic, so it cannot be a launch argument of the deployment, and no AWF document gives a number. Until rlm reads it from the launch tree, the 100 ms bound the time after publication only.
- **Inputs:** AWF-VEH-005, AWF-LOC-018
- **Status:** proposed
- **Autoware 2.1.0 meets it:** partly — gyro_odometer clears both queues when one input's stamp is more than message_timeout_sec 0.2 s behind the other's (relative, never now()); vehicle_velocity_converter, the controller and the gate's steering subscription never check age; nothing enforces 100 ms

### GAP-VEH-004 — velocity status arrival curve: 100 Hz sustained, burst 2
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_vehicle_velocity_converter/launch/vehicle_velocity_converter.contract.yaml — nodes.autoware_vehicle_velocity_converter_node.sub.velocity_status.arrival_curve
- **Statement:** The vehicle publishes at most 100 reports per second, and at most 2 back to back.
- **Reason:** Each report can become at most one gyro_odometer twist into the EKF (it fuses when both its queues hold data, gyro_odometer.cpp L114-L137), whose twist staging queue keeps `max_twist_queue_size: 2` per 20 ms tick and drops the oldest beyond it ("if multiple measurements arrive within one ekf_dt, this limits must be adjusted", AWF-LOC-005): 2 / 20 ms = 100 Hz, burst 2. Publishers that send one report per CAN frame set (pacmod_interface, AWF-VEH-003's page) must pace to this.
- **Inputs:** AWF-LOC-005, AWF-LOC-003
- **Status:** adopted
- **Autoware 2.1.0 meets it:** no — no stock VI to pace the reports; the integrator's VI must keep 100 Hz, burst 2 (EKF max_twist_queue_size 2 at 50 Hz confirmed)

### GAP-VEH-005 — status stamps in the Autoware time base, skew at most 5 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — header (not expressible on an external side)
- **Statement:** Status `header.stamp` is the measurement (or CAN receive) time in the Autoware time base, with at most 5 ms offset from the host clock.
- **Reason:** AWF allows receive or VCU time (AWF-VEH-009) but says nothing about the clock. The EKF's delay compensation and gyro_odometer's pairing subtract stamps (AWF-LOC-004, AWF-LOC-018): a vehicle clock ahead of the host gives a negative delay (EKF warning), one behind it ages every report. 5 ms is 1/4 of the 20 ms EKF step, so the offset cannot move a measurement by a whole step.
- **Inputs:** AWF-VEH-009, AWF-LOC-004
- **Status:** proposed (the platform file's link `clock` fact should state the mechanism, e.g. PTP)
- **Autoware 2.1.0 meets it:** no — no stock VI and nothing in Autoware sets or checks the status clock base; the integrator must synchronise (e.g. PTP) and stamp status in host time

### GAP-VEH-006 — control_mode published at 10 Hz or more; override seen within 100 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — topics./vehicle/status/control_mode (comment; the consumers are in the control/system contracts)
- **Statement:** The vehicle publishes `/vehicle/status/control_mode` periodically at no less than 10 Hz, and a driver override appears in it within 100 ms.
- **Reason:** Only velocity and steering are rate-monitored (AWF-VEH-011); if control_mode stops, consumers keep the last value and an override by the driver may go unnoticed while Autoware keeps commanding. 10 Hz is the documented "10 or N/A" rate; 100 ms = one period.
- **Inputs:** AWF-VEH-011
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — no stock VI publishes control_mode; topics.yaml has no /vehicle/status/control_mode row and the transition manager keeps the last report with no age or rate check

### GAP-VEH-007 — the vehicle applies a command within 10 ms of receipt
- **Class:** 2 (missing from AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — header (not expressible on an external side)
- **Statement:** From receiving `control_cmd` to applying the actuator setpoint, the vehicle interface adds at most 10 ms; the actuator dynamics stay those the controller models (MPC `input_delay` 0.24 s).
- **Reason:** AWF makes response speed a non-goal (AWF-VEH-014), but the controller's stability depends on the delay it models; an interface that adds a period (30 ms, AWF-VEH-006) or more shifts the plant away from the model.
- **Inputs:** AWF-VEH-014, AWF-VEH-006
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — no stock VI, so nothing bounds command receipt to actuation; the integrator's DBW must meet 10 ms, then measure

### GAP-VEH-008 — control-mode request answered within 1 s
- **Class:** 2 (missing from AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml, autoware_launch/launch/e2e_simulator.contract.yaml, autoware_launch/launch/logging_simulator.contract.yaml — services./control/control_mode_request (comment; an external server has no endpoint to carry `max_response`)
- **Statement:** The vehicle answers `/control/control_mode_request` within 1 s.
- **Reason:** The transition manager sends the request asynchronously with no per-call timeout; only its 10 s `transition_timeout` ends the whole mode transition (AWF-CTL-026). A request that never returns leaves the operation mode undecided for those 10 s. 1 s keeps the answer an order of magnitude inside that bound.
- **Inputs:** AWF-CTL-026
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — no stock control_mode_request server; the transition manager sends async_send_request with no per-call timeout (only transition_timeout 10 s ends the transition); the VI must answer within 1 s

### GAP-VEH-009 — vehicle_velocity_converter hop budget 1 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_vehicle_velocity_converter/launch/vehicle_velocity_converter.contract.yaml — nodes.autoware_vehicle_velocity_converter_node.paths.convert.max_latency
- **Statement:** The converter publishes the twist within 1 ms of taking the report.
- **Reason:** A chain bound can be checked only when every hop has a cost. The callback copies a header and sets six floats; 1 ms is the budget slice of the vehicle-twist path into the EKF (GAP-LOC-007).
- **Inputs:** GAP-LOC-007
- **Status:** proposed (confirm with `play_launch measure`)
- **Autoware 2.1.0 meets it:** unknown — measure (the converter callback only copies the header and a few fields, so 1 ms is very likely met)

### GAP-VEH-010 — (simulator-only) the simulator answers the control-mode request within 1 s
- **Class:** 2 (missing from AWF)
- **Scope:** simulator-only
- **Applies to:** autoware_simple_planning_simulator/launch/simple_planning_simulator.contract.yaml — nodes.autoware_simple_planning_simulator_node.srv.control_mode_request.max_response
- **Statement:** In the planning simulator, `/control/control_mode_request` is answered within 1 s.
- **Reason:** GAP-VEH-008's bound on the vehicle, applied to the node that stands in for it, so the planning simulator exercises the transition manager against a server that has a deadline (on the vehicle the server is the integrator's and external, so the bound can only be a comment there). The callback is one assignment (AWF-VEH-018) but shares the single thread with the 25 ms timer and the vector-map callback, which decodes the whole map once at start.
- **Inputs:** GAP-VEH-008, AWF-VEH-018
- **Status:** adopted
- **Autoware 2.1.0 meets it:** yes — the callback sets a field and returns (core.cpp L669-L685); only the one-off on_map at start can delay it

### GAP-VEH-011 — (simulator-only) each simulator timer finishes within its period
- **Class:** 2 (missing from AWF)
- **Scope:** simulator-only
- **Applies to:** paths.*.max_latency equal to the period: simple_planning_simulator.contract.yaml — simulate (25 ms); dummy_perception_publisher.contract.yaml — publish (100 ms); dummy_traffic_light_publisher.contract.yaml — publish (100 ms); vehicle_door_simulator.contract.yaml — publish (200 ms); dummy_diag_publisher_node.contract.yaml — publish (1 / update_rate, 100 ms)
- **Statement:** The simulator's timer callbacks finish within their periods.
- **Reason:** Implicit deadline = period, as GAP-CTL-020 and GAP-PLN-001 state for the real nodes: a tick that overruns lowers the rate of every status and, in full_motion, of the kinematic state the controller and planners read, so the planning simulator would test the stack against slower inputs than the vehicle's (GAP-VEH-002 asks the vehicle for 30 Hz; the simulator gives 40 Hz only if it keeps its period). Without a bound the timer paths are unschedulable for the mapper.
- **Inputs:** AWF-VEH-017, AWF-VEH-020, AWF-VEH-021, AWF-VEH-022, AWF-VEH-024
- **Status:** proposed (confirm with `play_launch measure`)
- **Autoware 2.1.0 meets it:** unknown — measure (the dummy perception timer can block up to 0.5 s on a TF lookup, AWF-VEH-020, so it does not meet it while the TF is late)

## Class 3 — recommended

### REC-VEH-001 — offer a QoS deadline on the status topics
- **Class:** 3 (recommended)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — header
- **Statement:** The vehicle interface offers a DDS deadline of 1 / min_rate (33 ms) on velocity and steering status, so a consumer may request it and DDS reports lateness.
- **Reason:** min_rate is a requirement, not a detector; the only detectors today are 1 s topic monitors (AWF-VEH-011). A requested deadline the publisher does not offer breaks the connection, so it must be offered first.
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — no deadline QoS anywhere in the 2.1.0 sources; the VI must offer it and the converter (QoS{10}) and gate subscriptions must request it

### REC-VEH-002 — E2E protection on the command path
- **Class:** 3 (recommended)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — header
- **Statement:** Commands to the DBW carry a sequence counter and a CRC, checked by the vehicle side together with its watchdog (GAP-VEH-001).
- **Reason:** A watchdog judges freshness only by arrival; a repeated or corrupted frame from a stuck gateway arrives on time. ISO 26262-6 E2E protection detects repetition and corruption; the Autoware safety-island discussion proposes an E2E gateway (https://github.com/orgs/autowarefoundation/discussions/7288).
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — autoware_control_msgs/msg/Control has only stamp, control_time, lateral and longitudinal (no sequence counter or CRC); the gateway and DBW must add E2E protection

### REC-VEH-003 — (simulator-only) give the simulator the vehicle's command watchdog
- **Class:** 3 (recommended)
- **Scope:** simulator-only
- **Applies to:** autoware_simple_planning_simulator/launch/simple_planning_simulator.contract.yaml — header
- **Statement:** The simulator brings the simulated vehicle to a bounded-deceleration stop after 100 ms without `/control/command/control_cmd`, as GAP-VEH-001 requires of the vehicle.
- **Reason:** The simulator applies the last command for ever (AWF-VEH-019): a silent gate or controller in the planning simulator shows a vehicle that keeps accelerating or holds its speed, while the vehicle must stop. Scenario tests of the command chain's failure modes then pass or fail for the wrong reason.
- **Inputs:** GAP-VEH-001, AWF-VEH-019
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — no command age check in simple_planning_simulator_core.cpp (L158-L160, L471-L473)

## Upstream defects found

- The interface list gives a 10 Hz design rate for velocity and steering status (autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/vehicle-status-velocity-status.md:L7 "rate: 10 (design value)"), while the AWF sample vehicle design publishes 50 Hz (AWF-VEH-004). Neither is a requirement; we state 30 Hz (GAP-VEH-002).
- The requirement that the VelocityReport frame is `base_link` exists only in code (AWF-VEH-010): a vehicle that reports in another frame makes gyro_odometer drop every pair, silently, apart from a diagnostic.
- The command QoS conflict (spec volatile vs gate transient_local, AWF-VEH-008) is documented by AWF and left to integrators.
- (simulator-only) The simple planning simulator holds the last control command for ever
  (autoware_simple_planning_simulator@1.1.0:autoware_simple_planning_simulator/src/simple_planning_simulator/simple_planning_simulator_core.cpp:L158-L160
  "[this](const Control::ConstSharedPtr msg) { current_input_command_ = *msg; });"), so the planning
  simulator cannot show the vehicle-side stop on command silence that GAP-VEH-001 requires (REC-VEH-003).
- (simulator-only) The dummy perception timer blocks up to 0.5 s on a TF lookup inside its 100 ms period
  (autoware_simple_planning_simulator@1.1.0:autoware_dummy_perception_publisher/src/node.cpp:L156-L157
  "current_time, rclcpp::Duration::from_seconds(0.5));") and the launch remap of its ground-truth output
  does not match the private topic it publishes (dummy_perception_publisher.launch.xml L23
  "<remap from=\"output/debug/ground_truth_objects\" to=\"debug/ground_truth_objects\"/>" vs node.cpp L98-L99
  "\"~/output/debug/ground_truth_objects\", qos);").
