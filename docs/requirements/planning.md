# Planning subsystem — requirement register (Autoware 2.1.0)

This register backs the provenance tags of the planning contracts (#12; the "Applies to"
lines name the contract files and keys). Scope is the planning tree that
`autoware_launch/launch/autoware.launch.xml` starts through
`autoware_launch/launch/components/component_planning.launch.xml` with its defaults:
`planning_setting:=rule_based`, module preset `default` (velocity smoother
`JerkFiltered`, remaining-distance calculator on, parking scenario launched). Node FQNs are those of
the resolved launch tree:

| node | process | trigger |
|---|---|---|
| /planning/mission_planning/mission_planner, route_selector, goal_pose_visualizer, manual_lane_change_handler | standalone | services, callbacks |
| /planning/scenario_planning/scenario_selector | standalone | 10 Hz timer (scenario); trajectory forwarded on arrival |
| /planning/scenario_planning/lane_driving/behavior_planning/behavior_path_planner | behavior_planning_container (component_container_mt) | 10 Hz timer |
| /planning/scenario_planning/lane_driving/behavior_planning/behavior_velocity_planner | behavior_planning_container | path arrival |
| /planning/scenario_planning/lane_driving/motion_planning/{elastic_band_smoother,path_optimizer,motion_velocity_planner} | motion_planning_container (component_container_mt) | input arrival |
| /planning/scenario_planning/parking/{costmap_generator,freespace_planner} | parking_container | 10 Hz timers |
| /planning/scenario_planning/velocity_smoother | standalone | trajectory arrival |
| /planning/scenario_planning/external_velocity_limit_selector | standalone | input arrival |
| /planning/scenario_planning/autoware_hazard_lights_selector | standalone | 10 Hz timer |
| /planning/planning_validator | standalone | trajectory arrival |
| /planning/planning_evaluator, /planning/remaining_distance_time_calculator | standalone | 100 ms timers |

The nominal trajectory path is: behavior_path_planner (tick) → behavior_velocity_planner →
elastic_band_smoother → path_optimizer → motion_velocity_planner →
/planning/scenario_planning/lane_driving/trajectory → scenario_selector →
velocity_smoother → planning_validator → /planning/trajectory. Every hop after the
behavior_path_planner tick is event-driven and the tick time travels in `header.stamp`.

Class-1 entries cite Autoware 2.1.0 sources (versions in [../sources.md](../sources.md));
every quote was re-read at the pinned version. Class-2 and class-3 entries give the reason
and the arithmetic. Speeds and stop distances are never requirement values here
([../odd.md](../odd.md)); where an example needs them it uses Autoware's sample
configuration (planning `max_vel` 4.17 m/s, AWF-SYS-037; stop margin 5.0 m, AWF-SYS-038)
and says so. Hazards and modes belong to the system contract.

## Class 1 — documented by Autoware

### AWF-PLN-001 — behavior path planner runs at planning_hz = 10 Hz
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/behavior_planning.contract.yaml — nodes.behavior_path_planner.paths.plan.trigger
- **Statement:** The behavior path planner computes one path per tick of a timer with period 1/`planning_hz` = 100 ms. It is the only periodic stage of the lane-driving trajectory path; every later stage runs on the arrival of its predecessor's output.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/lane_driving/behavior_planning/behavior_path_planner/behavior_path_planner.param.yaml:L10 "planning_hz: 10.0"
  - autoware_universe@0.53.2:planning/behavior_path_planner/autoware_behavior_path_planner/src/behavior_path_planner_node.cpp:L141-L142 "const auto planning_hz = declare_parameter<double>("planning_hz");" "const auto period_ns = rclcpp::Rate(planning_hz).period();"
- **Status:** adopted

### AWF-PLN-002 — behavior path planner inputs are polled
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/behavior_planning.contract.yaml — nodes.behavior_path_planner.sub.*
- **Statement:** All inputs are InterProcessPollingSubscribers taken in the tick (sampled): odometry, acceleration, scenario, objects, occupancy grid, costmap, traffic signals and lateral offset with the default QoS{1} (reliable, volatile, depth 1; the Latest policy returns the last message forever); route and map transient_local with the Newest policy; the operation mode and the selected velocity limit use absolute topic names (/system/operation_mode/state transient_local, /planning/scenario_planning/max_velocity volatile).
- **Citation:**
  - autoware_universe@0.53.2:planning/behavior_path_planner/autoware_behavior_path_planner/include/autoware/behavior_path_planner/behavior_path_planner_node.hpp:L93 "route_subscriber_{this, "~/input/route", rclcpp::QoS{1}.transient_local()};", L104 "this, "~/input/perception"};", L114 "this, "/system/operation_mode/state", rclcpp::QoS{1}.transient_local()};", L116 "external_limit_max_velocity_subscriber_{this, "/planning/scenario_planning/max_velocity"};"
  - autoware_utils@1.11.0:autoware_utils_rclcpp/include/autoware_utils_rclcpp/polling_subscriber.hpp:L256 "return data_;"
- **Status:** adopted

### AWF-PLN-003 — behavior path planner input timeout 0.9 s, diagnostic only
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/behavior_planning.contract.yaml — nodes.behavior_path_planner.pub.diagnostics (the timeout diagnostic); the max_outage values on its subscribers are GAP-PLN-005's, not the 0.9 s publish-time timeout
- **Statement:** Each tick checks that objects, odometry and the occupancy grid were taken within `cyclic_timeout` = 0.9 s (traffic signals only if `enable_traffic_signal_timeout`, false by default). The age is measured from the DDS source timestamp of the last taken message, not header.stamp. A timeout sets the diagnostic "incoming_message_timeout" to ERROR, but the planner deliberately keeps planning with the stale data; it returns early only when a mandatory input was never received. No diagnostic-graph unit links this diagnostic (see Findings 1).
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/lane_driving/behavior_planning/behavior_path_planner/behavior_path_planner.param.yaml:L6 "# The timeout means the time between source timestamp and current time.", L7 "cyclic_timeout: 0.90", L8 "enable_traffic_signal_timeout: false"
  - autoware_universe@0.53.2:planning/behavior_path_planner/autoware_behavior_path_planner/src/behavior_path_planner_node.cpp:L315 "if ((now - ts.value()).seconds() > timeout) {", L341-L342 "diagnostics_message_timeout_->update_level_and_message(" "diagnostic_msgs::msg::DiagnosticStatus::ERROR, "message timeout detected");", L355 "// `DataReadyStatus::TIMEOUT` is not handled intentionally as the reason in "NOTE" below"
  - autoware_utils@1.11.0:autoware_utils_rclcpp/include/autoware_utils_rclcpp/polling_subscriber.hpp:L253 "timestamp_ = rclcpp::Time(message_info.get_rmw_message_info().source_timestamp, RCL_ROS_TIME);"
- **Status:** adopted

### AWF-PLN-004 — behavior path planner outputs and the tick stamp
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/behavior_planning.contract.yaml — nodes.behavior_path_planner.pub.*
- **Statement:** The path (path_with_lane_id), turn indicators, hazard lights and reroute availability are published depth 1 (reliable, volatile) once per tick; the modified goal is transient_local. The path header.stamp is the time taken at the start of the tick, and every later stage copies it (AWF-PLN-005, -007, -008, -009, -011), so /planning/trajectory carries the planning tick time.
- **Citation:**
  - autoware_universe@0.53.2:planning/behavior_path_planner/autoware_behavior_path_planner/src/behavior_path_planner_node.cpp:L51 "path_publisher_ = create_publisher<PathWithLaneId>("~/output/path", 1);", L53 "create_publisher<TurnIndicatorsCommand>("~/output/turn_indicators_cmd", 1);", L54 "hazard_signal_publisher_ = create_publisher<HazardLightsCommand>("~/output/hazard_lights_cmd", 1);", L57 "create_publisher<PoseWithUuidStamped>("~/output/modified_goal", durable_qos);", L350 "const auto stamp = this->now();", L435 "path->header.stamp = stamp;"
- **Status:** adopted

### AWF-PLN-005 — behavior velocity planner is path-triggered, inputs polled
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/behavior_planning.contract.yaml — nodes.behavior_velocity_planner.{sub,pub,paths.plan}
- **Statement:** The behavior velocity planner runs once per arriving path_with_lane_id (depth 1) and publishes the path (depth 1) with the input header.stamp. Objects, obstacle pointcloud (single-depth sensor QoS), odometry, acceleration, traffic signals and occupancy grid are polled; map and the API velocity limit are transient_local. It skips the cycle (no output) while a required input has never been received; once received, any cached message is accepted regardless of age.
- **Citation:**
  - autoware_core@1.10.0:planning/behavior_velocity_planner/autoware_behavior_velocity_planner/src/experimental/node.cpp:L65 ""~/input/path_with_lane_id", 1, std::bind(&BehaviorVelocityPlannerNode::onTrigger, this, _1));", L77 "path_pub_ = this->create_publisher<autoware_planning_msgs::msg::Path>("~/output/path", 1);", L210-L211 "const auto temp = sub.take_data();" "if (temp) {", L283-L284 "if (!isDataReady(*get_clock())) {" "return;", L307 "output_path_msg.header.stamp = input_path_msg->header.stamp;"
  - autoware_core@1.10.0:planning/behavior_velocity_planner/autoware_behavior_velocity_planner/include/autoware/behavior_velocity_planner/experimental/node.hpp:L66 "this, "~/input/no_ground_pointcloud", autoware_utils_rclcpp::single_depth_sensor_qos()};", L87 "this, "~/input/external_velocity_limit_mps", rclcpp::QoS{1}.transient_local()};"
- **Status:** adopted

### AWF-PLN-006 — behavior velocity planner assumes a 0.5 s response delay
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/behavior_planning.contract.yaml — header comment; input to GAP-PLN-003 and GAP-PLN-004
- **Statement:** The behavior velocity modules place their stop judge line with `delay_response_time` = 0.5 s of travel at the current speed (and declare `system_delay` = 0.5 s): Autoware's own assumption of how long the rest of the system takes to act on a stop decision. A planning-to-actuation delay longer than this makes the judge line too short.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/lane_driving/behavior_planning/behavior_velocity_planner/behavior_velocity_planner_common.param.yaml:L5 "system_delay: 0.5", L6 "delay_response_time: 0.5"
  - autoware_core@1.10.0:planning/behavior_velocity_planner/autoware_behavior_velocity_planner_common/src/utilization/util.cpp:L364 "(velocity * velocity) / (2.0 * (-max_stop_acceleration)) + delay_response_time * velocity;"
- **Status:** adopted

### AWF-PLN-007 — elastic band smoother and path optimizer are path-triggered
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/motion_planning.contract.yaml — nodes.{elastic_band_smoother,path_optimizer}
- **Statement:** Both run once per arriving path (depth 1), poll odometry (QoS{1}), skip the cycle while odometry was never received or the path has fewer than 2 points or no bounds, and publish depth 1 with the input header. No age check is made on the odometry.
- **Citation:**
  - autoware_universe@0.53.2:planning/autoware_path_smoother/src/elastic_band_smoother.cpp:L84 ""~/input/path", 1, std::bind(&ElasticBandSmoother::onPath, this, std::placeholders::_1));", L80 "path_pub_ = create_publisher<Path>("~/output/path", 1);", L160-L161 "const auto ego_state_ptr = odom_sub_.take_data();" "if (!isDataReady(*path_ptr, ego_state_ptr, *get_clock())) {", L229 "autoware::motion_utils::convertToTrajectory(full_traj_points, path_ptr->header);"
  - autoware_universe@0.53.2:planning/autoware_path_optimizer/src/node.cpp:L102 ""~/input/path", 1, std::bind(&PathOptimizer::onPath, this, std::placeholders::_1));", L97 "traj_pub_ = create_publisher<Trajectory>("~/output/path", 1);", L242-L243 "const auto ego_odom_ptr = ego_odom_sub_.take_data();" "if (!ego_odom_ptr) {", L286 "autoware::motion_utils::convertToTrajectory(full_traj_points, path_ptr->header);"
  - autoware_universe@0.53.2:planning/autoware_path_optimizer/include/autoware/path_optimizer/node.hpp:L99 "autoware_utils::InterProcessPollingSubscriber<Odometry> ego_odom_sub_{this, "~/input/odometry"};"
- **Status:** adopted

### AWF-PLN-008 — motion velocity planner is trajectory-triggered, inputs polled
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/motion_planning.contract.yaml — nodes.motion_velocity_planner.{sub,pub,paths.plan}
- **Statement:** The motion velocity planner (obstacle stop, slow down, cruise and the other default modules) runs once per arriving trajectory (depth 1, its own mutually exclusive callback group) and publishes /planning/scenario_planning/lane_driving/trajectory (depth 1) with the input header. Objects, obstacle pointcloud (single-depth sensor QoS), odometry, acceleration, occupancy grid and traffic signals are polled; the map is QoS(10).transient_local. A pointcloud whose header.stamp is 1.0 s or more old is not discarded: it is transformed with the latest TF instead of the TF at its stamp (see Findings 8).
- **Citation:**
  - autoware_core@1.10.0:planning/motion_velocity_planner/autoware_motion_velocity_planner/src/node.cpp:L73-L74 ""~/input/trajectory", 1, std::bind(&MotionVelocityPlannerNode::on_trajectory, this, _1)," "create_subscription_options(this));", L51 "node_ptr->create_callback_group(rclcpp::CallbackGroupType::MutuallyExclusive);", L88 "this->create_publisher<autoware_planning_msgs::msg::Trajectory>("~/output/trajectory", 1);", L245-L246 "const bool is_pcl_time_valid = (this->get_clock()->now() - rclcpp::Time(msg->header.stamp)) <" "rclcpp::Duration::from_seconds(1.0);", L253 "transform = tf_buffer_.lookupTransform("map", msg->header.frame_id, tf2::TimePointZero);", L325 "output_trajectory_msg.header = input_trajectory_msg->header;"
  - autoware_core@1.10.0:planning/motion_velocity_planner/autoware_motion_velocity_planner/src/node.hpp:L76 "this, "~/input/no_ground_pointcloud", autoware_utils_rclcpp::single_depth_sensor_qos()};"
- **Status:** adopted

### AWF-PLN-009 — motion velocity planner velocity-limit outputs are transient_local
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/motion_planning.contract.yaml — nodes.motion_velocity_planner.pub.{velocity_limit,clear_velocity_limit}
- **Statement:** The velocity limit candidate (to /planning/scenario_planning/max_velocity_candidates) and the clear command are published QoS{1}.transient_local().
- **Citation:** autoware_core@1.10.0:planning/motion_velocity_planner/autoware_motion_velocity_planner/src/node.cpp:L90 ""~/output/velocity_limit", rclcpp::QoS{1}.transient_local());", L92 ""~/output/clear_velocity_limit", rclcpp::QoS{1}.transient_local());"
- **Status:** adopted

### AWF-PLN-010 — scenario selector: 10 Hz scenario, trajectory relayed on arrival, 1.0 s delay gate
- **Class:** 1 (AWF)
- **Applies to:** autoware_scenario_selector/launch/scenario_selector.contract.yaml — nodes.scenario_selector.paths.{select,relay,relay_parking}, sub.{lane_driving,parking}_trajectory.max_outage (param th_max_message_delay_sec)
- **Statement:** The scenario is decided on a timer of `update_rate` = 10 Hz (odometry polled with QoS{100}, all messages). The lane-driving and parking trajectories (QoS{1}) are relayed inside their subscription callback when their scenario is active; a trajectory whose header.stamp is older than `th_max_message_delay_sec` = 1.0 s is dropped with a throttled WARN log only. Outputs are QoS{1}.
- **Citation:**
  - autoware_universe@0.53.2:planning/autoware_scenario_selector/config/scenario_selector.param.yaml:L3 "update_rate: 10.0", L4 "th_max_message_delay_sec: 1.0"
  - autoware_universe@0.53.2:planning/autoware_scenario_selector/src/node.cpp:L489 "const auto period_ns = rclcpp::Rate(static_cast<double>(update_rate_)).period();", L457 ""input/lane_driving/trajectory", rclcpp::QoS{1},", L409 "publishTrajectory(msg);", L428-L430 "const auto delay_sec = (now - msg->header.stamp).seconds();" "if (delay_sec <= th_max_message_delay_sec_) {" "pub_trajectory_->publish(*msg);", L435 ""trajectory is delayed: scenario = %s, delay = %f, th_max_message_delay = %f",", L473 "this, "input/odometry", rclcpp::QoS{100});", L486 ""output/trajectory", rclcpp::QoS{1});"
- **Status:** adopted

### AWF-PLN-011 — velocity smoother: trajectory-triggered, JerkFiltered, inputs polled
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/scenario_planning.contract.yaml — nodes.velocity_smoother
- **Statement:** The velocity smoother runs once per arriving trajectory (depth 1) with the JerkFiltered optimizer (default preset) and publishes its trajectory depth 1 with the input header, and the applied limit transient_local. Odometry (absolute /localization/kinematic_state), acceleration and operation mode are polled with the Latest policy; the selected external velocity limit is polled with the Newest policy (volatile QoS{1}) and kept in node state once received. The cycle is skipped while odometry, acceleration or the trajectory were never received; their age is never checked.
- **Citation:**
  - autoware_core@1.10.0:planning/autoware_velocity_smoother/src/node.cpp:L66 ""~/input/trajectory", 1, std::bind(&VelocitySmootherNode::onCurrentTrajectory, this, _1));", L60 "pub_trajectory_ = create_publisher<Trajectory>("~/output/trajectory", 1);", L63 ""~/output/current_velocity_limit_mps", rclcpp::QoS{1}.transient_local());", L466 "current_odometry_ptr_ = sub_current_odometry_->take_data();", L468 "external_velocity_limit_ptr_ = sub_external_velocity_limit_->take_data();", L440 "if (!current_odometry_ptr_ || !base_traj_raw_ptr_ || !current_acceleration_ptr_) {"
  - autoware_core@1.10.0:planning/autoware_velocity_smoother/include/autoware/velocity_smoother/node.hpp:L97 "this, "/localization/kinematic_state");", L103 "VelocityLimit, autoware_utils_rclcpp::polling_policy::Newest>::SharedPtr", L106 "this, "~/input/external_velocity_limit_mps");"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/preset/default_preset.yaml:L137-L138 "name: velocity_smoother_type" "default: JerkFiltered"
- **Status:** adopted

### AWF-PLN-012 — external velocity limit selector: event-driven, lowest limit wins, volatile output
- **Class:** 1 (AWF)
- **Applies to:** autoware_external_velocity_limit_selector/launch/external_velocity_limit_selector.contract.yaml — nodes.external_velocity_limit_selector
- **Statement:** The selector has no timer: each arriving API limit (QoS{1} transient_local), internal candidate (QoS{10} transient_local, from motion_velocity_planner and the MRM comfortable-stop operator) or clear command (QoS{10} transient_local) updates a table keyed by sender and publishes the hardest limit once, depth 1, volatile, to /planning/scenario_planning/max_velocity. With an empty table the limit is the planning `max_vel` (AWF-SYS-037). Nothing is published before the first input arrives.
- **Citation:** autoware_universe@0.53.2:planning/autoware_external_velocity_limit_selector/src/external_velocity_limit_selector_node.cpp:L123 ""input/velocity_limit_from_api", rclcpp::QoS{1}.transient_local(),", L127 ""input/velocity_limit_from_internal", rclcpp::QoS{10}.transient_local(),", L131 ""input/velocity_limit_clear_command_from_internal", rclcpp::QoS{10}.transient_local(),", L136 "this->create_publisher<VelocityLimit>("output/external_velocity_limit", 1);", L152, L164, L179 "publishVelocityLimit(velocity_limit);", L247 "default_velocity_limit.max_velocity = param.max_vel;"
- **Inputs:** AWF-SYS-037 (max_vel), AWF-SYS-017 (comfortable-stop operator publishes its candidate transient_local)
- **Status:** adopted

### AWF-PLN-013 — hazard lights selector: 10 Hz OR of cached commands
- **Class:** 1 (AWF)
- **Applies to:** autoware_hazard_lights_selector/launch/hazard_lights_selector.contract.yaml — nodes.autoware_hazard_lights_selector
- **Statement:** A timer of period 1000/`update_rate` ms (integer, 100 ms) publishes /planning/hazard_lights_cmd (depth 1): ENABLE if the last planning command or the last system command was ENABLE. The two inputs (depth 1) are stored in callbacks without an age check.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/common/autoware_hazard_lights_selector/hazard_lights_selector.param.yaml:L16 "update_rate: 10  # Hz"
  - autoware_universe@0.53.2:planning/autoware_hazard_lights_selector/src/node.cpp:L35 "const auto period_ms = 1000 / params_.update_rate;", L40 ""input/planning/hazard_lights_command", 1,", L44 ""input/system/hazard_lights_command", 1,", L50 ""output/hazard_lights_command", 1);", L61 "hazard_lights_command_from_planning_ = msg;", L77 "if (hazard_lights_command_from_planning_) {"
- **Status:** adopted

### AWF-PLN-014 — planning validator: trajectory-triggered, standalone, gate to /planning/trajectory
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_validator/launch/planning_validator.contract.yaml — nodes.planning_validator
- **Statement:** The validator is a standalone process. It runs once per arriving /planning/scenario_planning/velocity_smoother/trajectory (QoS{1}) and publishes /planning/trajectory and its status (depth 1). Kinematics, acceleration, obstacle pointcloud (SensorDataQoS depth 1), traffic signals and operation mode are polled; route and map are transient_local. It publishes nothing until trajectory, kinematics, acceleration, pointcloud and route/map have each been received once. While Autoware is not in autonomous control the verdicts are reset to valid.
- **Citation:**
  - autoware_universe@0.53.2:planning/planning_validator/autoware_planning_validator/launch/planning_validator.launch.xml:L46 "<node pkg="autoware_planning_validator" exec="autoware_planning_validator_node" name="planning_validator" namespace="" output="both">"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_launch/launch/planning.launch.xml:L191 "<let name="validator_input_trajectory" value="/planning/scenario_planning/velocity_smoother/trajectory"", L195 "<arg name="output_trajectory" value="/planning/trajectory"/>"
  - autoware_universe@0.53.2:planning/planning_validator/autoware_planning_validator/src/node.cpp:L36 ""~/input/trajectory", rclcpp::QoS{1},", L44 "pub_traj_ = create_publisher<Trajectory>("~/output/trajectory", 1);", L45 "pub_status_ = create_publisher<PlanningValidatorStatus>("~/output/validation_status", 1);", L136 "if (!isDataReady()) return;", L155 "if (!flag_autonomous_control_enabled_) {"
  - autoware_universe@0.53.2:planning/planning_validator/autoware_planning_validator/include/autoware/planning_validator/types.hpp:L120 "if (!obstacle_pointcloud) {", L124 "if (!route_handler->isHandlerReady()) {"
- **Status:** adopted

### AWF-PLN-015 — validator handling of an invalid trajectory
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_validator/launch/planning_validator.contract.yaml — nodes.planning_validator.paths.soft_stop (handling 2; the default handling is recorded in its comment)
- **Statement:** When a check fails, the validator publishes according to the most severe handling type requested by the failing checks: 0 the invalid trajectory as it is, 1 the last valid trajectory, 2 a soft stop on the last valid trajectory (-1.0 m/s^2, 0.3 m/s^3). The default is 0; only the trajectory-shift check requests 2. With no valid trajectory in the past it publishes nothing.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/common/planning_validator/planning_validator.param.yaml:L22 "default_handling_type: 0", L34 "soft_stop_deceleration: -1.0 # [m/s^2]", L35 "soft_stop_jerk_lim: 0.3 # [m/s^3]"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/common/planning_validator/trajectory_checker.param.yaml:L66 "handling_type: 2  # handling types are defined in common planning validator parameters"
  - autoware_universe@0.53.2:planning/planning_validator/autoware_planning_validator/src/node.cpp:L208-L209 "if (handling_type == InvalidTrajectoryHandlingType::PUBLISH_AS_IT_IS) {" "pub_traj_->publish(*data->current_trajectory);", L217-L218 "if (!data->last_valid_trajectory) {" "// trajectory is not published.", L234 "if (handling_type == InvalidTrajectoryHandlingType::USE_PREVIOUS_RESULT_WITH_SOFT_STOP) {"
- **Status:** adopted

### AWF-PLN-016 — validator trajectory-checker thresholds
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_validator/launch/planning_validator.contract.yaml — header comment (thresholds are functional, not timing; recorded so a deployment sees them)
- **Statement:** interval 100.0 m, curvature 1.0 1/m, relative angle 2.0 rad, lateral acceleration 9.8 m/s^2, longitudinal acceleration -9.8 / 9.8 m/s^2, lateral jerk 7.0 m/s^3, steering 1.414 rad, steering rate 10.0 rad/s, distance deviation 100.0 m, longitudinal distance deviation 1.0 m, velocity deviation 100.0 m/s, yaw deviation 1.5708 rad, forward length (deceleration -3.0 m/s^2, margin 2.0 m), trajectory shift (lateral 0.5 m, forward 1.0 m, backward 0.1 m). A violation is a diagnostic ERROR on the first occurrence (`diag_error_count_threshold` 0).
- **Citation:** autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/common/planning_validator/trajectory_checker.param.yaml:L19 "threshold: 100.0", L22 "threshold: 1.0", L25 "threshold: 2.0 # (= 115 degree)", L28 "threshold: 9.8", L31 "threshold: -9.8", L34 "threshold: 9.8", L37 "threshold: 7.0", L40 "threshold: 1.414", L43 "threshold: 10.0", L46 "threshold: 100.0", L49 "threshold: 1.0", L52 "threshold: 100.0", L55 "threshold: 1.5708 # (= 90 degrees)", L59 "acceleration: -3.0", L60 "margin: 2.0", L63 "lat_shift_th: 0.5", L64 "forward_shift_th: 1.0", L65 "backward_shift_th: 0.1"; autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/common/planning_validator/planning_validator.param.yaml:L29 "diag_error_count_threshold: 0"
- **Status:** adopted

### AWF-PLN-017 — validator latency check 1.0 s from the planning tick
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_validator/launch/planning_validator.contract.yaml — nodes.planning_validator.sub.trajectory.max_outage
- **Statement:** The latency checker judges now - header.stamp of the incoming trajectory (the behavior path planner tick, AWF-PLN-004) against `latency_checker.threshold` = 1.0 s and reports "trajectory_validation_latency". It requests no handling type, so with the default handling a late trajectory is still published.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/common/planning_validator/latency_checker.param.yaml:L17 "enable: true", L18 "threshold: 1.0"
  - autoware_universe@0.53.2:planning/planning_validator/autoware_planning_validator_latency_checker/src/latency_checker.cpp:L52 "const auto latency = (clock_->now() - current_trajectory.header.stamp).seconds();", L55 "status->is_valid_latency = latency <= latency_threshold_;", L63 "context_->diag_updater->add("trajectory_validation_latency", [&](auto & stat) {"
- **Status:** adopted

### AWF-PLN-018 — validator drops traffic signals older than 0.5 s
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_validator/launch/planning_validator.contract.yaml — nodes.planning_validator.sub.traffic_signals.max_outage
- **Statement:** The intersection checks ignore a traffic-signal message whose stamp is older than `th_traffic_light_timeout` = 0.5 s (treated as unknown). This is the only input age check in the planning chain that changes behaviour.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/common/planning_validator/planning_validator.param.yaml:L38 "th_traffic_light_timeout: 0.5 # [s]"
  - autoware_universe@0.53.2:planning/planning_validator/autoware_planning_validator/include/autoware/planning_validator/types.hpp:L218-L219 "const auto elapsed_time = (clock->now() - traffic_signals->stamp).seconds();" "if (elapsed_time > params.th_traffic_light_timeout) {"
- **Status:** adopted

### AWF-PLN-019 — validator diagnostics and their route into the graph
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_validator/launch/planning_validator.contract.yaml — nodes.planning_validator.paths.validate (diagnostic output); input to GAP-PLN-009
- **Statement:** The validator force-updates its diagnostics in the trajectory callback and, through the diagnostic updater, republishes the last status every 1.0 s. The planning diagnostic graph ANDs the routing state, two topic-rate checks (route, /planning/trajectory) and eleven validator checks (finite, interval, curvature, relative angle, lateral acceleration, acceleration, deceleration, steering, steering rate, velocity deviation, trajectory shift) into /autoware/planning, which gates the autonomous mode (AWF-SYS-022).
- **Citation:**
  - autoware_universe@0.53.2:planning/planning_validator/autoware_planning_validator/include/autoware/planning_validator/types.hpp:L244 "diag_updater->force_update();"
  - autoware_core@1.10.0:common/autoware_agnocast_wrapper/include/autoware/agnocast_wrapper/diagnostic_updater.hpp:L100 "explicit Updater(autoware::agnocast_wrapper::Node * node, double period = 1.0)"
  - autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/planning.yaml:L9-L11 "- { type: link, link: /autoware/planning/topic_rate_check/route }" "- { type: link, link: /autoware/planning/topic_rate_check/trajectory }" "- { type: link, link: /autoware/planning/trajectory_validation }", L16 "- { type: link, link: /autoware/planning/trajectory_validation/finite }", L26 "- { type: link, link: /autoware/planning/trajectory_validation/trajectory_shift }"
- **Inputs:** AWF-SYS-022, AWF-SYS-023
- **Status:** adopted

### AWF-PLN-020 — /planning/trajectory interface: reliable, volatile, depth 1, 10 s at 0.1 s
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_validator/launch/planning_validator.contract.yaml — nodes.planning_validator.pub.trajectory_out.qos; the trajectory_follower contract's reference_trajectory subscription
- **Statement:** The component interface spec fixes /planning/trajectory as reliable, volatile, depth 1; the validator publisher matches it. The documentation describes the trajectory as about 10 s long with points about 0.1 s apart. The route (/planning/route) is reliable, transient_local, depth 1.
- **Citation:**
  - autoware_core@1.10.0:common/autoware_component_interface_specs/include/autoware/component_interface_specs/planning.hpp:L72 "static constexpr char name[] = "/planning/trajectory";", L73 "static constexpr size_t depth = 1;", L74 "static constexpr auto reliability = RMW_QOS_POLICY_RELIABILITY_RELIABLE;", L75 "static constexpr auto durability = RMW_QOS_POLICY_DURABILITY_VOLATILE;", L66 "static constexpr auto durability = RMW_QOS_POLICY_DURABILITY_TRANSIENT_LOCAL;"
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/planning/index.md:L127 "The trajectory is usually 10 seconds long with a 0.1 second interval."
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/planning.md:L59 "| Trajectory     | `/planning/trajectory`"
- **Status:** adopted

### AWF-PLN-021 — documented planning rates: trajectory 10 Hz, localization 50 Hz, perception 10 Hz
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/planning.contract.yaml — header comment; inputs to GAP-PLN-002..-007
- **Statement:** AWF's temporal metrics give the trajectory update rate as 10 Hz (AWOV-011), the localization rate received by planning as 50 Hz (AWOV-009) and the perception rate as 10 Hz (AWOV-001); the planning response time (AWOV-010, beginning of planning to the trajectory consumed in control) has no reference value.
- **Citation:** autoware-documentation@e4a457b:docs/tutorials/others/defining-temporal-performance-metrics.md:L94 "| AWOV-011 | **Message rate** from CPA #21 to CPA #22             | Update rate of Trajectory message from Planning.", L92 "| AWOV-009 | **Message rate** from CPA #17 to CPA #19             | Update rate of Localization result received by Planning.", L84 "| AWOV-001 | **Message rate** from CPA #9 to CPA #18              | Update rate of result from Prediction to Planning.", L93 "| AWOV-010 | **Response time** from CPA #20 to CPA #23            | Processing time from beginning of Planning to consumption of Trajectory message in Control."
- **Status:** adopted

### AWF-PLN-022 — Autoware measures planning latency at the validator
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/planning.contract.yaml — event_chains.tick_to_trajectory (measurement point)
- **Statement:** The pipeline latency monitor takes the planning step's latency from the validator status (the latency of AWF-PLN-017: tick to validation) and adds a fixed 100 ms planning offset (AWF-SYS-039) inside its 1000 ms pipeline threshold (AWF-SYS-030). This is the only end-to-end planning latency Autoware observes.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/pipeline_latency_monitor/pipeline_latency_monitor.param.yaml:L44 "/planning/planning_validator/validation_status", L60 "- 100.0 # planning"
- **Inputs:** AWF-SYS-030, AWF-SYS-039, AWF-PLN-017
- **Status:** adopted

### AWF-PLN-023 — planning processes and containers
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/{behavior_planning,motion_planning}.contract.yaml — header comments (processes and containers)
- **Statement:** behavior_path_planner and behavior_velocity_planner share behavior_planning_container; elastic_band_smoother, path_optimizer and motion_velocity_planner share motion_planning_container (both component_container_mt in the resolved tree), all with use_intra_process_comms false. The scenario selector, velocity smoother, velocity limit selector, hazard lights selector and validator are standalone processes.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_launch/launch/scenario_planning/lane_driving/behavior_planning/behavior_planning.launch.xml:L192 "name="behavior_planning_container"", L236 "<extra_arg name="use_intra_process_comms" value="false"/>"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_launch/launch/scenario_planning/lane_driving/motion_planning/motion_planning.launch.xml:L74 "name="motion_planning_container"", L94 "<extra_arg name="use_intra_process_comms" value="false"/>"
- **Status:** adopted

### AWF-PLN-024 — mission planner: latched route and state, one-shot readiness timer
- **Class:** 1 (AWF)
- **Applies to:** autoware_mission_planner_universe/launch/mission_planner.contract.yaml — nodes.{mission_planner,route_selector}
- **Statement:** The mission planner publishes route and route state transient_local depth 1 (matching the interface spec of AWF-PLN-020); odometry is a depth-1 callback; a 0.1 s timer checks map and odometry until the route API is ready and is then cancelled. Route changes come through services, not on a period, so the mission planner is not on the periodic trajectory path.
- **Citation:** autoware_universe@0.53.2:planning/autoware_mission_planner_universe/src/mission_planner/mission_planner.cpp:L130 "pub_route_ = create_publisher<LaneletRoute>("~/route", durable_qos);", L131 "pub_state_ = create_publisher<RouteState>("~/state", durable_qos);", L107 ""~/input/odometry", rclcpp::QoS(1), std::bind(&MissionPlanner::on_odometry, this, _1));", L137 "this, get_clock(), 0.1s, [this] { check_initialization(); });", L196 "data_check_timer_->cancel();"
- **Status:** adopted

### AWF-PLN-025 — informational planning nodes at 10 Hz
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_evaluator/launch/planning_evaluator.contract.yaml, autoware_remaining_distance_time_calculator/launch/remaining_distance_time_calculator.contract.yaml — paths.*.trigger, sub.*, pub.*
- **Statement:** The planning evaluator runs on a hard-coded 100 ms timer and publishes metrics depth 1; the remaining distance/time calculator (enabled by the default preset) runs at `update_rate` = 10 Hz and publishes reliable, volatile, depth 10. Neither feeds the trajectory path or a diagnostic-graph unit.
- **Citation:**
  - autoware_universe@0.53.2:evaluator/autoware_planning_evaluator/src/planning_evaluator_node.cpp:L56 "this, get_clock(), 100ms, std::bind(&PlanningEvaluatorNode::onTimer, this));", L138 "metrics_pub_ = create_publisher<MetricArrayMsg>("~/metrics", 1);"
  - autoware_universe@0.53.2:planning/autoware_remaining_distance_time_calculator/config/remaining_distance_time_calculator.param.yaml:L3 "update_rate: 10.0"
  - autoware_universe@0.53.2:planning/autoware_remaining_distance_time_calculator/src/remaining_distance_time_calculator_node.cpp:L72 "rclcpp::QoS(rclcpp::KeepLast(10)).durability_volatile().reliable());", L82 "const auto period_ns = rclcpp::Rate(param.update_rate).period();"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/preset/default_preset.yaml:L169-L170 "name: launch_remaining_distance_time_calculator" "default: "true""
- **Status:** adopted

### AWF-PLN-026 — parking scenario nodes at 10 Hz
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/parking.contract.yaml — nodes.{costmap_generator,freespace_planner}.paths.*.trigger
- **Statement:** The costmap generator and the freespace planner run on timers of `update_rate` = 10 Hz; they produce output only while the scenario selector selects PARKING.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/common/costmap_generator.param.yaml:L19 "update_rate: 10.0"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/parking/freespace_planner/freespace_planner.param.yaml:L19 "update_rate: 10.0"
  - autoware_universe@0.53.2:planning/autoware_costmap_generator/src/costmap_generator.cpp:L183 "const auto period_ns = rclcpp::Rate(param_->update_rate).period();"
  - autoware_universe@0.53.2:planning/autoware_freespace_planner/src/autoware_freespace_planner/freespace_planner_node.cpp:L110 "const auto period_ns = rclcpp::Rate(node_param_.update_rate).period();"
- **Status:** adopted

### AWF-PLN-027 — topic monitor on /planning/trajectory
- **Class:** 1 (AWF)
- **Applies to:** input to GAP-PLN-007 (the monitor itself is the component_state_monitor contract's, AWF-SYS-024)
- **Statement:** The planning output is watched by topic_state_monitor_scenario_planning_trajectory with warn 5 Hz, error 1 Hz and a 1.0 s timeout; it is the only detector of a silent planning output that reaches the graph.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/component_state_monitor/topics.yaml:L96 "node_name_suffix: scenario_planning_trajectory", L97 "topic: /planning/trajectory", L101 "warn_rate: 5.0", L102 "error_rate: 1.0", L103 "timeout: 1.0"
- **Inputs:** AWF-SYS-024
- **Status:** adopted

### AWF-PLN-028 — API maximum-velocity input is documented
- **Class:** 1 (AWF)
- **Applies to:** autoware_external_velocity_limit_selector/launch/external_velocity_limit_selector.contract.yaml — topics./planning/scenario_planning/max_velocity_default (external: pub); also behavior_planning.contract.yaml for the behavior velocity planner's subscription
- **Statement:** The planning interface documents /planning/scenario_planning/max_velocity_default as the maximum velocity the operator sets; the velocity limit selector and the behavior velocity planner subscribe to it transient_local. In the default tree no node publishes it (Findings 7).
- **Citation:**
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/planning.md:L41 "| Max velocity           | `/planning/scenario_planning/max_velocity_default`"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_launch/launch/scenario_planning/lane_driving/behavior_planning/behavior_planning.launch.xml:L202 "<remap from="~/input/external_velocity_limit_mps" to="/planning/scenario_planning/max_velocity_default"/>"
- **Status:** adopted

### AWF-PLN-029 — goal pose visualizer echoes the latched route goal
- **Class:** 1 (AWF)
- **Applies to:** autoware_mission_planner_universe/launch/goal_pose_visualizer.contract.yaml — nodes.goal_pose_visualizer.{sub,pub}
- **Statement:** The goal pose visualizer subscribes the route transient_local depth 1 and, in that callback, publishes the route's goal pose transient_local depth 1. It is informational: nothing on the trajectory path reads its output.
- **Citation:** autoware_universe@0.53.2:planning/autoware_mission_planner_universe/src/goal_pose_visualizer/goal_pose_visualizer.cpp:L25 ""input/route", rclcpp::QoS{1}.transient_local(),", L28 "create_publisher<PoseStamped>("output/goal_pose", rclcpp::QoS{1}.transient_local());"
- **Status:** adopted

### AWF-PLN-030 — manual lane change handler: stored inputs, asynchronous call to the mission planner
- **Class:** 1 (AWF)
- **Applies to:** autoware_manual_lane_change_handler/launch/manual_lane_change_handler.contract.yaml — nodes.manual_lane_change_handler.{sub,cli}
- **Statement:** The handler stores the map (QoS(10).transient_local()), odometry (QoS(1)) and route (QoS(1).transient_local(), absolute /planning/mission_planning/route) in their callbacks and polls the reroute availability (default QoS{1}). Its set_preferred_lane service sends SetPreferredPrimitive to /planning/mission_planning/mission_planner/set_preferred_primitive asynchronously and takes the response in a callback, after waiting up to 5 s for the server to exist.
- **Citation:** autoware_universe@0.53.2:planning/autoware_manual_lane_change_handler/src/manual_lane_change_handler.cpp:L31 ""~/input/vector_map", rclcpp::QoS(10).transient_local(),", L37 ""~/input/odometry", rclcpp::QoS(1),", L41 ""/planning/mission_planning/route", rclcpp::QoS(1).transient_local(),", L49 ""/planning/mission_planning/mission_planner/set_preferred_primitive");", L144 "if (!client_->wait_for_service(std::chrono::seconds(5))) {", L202 "auto future = client_->async_send_request("; autoware_universe@0.53.2:planning/autoware_manual_lane_change_handler/src/manual_lane_change_handler.hpp:L100 "sub_reroute_availability_{this, "~/input/reroute_availability"};"
- **Status:** adopted

### AWF-PLN-031 — lane change candidate search time limit 50 ms
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/behavior_planning.contract.yaml — nodes.behavior_path_planner.paths.plan.max_latency (input to GAP-PLN-013)
- **Statement:** A lane change module stops generating and checking candidate paths once `time_limit` = 50 ms has passed since its search started; the check runs before each candidate, so one candidate's evaluation can overrun it. The left and right lane change modules are both launched by default, each with this limit. This is the only compute allowance Autoware states for a part of the behavior path planner's tick: the designers allow one module half the 100 ms period.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/lane_driving/behavior_planning/behavior_path_planner/lane_change/lane_change.param.yaml:L4 "time_limit: 50.0 # [ms]"
  - autoware_universe@0.53.2:planning/behavior_path_planner/autoware_behavior_path_lane_change_module/src/scene.cpp:L1204 "if (stop_watch_.toc(__func__) >= lane_change_parameters_->time_limit) {", L1323 "if (stop_watch_.toc(__func__) >= lane_change_parameters_->time_limit) {"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/preset/default_preset.yaml:L22-L26 "name: launch_lane_change_right_module" "default: "true"" "name: launch_lane_change_left_module" "default: "true""
- **Status:** adopted

### AWF-PLN-032 — path optimizer documents one onPath call at 20.7 ms
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/motion_planning.contract.yaml — nodes.path_optimizer.paths.optimize.max_latency (input to GAP-PLN-013)
- **Statement:** The path optimizer's debug documentation shows the calculation-time breakdown of one onPath call: 20.737 ms in total, of which 12.8 ms is the MPT (OSQP init 6.9 ms, solve 2.8 ms) and 5.0 ms debug-marker publication. It is an example run on an unstated machine and scene, not a bound; its README's "Computation time" section reads "under construction". It is the only stage computation time Autoware documents for the lane-driving path.
- **Citation:**
  - autoware_universe@0.53.2:planning/autoware_path_optimizer/docs/debug.md:L130 "onPath:= 20.737 [ms]", L120 "getModelPredictiveTrajectory:= 12.782 [ms]"
  - autoware_universe@0.53.2:planning/autoware_path_optimizer/README.md:L202 "- under construction"
- **Status:** adopted

### AWF-PLN-033 — planning factor publishers: one topic per module, depth 1
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/behavior_planning.contract.yaml — nodes.behavior_path_planner.pub.factors_*, nodes.behavior_velocity_planner.pub.factors_*; motion_planning.contract.yaml — nodes.motion_velocity_planner.pub.factors_*
- **Statement:** Every planning module reports its stop, slow-down and shift decisions through the planning factor interface, which creates one publisher /planning/planning_factors/<name> (PlanningFactorArray, QoS depth 1: reliable, volatile) on the module's host node. The AD API reads them (AWF-API-013).
- **Citation:**
  - autoware_core@1.10.0:planning/autoware_planning_factor_interface/include/autoware/planning_factor_interface/planning_factor_interface.hpp:L52-L53 "pub_factors_{node->template create_publisher<PlanningFactorArray>(" ""/planning/planning_factors/" + name, 1)},"
- **Status:** adopted

### AWF-PLN-034 — behavior path planner publishes its own and each loaded module's factors per tick
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/behavior_planning.contract.yaml — nodes.behavior_path_planner.pub.factors_*, paths.plan.output, topics./planning/planning_factors/{behavior_path_planner, static_obstacle_avoidance, avoidance_by_lane_change, lane_change_left, lane_change_right, start_planner, goal_planner}
- **Statement:** The node owns the behavior_path_planner factor (the turn signal toward an intersection) and publishes it from the tick's turn-signal step; each loaded module manager owns a factor named after the module, and the planner manager publishes all of them at the end of every run(), so every factor topic is published once per 10 Hz tick (empty when the module has nothing to report). The modules loaded are the preset's launch_* args (behavior_planning.launch.xml builds launch_modules from them); the default preset loads static_obstacle_avoidance, avoidance_by_lane_change, lane_change_left/right, start_planner, goal_planner, side_shift and bidirectional_traffic. side_shift and bidirectional_traffic factors have no reader in the tree and are not declared.
- **Citation:**
  - autoware_universe@0.53.2:planning/behavior_path_planner/autoware_behavior_path_planner/src/behavior_path_planner_node.cpp:L39 "std::make_unique<PlanningFactorInterface>(this, "behavior_path_planner")}", L548 "planning_factor_interface_->publish();"
  - autoware_universe@0.53.2:planning/behavior_path_planner/autoware_behavior_path_planner_common/src/interface/scene_module_manager_interface.cpp:L68 "planning_factor_interface_ = std::make_shared<PlanningFactorInterface>(node, name_);"
  - autoware_universe@0.53.2:planning/behavior_path_planner/autoware_behavior_path_planner/src/planner_manager.cpp:L203 "m->publish_planning_factors();"
  - module names: autoware_universe@0.53.2:planning/behavior_path_planner/autoware_behavior_path_static_obstacle_avoidance_module/include/autoware/behavior_path_static_obstacle_avoidance_module/manager.hpp:L34 "StaticObstacleAvoidanceModuleManager() : SceneModuleManagerInterface{"static_obstacle_avoidance"}"; autoware_behavior_path_lane_change_module/include/autoware/behavior_path_lane_change_module/manager.hpp:L64 ": LaneChangeModuleManager("lane_change_right", ...", L73 ": LaneChangeModuleManager("lane_change_left", ..."; autoware_behavior_path_avoidance_by_lane_change_module/src/manager.hpp:L42 ""avoidance_by_lane_change", ..."; autoware_behavior_path_start_planner_module/include/autoware/behavior_path_start_planner_module/manager.hpp:L33 "SceneModuleManagerInterface{"start_planner"}"; autoware_behavior_path_goal_planner_module/include/autoware/behavior_path_goal_planner_module/manager.hpp:L37 "SceneModuleManagerInterface{"goal_planner"}"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/preset/default_preset.yaml:L9-L47 (behavior path modules: launch_static_obstacle_avoidance "true", ... launch_dynamic_obstacle_avoidance "false")
- **Status:** adopted

### AWF-PLN-035 — behavior velocity planner publishes each loaded module's factors per path
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/behavior_planning.contract.yaml — nodes.behavior_velocity_planner.pub.factors_*, paths.plan.output, topics./planning/planning_factors/{blind_spot, crosswalk, walkway, traffic_light, intersection, detection_area, virtual_traffic_light, no_stopping_area, stop_line}
- **Statement:** Each loaded module's manager owns a factor named after the module (getModuleName) and publishes it at the end of its planning pass, which runs in the path_with_lane_id callback; so each factor topic is published once per path. The default preset loads crosswalk, walkway, traffic_light, intersection, blind_spot, detection_area, virtual_traffic_light, no_stopping_area and stop_line (the experimental plugins of behavior_planning.launch.xml). The intersection manager also owns intersection_occlusion, which nothing reads; it is not declared.
- **Citation:**
  - autoware_core@1.10.0:planning/behavior_velocity_planner/autoware_behavior_velocity_planner_common/include/autoware/behavior_velocity_planner_common/experimental/scene_module_interface.hpp:L148-L150 "planning_factor_interface_ = std::make_shared<planning_factor_interface::PlanningFactorInterface>(&node, module_name, enable_console_output, throttle_duration_ms);", L205 "planning_factor_interface_->publish();" (in modifyPathVelocity)
  - autoware_universe@0.53.2:planning/behavior_velocity_planner/autoware_behavior_velocity_traffic_light_module/src/experimental/manager.cpp:L96 "planning_factor_interface_->publish();" (its own modifyPathVelocity)
  - autoware_universe@0.53.2:planning/behavior_velocity_planner/autoware_behavior_velocity_intersection_module/src/experimental/manager.cpp:L307-L308 "std::make_shared<planning_factor_interface::PlanningFactorInterface>(" "&node, "intersection_occlusion", ..."
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_launch/launch/scenario_planning/lane_driving/behavior_planning/behavior_planning.launch.xml:L218 "<param name="launch_modules" value="$(var behavior_velocity_planner_launch_modules)"/>"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/preset/default_preset.yaml:L49-L91 (behavior velocity modules)
- **Status:** adopted

### AWF-PLN-036 — five factor topics the AD API reads have no publisher with the default preset
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/behavior_planning.contract.yaml — topics comment (planning factors); motion_planning.contract.yaml — the surround obstacle checker is not contracted; the five dangling-entity deviations in autoware_default_adapi_universe/launch/default_adapi.contract.yaml (deviations, topics./planning/planning_factors/{dynamic_obstacle_avoidance, roundabout, merge_from_private, occlusion_spot, surround_obstacle_checker})
- **Statement:** The default preset does not load dynamic_obstacle_avoidance, roundabout, merge_from_private, occlusion_spot or the surround obstacle checker node, so their factor publishers do not exist; the API subscribes them anyway. The contracts do not declare these publishers, and the API's subscriptions dangle: the check states the default tree as it is. A deployment that enables one adds its endpoint and topic, the endpoint under the module's launch_* arg (if: on the endpoint, rlm v0.3.60) as the loaded modules' factor publishers are.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/preset/default_preset.yaml:L17 "default: "false"" (launch_dynamic_obstacle_avoidance), L64 (launch_roundabout_module), L67 (launch_merge_from_private_module), L85 (launch_occlusion_spot_module), L146 (launch_surround_obstacle_checker)
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_launch/launch/scenario_planning/lane_driving/motion_planning/motion_planning.launch.xml:L220 "<group if="$(var launch_surround_obstacle_checker)">"
  - autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/planning.cpp:L215-L244 "std::vector<std::string> factor_topics = {" ... ""/planning/planning_factors/roundabout"};"
- **Status:** adopted

### AWF-PLN-037 — motion velocity planner publishes each loaded module's factors per trajectory
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/motion_planning.contract.yaml — nodes.motion_velocity_planner.pub.factors_*, paths.plan.output, topics./planning/planning_factors/{obstacle_stop, obstacle_slow_down, obstacle_cruise, dynamic_obstacle_stop, run_out}
- **Statement:** plan_velocities calls each loaded plugin's plan() and then its publish_planning_factor(), inside the trajectory callback, so each factor topic is published once per trajectory. The default preset loads obstacle_stop, obstacle_slow_down, obstacle_cruise, dynamic_obstacle_stop, out_of_lane, obstacle_velocity_limiter, run_out, boundary_departure_prevention and road_user_stop; out_of_lane and road_user_stop factors have no reader in the tree and are not declared; the velocity limiter and boundary departure modules publish none.
- **Citation:**
  - autoware_core@1.10.0:planning/motion_velocity_planner/autoware_motion_velocity_planner/src/planner_manager.cpp:L97 "plugin->publish_planning_factor();"
  - autoware_core@1.10.0:planning/motion_velocity_planner/autoware_motion_velocity_obstacle_stop_module/src/obstacle_stop_module.cpp:L149-L150 "std::make_unique<autoware::planning_factor_interface::PlanningFactorInterface>(" "&node, "obstacle_stop");"
  - autoware_universe@0.53.2:planning/motion_velocity_planner/autoware_motion_velocity_obstacle_slow_down_module/src/obstacle_slow_down_module.cpp:L202 "&node, "obstacle_slow_down");", autoware_motion_velocity_obstacle_cruise_module/src/obstacle_cruise_module.cpp:L114 "&node, "obstacle_cruise");", autoware_motion_velocity_dynamic_obstacle_stop_module/src/dynamic_obstacle_stop_module.cpp:L49 "&node, "dynamic_obstacle_stop");", autoware_motion_velocity_run_out_module/src/run_out_module.cpp:L87 "&node, "run_out");"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/preset/default_preset.yaml:L107-L134 (motion velocity planner modules)
- **Status:** adopted

### AWF-PLN-038 — three factor topics the AD API reads have no producer in Autoware 2.1.0
- **Class:** 1 (AWF)
- **Applies to:** autoware_planning_launch/launch/planning.contract.yaml — topics./planning/planning_factors/{motion_velocity_planner, obstacle_cruise_planner, obstacle_stop_planner} (external: pub)
- **Statement:** The API subscribes /planning/planning_factors/obstacle_cruise_planner, obstacle_stop_planner and motion_velocity_planner, but no planning factor interface in the 2.1.0 sources is created with those names (the obstacle cruise and stop planners became motion velocity planner modules, whose factors are obstacle_cruise and obstacle_stop; the motion velocity planner node owns none). Only a deployment's own planner could publish them, so the producer side is marked external.
- **Citation:**
  - autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/planning.cpp:L224 ""/planning/planning_factors/obstacle_cruise_planner",", L225 ""/planning/planning_factors/obstacle_stop_planner",", L236 ""/planning/planning_factors/motion_velocity_planner","
  - the publisher list of AWF-PLN-034, -035, -037 (every PlanningFactorInterface construction in planning/; none uses these names)
- **Status:** adopted

## Class 2 — missing from AWF

### GAP-PLN-001 — periodic planning paths finish within their period
- **Class:** 2 (missing from AWF)
- **Applies to:** each timer path's max_latency equal to its period: scenario_selector.contract.yaml — paths.select; hazard_lights_selector.contract.yaml — paths.select; parking.contract.yaml — costmap_generator.paths.generate, freespace_planner.paths.plan; planning_evaluator.contract.yaml — paths.evaluate; remaining_distance_time_calculator.contract.yaml — paths.compute (all 100 ms). The behavior path planner's tick is held to 80 ms by GAP-PLN-013, which implies this deadline
- **Statement:** Each periodic planning callback completes within its own period (implicit deadline = period), with the period read from the parameter the node reads (planning_hz, update_rate) or the hard-coded 100 ms.
- **Reason:** Autoware states the rates (AWF-PLN-001, -010, -013, -025, -026) but no deadline. Without one a timer path is unschedulable for the mapper and an overrun silently delays the next release; for the behavior path planner an overrun lowers the trajectory rate below the documented 10 Hz (AWF-PLN-021) and starts the GAP-PLN-007 outage clock. Implicit deadline = period is the standard periodic task model (Liu and Layland 1973), as in GAP-CTL-020.
- **Inputs:** AWF-PLN-001, AWF-PLN-010, AWF-PLN-013, AWF-PLN-025, AWF-PLN-026
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (no deadline, no overrun detection; the behavior path planner's run time on a real map has never been stated against 100 ms)

### GAP-PLN-002 — every event-driven stage keeps up with the 10 Hz path
- **Class:** 2 (missing from AWF)
- **Applies to:** scenario_selector.contract.yaml — paths.relay_parking.max_latency. The stages of the lane-driving trajectory path (behavior velocity planner, elastic band smoother, path optimizer, motion velocity planner, scenario selector relay, velocity smoother, validator) carry GAP-PLN-013's tighter allocations, which imply this bound
- **Statement:** Each event-driven stage completes the processing of one message within one planning period (1/planning_hz = 100 ms), and the sum over the chain obeys GAP-PLN-003.
- **Reason:** Every stage subscribes with depth 1 (AWF-PLN-005, -007, -008, -010, -011, -014). A stage slower than the arrival period does not queue: the newer path overwrites the waiting one, so the trajectory rate seen by control falls below 10 Hz (AWF-PLN-021) and the output is built from an older tick. Stages in one container (AWF-PLN-023) share the container's threads, so their budgets also bound each other's interference.
- **Inputs:** AWF-PLN-001, AWF-PLN-023
- **Status:** proposed (restated 2026-12-20: it no longer applies to external_velocity_limit_selector, whose inputs are not the 10 Hz path; GAP-PLN-015 replaces it there)
- **Autoware 2.1.0 meets it:** unknown — measure (each node publishes ~/debug/processing_time_ms; no node compares it with a budget)

### GAP-PLN-003 — planning tick to /planning/trajectory within 200 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_planning_launch/launch/planning.contract.yaml — event_chains.tick_to_trajectory.max_latency (from /planning/scenario_planning/lane_driving/behavior_planning/path_with_lane_id, the tick's output, to /planning/trajectory: an event chain starts at a topic, and the checker charges the behavior path planner's path and its timer from there)
- **Statement:** From the behavior path planner tick (the header.stamp it writes) to the publication of the trajectory built from it on /planning/trajectory: at most 2 planning periods (200 ms at planning_hz 10).
- **Reason:** AWF bounds this latency nowhere (AWOV-010 has no reference value, AWF-PLN-021). Its only checks are 1.0 s gates (scenario selector AWF-PLN-010, validator AWF-PLN-017) that are 10 planning periods wide; at Autoware's sample ODD speed (4.17 m/s) 1.0 s is 4.2 m of travel on a stale plan, most of the 5.0 m obstacle stop margin (AWF-SYS-038). Arithmetic: one period (100 ms) for the seven-stage compute (GAP-PLN-002 bounds each stage by a period, so the pipeline is throughput-stable only if the whole chain fits about one period of compute) plus one period of slack for the stages that share a container and the five inter-process hops. The bound is consistent with Autoware's own latency model, which adds a fixed 100 ms planning offset to the measured part (AWF-PLN-022, AWF-SYS-039), and with the 0.5 s response delay the behavior velocity modules assume (AWF-PLN-006): 200 ms planning + 30 ms control (AWF-CTL-001) + 200 ms vehicle (AWF-SYS-039) = 430 ms < 500 ms.
- **Inputs:** AWF-PLN-001, AWF-PLN-004, AWF-PLN-006, AWF-PLN-022, AWF-SYS-039, AWF-SYS-038, AWF-CTL-001
- **Check:** from the tick, GAP-PLN-013's allocations give 80 + 110 = 190 ms, inside 200 ms. The chain passes from play_launch 1de76c7b, which treats the path that publishes the chain's input as its stimulus and charges it nothing (#86, #118). Before that, the behavior path planner's timer path was charged its period + its budget, 290 ms, as if the chain started a tick before the tick. play_launch a115600c (rlm v0.3.50, `reads:`): 110 ms against 200 ms, unchanged by naming each stage's polled inputs in its path's `reads:`.
- **Status:** proposed (measurement)
- **Autoware 2.1.0 meets it:** unknown — measure (the validator status carries exactly this latency, AWF-PLN-017; Autoware only alarms at 1.0 s)

### GAP-PLN-004 — obstacle data to a trajectory that reflects it within 290 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_planning_launch/launch/planning.contract.yaml — event_chains.objects_to_trajectory.max_latency = 290 ms + 3 × hop_same_host (320 ms in the sample), event_chains.obstacle_pointcloud_to_trajectory.max_latency = 290 ms (perception sample arriving at motion_velocity_planner / behavior_velocity_planner to /planning/trajectory)
- **Statement:** A new objects or obstacle-pointcloud message is reflected in /planning/trajectory within 290 ms of its arrival at planning plus the hops of its route that name a link (300 ms as first derived; see the reason): for objects 290 ms + 3 × hop_same_host, 320 ms at the sample deployment.
- **Reason:** The obstacle modules poll their inputs when a path arrives (AWF-PLN-005, -008), and paths arrive once per tick (AWF-PLN-001), so a message that arrives just after a take waits one planning period (100 ms) before it is used; the chain from that take to the output is bounded by GAP-PLN-003 (200 ms, a conservative bound since the motion velocity planner is late in the chain). 100 + 200 = 300 ms. This is the planning share of the obstacle reaction that the e2e register sums with perception and control; AWF states none of it. The e2e register allocates planning 290 ms on the same ends (GAP-E2E-003: 100 ms wait + 190 ms pipeline), and play_launch refuses a subsystem chain wider than its ancestor on the same ends (`latency-bound-overflow`, an error), so the contract states the same. The 190 ms pipeline is divided among the stages by GAP-PLN-013 (tick 80 ms + seven stages 110 ms). Both are compute: since the hops name their class's link (#130) the checker charges the three same_host hops of the route that name one (into the scenario selector, the velocity smoother and the validator), so since #131 both allocations add 3 × hop_same_host from the deployment (GAP-PLT-004): 220 ms event segment + 100 ms sampling = 320 ms at the sample deployment, which fits exactly. obstacle_pointcloud_to_trajectory keeps 290 ms: its critical route (the validator's wait) crosses no hop the checker charges.
- **Inputs:** GAP-PLN-003, AWF-PLN-001, AWF-PLN-005, AWF-PLN-008, AWF-PLN-021, GAP-E2E-003
- **Check:** play_launch a115600c (rlm v0.3.50) charges a sampled read the wait for its reader's next release, and each planner's trajectory or path callback names its polled inputs in `reads:` (AWF-PLN-005, -008, -014). objects_to_trajectory: 290 ms against 290 ms (the tick route: 100 ms + 190 ms); play_launch cae5bf4a, which charges the linked hops, 320 ms against 290 ms + 3 × hop_same_host = 320 ms (#131). obstacle_pointcloud_to_trajectory: 1010 ms against 290 ms, and the chain fails. The route is the validator's: its collision checkers judge the cached cloud only when the next trajectory arrives (AWF-PLN-014), and the only bound on that trigger is the 1.0 s latency check (AWF-PLN-017; the topic monitor also waits 1.0 s, AWF-PLN-027), so the read waits up to 1000 ms + the 10 ms validator. This is what Autoware's configuration allows, not a checker artefact. The budget is not raised. The contract reads the threshold from the deployment's parameters (planning_validator.contract.yaml), so the chain is judged with the deployment's own gate; the stock 1.0 s miss is recorded as a deviation in planning.contract.yaml (#128). A threshold of at most 0.2 s (REC-PLN-002) brings the validator route and the behavior velocity planner route to 210 ms (checked on a scratch copy, before the hops were charged), the chain passes and the deviation turns stale.
- **Status:** proposed (measurement)
- **Autoware 2.1.0 meets it:** unknown — measure

### GAP-PLN-005 — input age limits at the planners
- **Class:** 2 (missing from AWF)
- **Applies to:** behavior_planning.contract.yaml, motion_planning.contract.yaml, scenario_planning.contract.yaml, planning_validator.contract.yaml — sub.{objects}.max_outage = 300 ms − hop_same_host with link same_host and max_latency = hop_same_host, and sub.{odometry,acceleration}.max_latency = 100 ms with max_outage = 1 / planning_hz + take_jitter (behavior_path_planner's rate and the deployment's allowance, GAP-PLT-009; 110 ms in the sample; #161), with link same_host, the deployment's `$(var hop_same_host)` (GAP-PLT-004; 290, 90 and 10 ms in the sample, unsourced), on behavior_path_planner, behavior_velocity_planner, elastic_band_smoother, path_optimizer, motion_velocity_planner, velocity_smoother, planning_validator; sub.{odometry} max_publish_age = 11 ms + hop_same_host, sub.{acceleration} max_publish_age = 12 ms + 2 × hop_same_host (21 and 32 ms in the sample). The obstacle pointcloud and the occupancy grid moved to GAP-PLN-014 (#77).
- **Statement:** At the moment a planner takes an input, objects were published at most 300 ms earlier, odometry and acceleration at most 100 ms earlier (objects: max_latency h + max_outage X - h, h the bound of the same_host link, GAP-PLT-004, 10 ms in the sample, unsourced; odometry and acceleration: max_latency 100 ms, the age at the take, the polling cache's dwell included), and a poll that finds no fresh odometry or acceleration is an outage (max_outage = the polling period, 1 / planning_hz, plus the deployment's take jitter, the latest a take may start after its nominal instant, GAP-PLT-009). Odometry is published at most 21 ms and acceleration at most 32 ms after its header.stamp (max_publish_age, the localization budgets), so they are at most 121 ms and 132 ms old by their stamp. The objects carry the tracker's publish time as their stamp (AWF-PER-009), so a publish age on them would measure only the prediction stage, not the measurement: none is stated, and the measurement's age is GAP-PER-005's. The cloud-derived inputs (obstacle pointcloud, occupancy grid) are GAP-PLN-014's.
- **Reason:** All planners poll with the Latest policy, which returns the last message forever (AWF-PLN-002, -005, -007, -008, -011, -014); only the behavior path planner checks age, at 0.9 s, against the DDS publish time, and keeps planning anyway (AWF-PLN-003). A dead perception or localization therefore leaves obstacle stops and the trajectory start computed from frozen data while the outputs look fresh. Arithmetic: perception at 10 Hz (AWOV-001): 2 lost messages plus the newest one in transit = 3 periods = 300 ms. Odometry at 50 Hz (AWOV-009): 3 EKF periods (60 ms) plus 40 ms transport and cache wait = 100 ms, the same bound the controller gets (GAP-CTL-004). header.stamp, not the publish time, because a relayed or re-published old message must not look fresh (Findings 13).  Spans (rlm v0.3.55): the 300 ms and 100 ms count producer periods and transport, so they run from publication; the publish ages are the producers' budgets: the EKF stamps its tick (AWF-LOC-007) and publishes within 10 ms (GAP-LOC-001), one same_host hop, stop_filter 1 ms (GAP-LOC-011) = 21 ms; acceleration adds a hop and twist2accel's 1 ms = 32 ms.
- **Ruling (2026-12-24, #161):** odometry and acceleration are polled once per planning cycle, so their 100 ms is the age at the take (`max_latency`), and the outage is one polling period: a poll that finds no fresh sample. Stated before as `max_outage` 100 ms − hop, which is below the polling period, so no run could meet it (run M6: about ten outages a second). Amended (2026-12-24, #161): one period plus the deployment's take jitter, `take_jitter` (the latest a take may start after its nominal instant) (GAP-PLT-009); with one period alone, every late poll was an outage (run M8: about 3 400 on each input in 12 min, most 102–103 ms).
- **Inputs:** AWF-PLN-002, AWF-PLN-003, AWF-PLN-021, AWF-PER-009, AWF-LOC-007, GAP-LOC-001, GAP-LOC-011, GAP-CTL-004, GAP-PLT-004, GAP-PLT-009
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — the behavior path planner checks 0.9 s of publish-time age and ignores the result; the other planners check presence only; add header.stamp age checks

### GAP-PLN-006 — a stale planning input is a diagnosed fault by the end of the next tick
- **Class:** 2 (missing from AWF)
- **Applies to:** behavior_planning.contract.yaml — behavior_path_planner.sub.{odometry,accel,perception,occupancy_grid_map}.fault_reaction (reaction plan, within 200 ms); the input-triggered planners of GAP-PLN-005 state their ages without a fault_reaction (see the reason); autoware_launch/config/system/diagnostics/planning.yaml (deployment overlay) — a unit linking the age diagnostics into /autoware/planning
- **Statement:** When an input of GAP-PLN-005 or GAP-PLN-014 exceeds its max_outage while Autoware drives autonomously, the node reports a diagnostic ERROR by the end of its next planning tick (one period of waiting + the tick's GAP-PLN-001 budget: 200 ms at planning_hz 10), and that diagnostic is linked into /autoware/planning so the autonomous mode becomes unavailable and the MRM handler acts (AWF-SYS-021, -022).
- **Reason:** A requirement without a reaction is not checkable at run time. Autoware's one existing age diagnostic (behavior path planner "incoming_message_timeout") is ERROR on a 0.9 s timeout but no graph unit reads it, and the planner keeps planning (AWF-PLN-003, Findings 1). Charging one period: the planners publish diagnostics from their trigger callback (the behavior path planner every tick), so the ERROR is out by the next tick; the route after the graph is the system register's (GAP-SYS-006 counts it inside the 1.2 s FDTI only for silent streams, so this is faster). As a contract hop the check is the behavior path planner's plan path polling the input on its timer, which play_launch charges one period plus the path's max_latency (`reaction-within`), hence 200 ms rather than one period. The input-triggered planners (behavior velocity planner, smoother, optimizer, motion velocity planner, velocity smoother, validator) would check the age in the callback of a different input; rlm v0.3.46 accepts as a reaction only a path the subscription triggers or a timer path (K34), so their reaction is not stated until the grammar can say it or the nodes get a watchdog timer.
- **Inputs:** GAP-PLN-005, GAP-PLN-014, AWF-PLN-003, AWF-PLN-019, AWF-SYS-021, AWF-SYS-022
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — no planner except the behavior path planner reports age, and its diagnostic is not linked in planning.yaml (L9-L11); add the diagnostics and the graph units

### GAP-PLN-007 — /planning/trajectory silent for 3 planning periods is a fault
- **Class:** 2 (missing from AWF)
- **Applies to:** planning_validator.contract.yaml — pub.trajectory_out.min_rate 10 Hz; the consumer-side max_outage 300 ms waits for rlm v0.3.48 (#37); tier4_system_launch/launch/system.contract.yaml — hazard input (proposal for the system register)
- **Statement:** An outage of /planning/trajectory longer than 3 planning periods (300 ms) while Autoware drives autonomously is detected and routed as a planning fault.
- **Reason:** When any stage stops, the validator stops publishing and the controller keeps following the last trajectory; the controller's own 0.9 s check (AWF-CTL-007) reaches no reaction, and the validator keeps republishing its last OK verdict every 1.0 s (AWF-PLN-019, Findings 5), so the only route is the topic monitor: 1.0 s timeout + ticks = 1.2 s (AWF-PLN-027, GAP-SYS-006). At the sample ODD speed that is 5.0 m on an un-updated plan, the whole obstacle stop margin (AWF-SYS-038), and an obstacle that appeared meanwhile is never stopped for (GAP-PLN-004 cannot start). 300 ms = 3 periods at the documented 10 Hz (AWF-PLN-021): it tolerates two lost or late outputs, the same multiplier as GAP-PLN-005.
- **Inputs:** AWF-PLN-021, AWF-PLN-019, AWF-PLN-027, AWF-CTL-007, GAP-SYS-006
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — detection is 1.2 s through the topic monitor; needs a 300 ms watchdog (for example in the validator, the controller, or a topic monitor with timeout 0.3 s)

### GAP-PLN-008 — trajectory freshness at control: the slower route's publish age plus 130 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.sub.reference_trajectory.{max_publish_age = max(190 ms + 3 × hop_same_process + 4 × hop_same_host, 225 ms + 3 × hop_same_host), max_latency = hop_same_host, max_outage = 130 ms − hop_same_host} (GAP-PLT-004; 260, 10 and 120 ms in the sample) (the outage replaces AWF-CTL-007's 900 ms of publish-time age, a diagnostic only)
- **Statement:** The trajectory the controller uses in a cycle was planned at most its publish age + 130 ms earlier (age of its header.stamp at the controller's take; 390 ms at the sample deployment), split into three spans (rlm v0.3.55): published, by the slower of its two routes, at most max(190 ms + 3 × hop_same_process + 4 × hop_same_host, 225 ms + 3 × hop_same_host) after the planner's stamp (max_publish_age: lane driving, GAP-PLN-013's stage budgets and their hops; parking, its stage deadlines and hops; 260 ms in the sample, where lane driving is the slower), taken within the same_host hop (max_latency, 10 ms in the sample), and no more than 130 ms less that hop without an on-time take (max_outage).
- **Reason:** AWF's only bound at control is 0.9 s of DDS publish-time age with no reaction (AWF-CTL-007). Arithmetic: chain 200 ms (GAP-PLN-003) + the controller keeps a trajectory until the next replaces it, one planning period (100 ms) + the controller samples it at its 30 ms period (AWF-CTL-001) = 330 ms, as first derived. The planning tick stamp survives every stage (AWF-PLN-004), so the controller can check it, and the chain is exactly the publish age. The hop (the bound of the same_host link, GAP-PLT-004; 10 ms in the sample, unsourced) comes out of the 130 ms after publication, leaving 120 ms of silence: no trajectory may be lost. GAP-PLN-003's 200 ms held one period of compute and one of slack for shared containers and hops, but the publish-age walk charges each of the seven hops at its class bound, and the stage budgets left them 10 ms. Since #131 the publish age is the stage budgets (GAP-PLN-013, 190 ms) plus the hops it crosses, read from the deployment (GAP-PLT-004): 3 same_process (behavior path to behavior velocity planner; elastic band smoother to path optimizer to motion velocity planner) and 4 same_host (into the elastic band smoother, the scenario selector, the velocity smoother and the validator), 260 ms at the sample's unsourced 10 ms, which the walk composes exactly (the former deviation is gone). The silence is the planning period and the control poll, not derived from the publish age, so it is unchanged and the total grows by the hops: the publish age + 130 ms, 390 ms in the sample. The parking route (freespace planner 100 ms, the selector's parking relay 100 ms, smoother 15 ms, validator 10 ms, GAP-PLN-001/-002 period deadlines, + 3 same_host hops) composes 225 ms + 3 × hop_same_host, 255 ms in the sample; it is the slower route wherever 3 × hop_same_process + hop_same_host < 35 ms (at 1/10 ms hops 255 against 233 ms, at 10/1 ms 228 against 224 ms). Since #133 the bound is the larger of the two routes, written with rlm v0.3.58's `max()`, so it holds at every hop bound a deployment gives, and the walk composes it exactly. GAP-PLN-003's 200 ms stays the tick_to_trajectory chain bound, which charges only the hops that name a link.
- **Inputs:** GAP-PLN-003, GAP-PLN-013, AWF-PLN-001, AWF-PLN-004, AWF-CTL-001, AWF-CTL-007, GAP-PLT-004
- **Status:** proposed (placed with rlm v0.3.55)
- **Autoware 2.1.0 meets it:** unknown — measure (the controller measures publish-time age against 0.9 s only)

### GAP-PLN-009 — every validator verdict reaches the graph within 100 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** planning_validator.contract.yaml — paths.validate.output (diagnostics; a fault_reaction belongs to a subscriber, and none detects an invalid trajectory); autoware_launch/config/system/diagnostics/planning.yaml (deployment overlay)
- **Statement:** Every check that can make the validator judge a trajectory invalid has a diagnostic that is linked into /autoware/planning, and an invalid verdict reaches the diagnostic graph within one planning period (100 ms).
- **Reason:** Eight of the nineteen checks are not linked (size, distance deviation, longitudinal distance deviation, yaw deviation, forward trajectory length, latency, intersection collision, rear collision) and the lateral-jerk check has no diagnostic at all (Findings 4), so an invalid trajectory on those checks never removes the autonomous mode; with the default handling (AWF-PLN-015) control follows it. The validator force-updates its diagnostics in the same callback (AWF-PLN-019), so the 100 ms is one aggregator tick (AWF-SYS-018); the route to the MRM is the system register's (GAP-SYS-013).
- **Inputs:** AWF-PLN-015, AWF-PLN-016, AWF-PLN-017, AWF-PLN-019, AWF-SYS-018, GAP-SYS-013
- **Status:** proposed
- **Autoware 2.1.0 meets it:** partly — the eleven linked checks reach the graph in the same callback; link the other eight and add a lateral-jerk diagnostic

### GAP-PLN-010 — no invalid trajectory is forwarded in autonomous driving
- **Class:** 2 (missing from AWF)
- **Applies to:** planning_validator.contract.yaml — nodes.planning_validator.paths.soft_stop.safe_state (soft stop on the last valid trajectory)
- **Statement:** While Autoware drives autonomously the validator never publishes a trajectory it judged invalid; it publishes the soft stop on the last valid trajectory (handling 2) until the MRM takes over.
- **Reason:** With the default handling type 0 the validator forwards the invalid trajectory (AWF-PLN-015) and the latency check never requests another handling (AWF-PLN-017). Between the verdict and the MRM command at the gate there is at least the graph and handler route (GAP-PLN-009 100 ms + GAP-SYS-013 200 ms), during which control would follow the invalid plan. A deployment meets it by setting default_handling_type 2 and by giving the latency check a handling type.
- **Inputs:** AWF-PLN-015, AWF-PLN-017, GAP-PLN-009, GAP-SYS-013
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — default_handling_type 0 (planning_validator.param.yaml L22); a parameter change for the trajectory checks, a code change for the latency check

### GAP-PLN-011 — the first trajectory that obeys a new velocity limit within Autoware's planning offset
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_planning_launch/launch/planning.contract.yaml — event_chains.velocity_limit_to_trajectory.{route,max_latency} (/planning/scenario_planning/max_velocity to /planning/trajectory); scenario_planning.contract.yaml — nodes.velocity_smoother.sub.trajectory.max_outage
- **Statement:** A new selected velocity limit on /planning/scenario_planning/max_velocity is obeyed by the first /planning/trajectory that reflects it (`route: earliest`) within 100 ms, Autoware's own planning offset (AWF-SYS-039).
- **Reason:** The MRM comfortable stop acts only through this limit (AWF-SYS-008, AWF-SYS-017). No hazard depends on the comfortable stop (it serves DELEGATE requests, GAP-SYS-009), so no FTTI gives a bound; the only number Autoware states for this stretch is the pipeline latency monitor's 100 ms planning offset, which GAP-SYS-009's settle already charges (ruling of 2026-12-19, #119, option A; the earlier 200 ms had no source). The velocity smoother polls the limit when a trajectory arrives (AWF-PLN-011), so the first obeying trajectory is the smoother's; the behavior path planner also polls the limit on its tick (AWF-PLN-002) and its fully replanned trajectory comes later, reported for information only (`chain-latest-route`). The smoother waits up to one planning period for the next trajectory (1 / planning_hz, AWF-E2E-004; written as the smoother's trajectory max_outage because the checker otherwise sums the scenario selector's two exclusive relays to 20 Hz).
- **Inputs:** AWF-PLN-002, AWF-PLN-011, AWF-E2E-004, AWF-SYS-039, GAP-SYS-009
- **Check:** play_launch 121ddc07 (rlm v0.3.54, `route: earliest`): earliest route velocity_smoother -> planning_validator = 135 ms (100 ms wait + 15 ms smoother + 10 ms hop + 10 ms validator) against 100 ms; the latest route through the behavior path planner is reported as info. Stock Autoware misses the bound by 35 ms; recorded as deviations (chain-latency, chain-sampling-feasibility): Autoware's offset understates its own planning wait. A deployment that wants to meet it shortens the trajectory period or lets the smoother re-run on a new limit.
- **Status:** proposed (measurement)
- **Autoware 2.1.0 meets it:** no — the wait for the next trajectory alone is one planning period (100 ms)


### GAP-PLN-012 — an active velocity limit survives a consumer restart
- **Class:** 2 (missing from AWF)
- **Applies to:** external_velocity_limit_selector.contract.yaml — pub.external_velocity_limit.qos (durability transient_local; a periodic republish path would also do); scenario_planning.contract.yaml — velocity_smoother.sub.external_velocity_limit.qos; behavior_planning.contract.yaml — behavior_path_planner.sub.external_velocity_limit.qos
- **Statement:** A velocity smoother or behavior path planner that (re)starts while a limit is active receives the current selected limit before its first output.
- **Reason:** The selector publishes once per input change, volatile, depth 1 (AWF-PLN-012), and both consumers subscribe volatile (AWF-PLN-002, -011). A respawned velocity smoother during an MRM comfortable stop (limit 0, AWF-SYS-008) plans at max_vel until some sender changes its limit, which during the stop does not happen: the MRM is lost without any fault (Findings 6).
- **Inputs:** AWF-PLN-012, AWF-PLN-011, AWF-SYS-008, AWF-SYS-017
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — make the selector output transient_local (and the consumers' subscriptions), or republish it on a timer

### GAP-PLN-013 — per-stage compute allocation of the lane-driving trajectory path (190 ms)
- **Class:** 2 (missing from AWF)
- **Applies to:** the path max_latency of every stage on the nominal trajectory path: behavior_planning.contract.yaml — behavior_path_planner.paths.plan (80 ms), behavior_velocity_planner.paths.plan (20 ms); motion_planning.contract.yaml — elastic_band_smoother.paths.smooth (10 ms), path_optimizer.paths.optimize (30 ms), motion_velocity_planner.paths.plan (20 ms); scenario_selector.contract.yaml — scenario_selector.paths.relay (5 ms); scenario_planning.contract.yaml — velocity_smoother.paths.smooth (15 ms); planning_validator.contract.yaml — planning_validator.paths.{validate,soft_stop} (10 ms)
- **Statement:** Each stage completes one message (one tick for the behavior path planner) within its allocation, trigger to output, including any blocking by another callback of the same callback group; the eight allocations sum to 190 ms.
- **Reason:** The checker charges each node on an event chain's route its path's `max_latency` (rlm v0.3.49 `derive/src/view.rs` `traversal_latency_ms`; play_launch 2b268667 `manifest_graph.rs` L110-L116: a timer path is charged period + max_latency, any other path its max_latency). With every stage at one planning period (GAP-PLN-001, -002: a throughput deadline, not a response allocation) the route from a planning input to /planning/trajectory was charged 8 x 100 = 800 ms plus the tick's period, three times the 290 ms the system allocates planning (GAP-E2E-003: 100 ms wait + 190 ms pipeline, GAP-PLN-004). A deadline equal to the period lets the stages together take 800 ms on a chain that has 190 ms. So the 190 ms is divided among the eight stages by the kind of work each does; no value is measured:
  - behavior path planner 80 ms = the 50 ms Autoware allows one lane change module's candidate search (AWF-PLN-031) + 30 ms for the rest of the tick (path generation, the other modules, drivable area, publication). It assumes one module searches per tick; left and right searching in the same tick can take 100 ms by Autoware's own limits, which this allocation does not cover.
  - path optimizer 30 ms: the MPT QP; Autoware's only documented stage time is one 20.7 ms onPath call (AWF-PLN-032), an example, so 30 ms is that example + 45%.
  - behavior velocity planner and motion velocity planner 20 ms each: module hosts (stop line, crosswalk, intersection ...; obstacle stop, slow down, cruise ...).
  - velocity smoother 15 ms: one JerkFiltered QP (AWF-PLN-011). Elastic band smoother 10 ms: one smaller QP on the path. Validator 10 ms: checks, no optimisation. Scenario selector relay 5 ms: a copy and a delay check, but its select tick shares the callback group and counts against it.
  Every allocation is below the 100 ms period, so each also meets GAP-PLN-001 and GAP-PLN-002. With them play_launch a115600c (rlm v0.3.50, which charges a sampled read the wait for its reader) gives objects_to_trajectory 290 ms (100 ms sampling at the tick + 190 ms) against 290 ms (320 ms against 290 ms + 3 × hop_same_host since the linked hops are charged, GAP-PLN-004, #131) and tick_to_trajectory 110 ms against 200 ms. velocity_limit_to_trajectory stays at 290 ms against 200 ms (GAP-PLN-011). obstacle_pointcloud_to_trajectory is 1010 ms against 290 ms, on the validator's 1.0 s trigger bound, not on these allocations (GAP-PLN-004). lidar_to_control_cmd's critical route now runs through localization to the gate, outside this register.
- **Inputs:** AWF-PLN-031, AWF-PLN-032, AWF-PLN-011, AWF-PLN-023, GAP-PLN-001, GAP-PLN-002, GAP-PLN-004, GAP-E2E-003
- **Status:** proposed (measurement, REC-PLN-005)
- **Autoware 2.1.0 meets it:** not on the reference host as measured, unscheduled (run M1, docs/requirements/platform.md "Measurements": response maxima behavior_velocity_planner/plan 876.67 ms > 20, path_optimizer/optimize 326.53 > 30, motion_velocity_planner/plan 183.51 > 20, planning_validator/validate 165.02 > 10, elastic_band_smoother/smooth 14.33 > 10, velocity_smoother/smooth 45.27 > 15; one run with no RT scheduling on a shared host that stalled about 0.3 s, so a scheduled rerun decides, #148); otherwise unknown — measure (each stage publishes ~/debug/processing_time_ms; nothing compares it with a budget. The behavior path planner can exceed 80 ms by its own configuration when both lane change modules search in one tick)

### GAP-PLN-014 — obstacle pointcloud and occupancy grid silence at the planners: one lost scan at perception's worst jitter
- **Class:** 2 (missing from AWF)
- **Applies to:** behavior_planning.contract.yaml — behavior_path_planner.sub.occupancy_grid_map, behavior_velocity_planner.sub.{occupancy_grid,no_ground_pointcloud}; motion_planning.contract.yaml — motion_velocity_planner.sub.{occupancy_grid,no_ground_pointcloud}; planning_validator.contract.yaml — planning_validator.sub.pointcloud: max_outage = 2 × lidar_scan_period + 135 ms + 7 × hop_same_process + 2 × hop_same_host (occupancy grid) and 2 × lidar_scan_period + 85 ms + 6 × hop_same_process + 2 × hop_same_host (obstacle pointcloud), each with link same_host and max_latency = hop_same_host (GAP-PLT-004), and max_publish_age = lidar_scan_period + 135 ms + 7 × hop_same_process + hop_same_host (grid) and lidar_scan_period + 85 ms + 6 × hop_same_process + hop_same_host (cloud) from GAP-PER-003; lidar_scan_period, hop_same_process and hop_same_host are the deployment's launch arguments (docs/odd.md, docs/deployment.md; 425, 365, 10, 315 and 255 ms in the sample). The behavior path planner's grid keeps GAP-PLN-006's fault_reaction. Deviations: tier4_simulator_launch/launch/simulator.contract.yaml (publish-age-unbounded: the simulated grid has no budgets).
- **Statement:** A planner that reads `/perception/occupancy_grid_map/map` goes at most 425 ms, and one that reads `/perception/obstacle_segmentation/pointcloud` at most 365 ms, without an on-time take (one within the same_host bound of its publication, 10 ms in the sample); both at the sample deployment. That is exactly one lost scan at the worst publication jitter perception's own budgets and the hops allow. Measured from header.stamp, the input a planner reads is then at most 425 ms (grid) and 365 ms (cloud) old with no scan lost, and 525 ms and 465 ms with one scan lost.
- **Reason:** Autoware bounds neither input at the planners. The behavior path planner's only check is `cyclic_timeout` 0.9 s of publish-time age, and it keeps planning anyway (AWF-PLN-003). The behavior velocity planner, the motion velocity planner and the validator accept any cached message (AWF-PLN-005, -008, -014). The grid's users (obstacle velocity limiter, intersection and crosswalk occlusion, goal planner) read no stamp at all. The motion velocity planner's one stamp test, 1.0 s on the cloud, only changes which TF anchors it (Findings 8). So the bound is ours, and it has to fit what perception delivers. GAP-PLN-005's 300 ms age from header.stamp cannot: the grid leaves perception up to 235 ms after its stamp (GAP-SEN-006 150 ms + GAP-PER-003 85 ms), and a 10 Hz poll can wait one more period, 335 ms plus the hop (#77). Under rlm v0.3.49 the bound is a silence on the receiver's clock (max_outage), and its arithmetic comes from the producer. Scans are 100 ms apart (600 rpm, AWF-SEN-008). Each output's stamp is the scan's first point, so its age at publication is at least the 100 ms rotation (AWF-SEN-009) and at most the perception budget: 185 ms for the cloud and 235 ms for the grid (GAP-PER-003). The spread between publications is therefore at most 85 ms and 135 ms, and each hop adds up to the bound of the same_host link (GAP-PLT-004; 10 ms in the sample, unsourced). With no loss, the longest gap is 100 + 135 + 10 = 245 ms for the grid and 195 ms for the cloud. Tolerating one lost scan adds one period: 345 ms and 295 ms. The 290 ms these inputs had before (GAP-PLN-005 converted) does not tolerate one lost grid unless the jitter stays under 80 ms. With a single lost best-effort cloud, the behavior path planner would then raise GAP-PLN-006's fault while perception meets its own budgets. Shrinking perception instead is not sound. The 100 ms rotation is physics. The 50 ms grid update is Autoware's own processing tolerance (AWF-PER-005). The sensing share is the sensing register's (GAP-SEN-006). Fitting 300 ms of header-stamp age would cut 45 ms with no reason behind the cut. At these bounds the cloud is at most 395 ms old with one loss, inside the 1.0 s within which the motion velocity planner still uses the TF at the cloud's stamp.  Spans (rlm v0.3.55): the silence bound is max_outage, the hop max_latency, and the age already in the stamp at publication is max_publish_age, 185 ms (cloud) and 235 ms (grid) at the sample kit's 600 rpm (GAP-PER-003); their sum, 490 ms and 590 ms, is the age by header.stamp with one scan lost. The values are written over the deployment's launch argument `lidar_scan_period` (ms, no default; 100 ms for the sample kit's 600 rpm, #133): the planners are also in the planning simulator's tree, where no LiDAR driver runs, so they cannot read the kit's rotation_speed as the perception contracts do. Where a driver runs, a period passed shorter than its rotation shows in the walk as publish-age-exceeds. Hops (#131): the numbers above are perception's compute shares. The publish ages now add the hops the walk crosses, from the deployment (GAP-SEN-006, GAP-PER-003, GAP-PLT-004): 6 × hop_same_process + hop_same_host to the cloud and 7 × hop_same_process + hop_same_host to the grid, 255 ms and 315 ms at the sample's unsourced 10 ms, which the walk composes exactly (the former deviations are gone). The spread between publications grows by the same terms, and the silence bounds, derived from it, with them: 2 × lidar_scan_period + 85 ms + 6 × hop_same_process + 2 × hop_same_host (cloud) and 2 × lidar_scan_period + 135 ms + 7 × hop_same_process + 2 × hop_same_host (grid), 365 ms and 425 ms at the sample deployment in place of 295 ms and 345 ms; one lost scan is still the tolerance. The spans sum to 630 ms (cloud) and 750 ms (grid) by header.stamp, and the cloud is at most 465 ms old with one loss, still inside the motion velocity planner's 1.0 s TF window.
- **Inputs:** AWF-PLN-003, AWF-PLN-005, AWF-PLN-008, AWF-PLN-014, AWF-SEN-008, AWF-SEN-009, AWF-PER-005, GAP-SEN-006, GAP-PER-003, GAP-PLN-005, GAP-PLN-006, GAP-PLT-004
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — no planner checks either input's silence or age (the behavior path planner's 0.9 s grid check is ignored); perception's side is unknown — measure (GAP-PER-003)

### GAP-PLN-015 — the velocity-limit selector forwards a limit within 55 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_external_velocity_limit_selector/launch/external_velocity_limit_selector.contract.yaml — paths.{from_api,from_internal,clear}.max_latency
- **Statement:** Each of the selector's three callbacks (an API limit, an internal candidate, a clear command) publishes the resulting limit on /planning/scenario_planning/max_velocity within 55 ms of taking its input.
- **Reason:** The selector is on the comfortable-stop route that GAP-SYS-013 bounds at 200 ms from /system/operation_mode/availability to /planning/scenario_planning/max_velocity. The other terms of that route are the handler's 100 ms tick, its 40 ms decision (GAP-SYS-007) and the operator's 5 ms OperateMrm callback (GAP-SYS-014), 145 ms, which leaves 55 ms for the selector. The selector used to carry GAP-PLN-002's 100 ms, the period of the 10 Hz planning path, which put the route at 245 ms (`chain-latency` on system.comfortable_stop). That allocation was ours and did not fit the node: the selector has no timer and does not sit on the 10 Hz path. It subscribes to the three inputs (autoware_universe@0.53.2:planning/autoware_external_velocity_limit_selector/src/external_velocity_limit_selector_node.cpp:L122-L132) and each callback updates a table keyed by sender and publishes the hardest limit at once (L146-L180). Its work is one pass over that table (L48, one entry per sender), so it is event-driven with a small callback, which is what GAP-SYS-013's 180 ms sum assumed. The three callbacks share the node's default callback group, so a candidate can wait for an API limit being handled; giving all three the same bound keeps that wait within the route's share.
- **Inputs:** GAP-SYS-013, GAP-SYS-007, GAP-SYS-014
- **Status:** proposed (2026-12-20, from evidence in the code: it replaces GAP-PLN-002 on this node)
- **Autoware 2.1.0 meets it:** unknown — measure (by design one pass over a table of a few senders)

## Class 3 — recommended

### REC-PLN-001 — the validator stays independent of the planners it checks
- **Class:** 3 (recommended)
- **Applies to:** autoware_planning_launch/launch/planning.contract.yaml — independence (the validator against each planner, pairwise: the planners themselves share containers)
- **Statement:** The planning validator shall not share a process with the behavior or motion planners or the velocity smoother.
- **Reason:** A crash or a stuck executor in a planning container would take its checker with it; a separate process at least keeps the validator's diagnostics alive (it is the last gate before control). 2.1.0 already runs it standalone (AWF-PLN-014, AWF-PLN-023); the entry keeps that from regressing to a container, as GAP-CTL-022 does for the control monitors.
- **Inputs:** AWF-PLN-014, AWF-PLN-023
- **Status:** proposed
- **Autoware 2.1.0 meets it:** yes — planning_validator.launch.xml L46 starts a standalone node

### REC-PLN-002 — tighten the two 1.0 s trajectory gates to the chain budget
- **Class:** 3 (recommended)
- **Applies to:** scenario_selector.contract.yaml — sub.lane_driving_trajectory.max_outage (comment); planning_validator.contract.yaml — sub.trajectory.max_outage (comment); deployment parameter overlay
- **Statement:** Set th_max_message_delay_sec (scenario selector) and latency_checker.threshold (validator) to what the chain bounds leave, give the latency check a handling type, and link its diagnostic. The value is derived, not chosen: the threshold is the validator's wait for a polled obstacle cloud, so it must fit in GAP-PLN-004's bound less the validator's own path (290 - 10 = 280 ms), and as a staleness gate it should be no wider than the GAP-PLN-003 bound (200 ms) it detects overruns of. With the sample configuration that is 0.2 s.
- **Reason:** Both gates sit at 1.0 s (AWF-PLN-010, AWF-PLN-017), 5x the chain budget; the contracts read the deployed values, so a deployment that applies this passes the obstacle-cloud chain without a contract edit (#128); because they are equal, a trajectory the selector passes almost never fails the validator's check, so the late-trajectory detector is effectively dead (Findings 2). At 0.2 s the validator detects a chain overrun instead of a near-total stall.
- **Inputs:** GAP-PLN-003, AWF-PLN-010, AWF-PLN-017
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — both thresholds are 1.0 s and the latency diagnostic is unlinked

### REC-PLN-003 — hazard lights selector ignores old commands
- **Class:** 3 (recommended)
- **Applies to:** hazard_lights_selector.contract.yaml — sub.{planning,system}_hazard_lights_command.max_outage
- **Statement:** A planning or system hazard-lights command older than 1.0 s (10 selector periods) is treated as absent.
- **Reason:** The selector ORs the last command of each source forever (AWF-PLN-013): a behavior path planner that dies while requesting ENABLE keeps the hazards on indefinitely, and a dead source is never noticed. Hazard lights are a signal to other road users, not a control loop, so a generous 1.0 s is enough.
- **Inputs:** AWF-PLN-013
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — no age check (node.cpp L61, L77)

### REC-PLN-004 — informational planning nodes run below the trajectory chain
- **Class:** 3 (recommended)
- **Applies to:** nodes.<n>.criticality: low (the scheduler mapper's input on a node no hazard reaches) in planning_evaluator.contract.yaml, remaining_distance_time_calculator.contract.yaml, goal_pose_visualizer.contract.yaml, manual_lane_change_handler.contract.yaml
- **Statement:** These nodes run at a lower priority than the trajectory chain and the validator.
- **Reason:** They feed no trajectory and no graph unit (AWF-PLN-025) but share the CPUs; the planning evaluator polls objects and trajectories and computes metrics on every 100 ms tick. Same rule as REC-SYS-001 for the system's informational nodes.
- **Inputs:** AWF-PLN-025, REC-SYS-001
- **Status:** proposed
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

### REC-PLN-005 — measure stage times from the existing debug topics
- **Class:** 3 (recommended)
- **Applies to:** autoware_planning_launch/launch/planning.contract.yaml — header comment (measurement mapping for play_launch measure, GAP-PLN-001..-004, -011)
- **Statement:** Use each node's ~/debug/processing_time_ms (behavior path planner, behavior velocity planner, smoother, optimizer, motion velocity planner, velocity smoother, scenario selector, validator) and the validator status latency to measure the GAP-PLN-001..-003 budgets before tightening them.
- **Reason:** Every planning budget above is "unknown — measure"; the nodes already publish their compute time and the validator publishes tick-to-validation latency (AWF-PLN-017, AWF-PLN-022), so measurement needs no code change.
- **Inputs:** AWF-PLN-017, AWF-PLN-022
- **Status:** proposed
- **Autoware 2.1.0 meets it:** yes — the topics exist; nothing compares them with a budget

### REC-PLN-006 — measure input age from header.stamp
- **Class:** 3 (recommended)
- **Applies to:** behavior_planning.contract.yaml — header comment on the spans; the max_publish_age of GAP-PLN-005 (odometry 11 ms + a same_host hop, acceleration 12 ms + two) and GAP-PLN-014 (cloud lidar_scan_period + 85 ms, grid + 135 ms) on every planner; 21, 32, 185 and 235 ms in the sample
- **Statement:** Planning input ages (GAP-PLN-005, GAP-PLN-014) are measured from header.stamp, not from the DDS source timestamp the polling helper records. The contract states the age in three spans (rlm v0.3.55): max_latency + max_outage bound the time since publication, and max_publish_age the producer's age at publication: 21 ms (odometry), 32 ms (acceleration), 185 ms (obstacle pointcloud) and 235 ms (occupancy grid), so a header.stamp check judges their sum. The objects carry the tracker's publish time (AWF-PER-009), so their stamp age is the post-tracker age only and no publish age is stated on them.
- **Reason:** The behavior path planner's timeout measures publish-time age (AWF-PLN-003); a component that re-publishes an old message, or a bag replay, looks fresh to it. The same issue is recorded for the controller (control register, upstream defect 11).
- **Inputs:** AWF-PLN-003, GAP-PLN-005
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — autoware_utils polling_subscriber.hpp L253 records the source timestamp

## Findings

Autoware 2.1.0 defects found while extracting this register, with the evidence lines, for
filing as C-finding issues. They complement A1-A8 of docs/upstream.md (A3 already covers
unchecked polled ages in mrm_handler, controller and gate; Findings 8 extends it to planning).

1. (#48) **Behavior path planner plans on timed-out inputs, and its timeout diagnostic reaches nothing.**
   The 0.9 s check of objects, odometry and occupancy grid sets ERROR but the tick continues
   with the stale data (AWF-PLN-003):
   autoware_universe@0.53.2:planning/behavior_path_planner/autoware_behavior_path_planner/src/behavior_path_planner_node.cpp:L355 "// `DataReadyStatus::TIMEOUT` is not handled intentionally as the reason in "NOTE" below".
   No unit of the planning graph reads "incoming_message_timeout"; /autoware/planning links only
   autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/planning.yaml:L9-L11
   "- { type: link, link: /autoware/planning/topic_rate_check/route }" "- { type: link, link: /autoware/planning/topic_rate_check/trajectory }" "- { type: link, link: /autoware/planning/trajectory_validation }"
   (plus the routing state). Consequence: GAP-PLN-005, GAP-PLN-006.
2. (#49) **Validator latency check is effectively dead.** Its 1.0 s threshold equals the scenario
   selector's drop threshold, so trajectories that old are mostly dropped before they reach it
   (autoware_universe@0.53.2:planning/autoware_scenario_selector/config/scenario_selector.param.yaml:L4 "th_max_message_delay_sec: 1.0";
   autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/common/planning_validator/latency_checker.param.yaml:L18 "threshold: 1.0");
   a failure requests no handling type (latency_checker.cpp L55 only sets the status:
   autoware_universe@0.53.2:planning/planning_validator/autoware_planning_validator_latency_checker/src/latency_checker.cpp:L55 "status->is_valid_latency = latency <= latency_threshold_;");
   "trajectory_validation_latency" is not linked in planning.yaml; and the configured
   latency_checker.is_critical is never declared (latency_checker.cpp L37-L38 declare only
   enable and threshold:
   autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/common/planning_validator/latency_checker.param.yaml:L19 "is_critical: false").
   Consequence: REC-PLN-002.
3. (#50) **Validator forwards invalid trajectories by default.**
   autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/common/planning_validator/planning_validator.param.yaml:L22 "default_handling_type: 0";
   autoware_universe@0.53.2:planning/planning_validator/autoware_planning_validator/src/node.cpp:L208-L209
   "if (handling_type == InvalidTrajectoryHandlingType::PUBLISH_AS_IT_IS) {" "pub_traj_->publish(*data->current_trajectory);".
   Consequence: GAP-PLN-010.
4. (#51) **Eight validator checks are not in the diagnostic graph; lateral jerk has no diagnostic.**
   The validator registers size, distance_deviation, longitudinal_distance_deviation,
   yaw_deviation, forward_trajectory_length (trajectory checker), trajectory_validation_latency,
   intersection_validation_collision_check and rear_collision_check, all four checker plugins
   being launched by default, but planning.yaml L16-L26 links only finite, interval, curvature,
   angle, lateral_acceleration, acceleration, deceleration, steering, steering_rate,
   velocity_deviation and trajectory_shift. The lateral-jerk check makes the trajectory invalid
   (autoware_universe@0.53.2:planning/planning_validator/autoware_planning_validator/src/node.cpp:L180 "s.is_valid_lateral_jerk && s.is_valid_longitudinal_max_acc &&")
   but TrajectoryChecker::setup_diag registers no diagnostic for it (trajectory_checker.cpp
   L113-L140). Consequence: GAP-PLN-009.
5. (#52) **Validator diagnostics do not go stale when the planner stops.** The diagnostics are
   force-updated only in the trajectory callback and otherwise republished with the last verdict
   by the updater's 1.0 s timer
   (autoware_core@1.10.0:common/autoware_agnocast_wrapper/include/autoware/agnocast_wrapper/diagnostic_updater.hpp:L100 "explicit Updater(autoware::agnocast_wrapper::Node * node, double period = 1.0)";
   autoware_universe@0.53.2:planning/planning_validator/autoware_planning_validator/src/node.cpp:L166 "context_->update_diag();"),
   so a stalled chain keeps "validated." OK in the graph; only the topic monitor detects it, after
   autoware_launch@0.53.0:autoware_launch/config/system/component_state_monitor/topics.yaml:L103 "timeout: 1.0".
   Consequence: GAP-PLN-007.
6. (#53) **Selected velocity limit is volatile and published only on change.** A velocity smoother or
   behavior path planner that restarts during an MRM comfortable stop never learns the 0 m/s
   limit:
   autoware_universe@0.53.2:planning/autoware_external_velocity_limit_selector/src/external_velocity_limit_selector_node.cpp:L136 "this->create_publisher<VelocityLimit>("output/external_velocity_limit", 1);"
   (published only from the three input callbacks, L152, L164, L179), consumed by
   autoware_core@1.10.0:planning/autoware_velocity_smoother/include/autoware/velocity_smoother/node.hpp:L106 "this, "~/input/external_velocity_limit_mps");"
   (default volatile QoS{1}). Consequence: GAP-PLN-012.
7. (#54) **The documented API maximum velocity has no publisher in the default tree.** The interface
   page lists /planning/scenario_planning/max_velocity_default as the operator's limit
   (autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/planning.md:L41 "| Max velocity           | `/planning/scenario_planning/max_velocity_default`"),
   but its only publisher is the evaluation adapter
   (autoware_universe@0.53.2:evaluator/autoware_evaluation_adapter/src/velocity_limit.cpp:L30 ""/planning/scenario_planning/max_velocity_default", rclcpp::QoS(1).transient_local());"),
   launched only for scenario simulation
   (autoware_launch@0.53.0:tier4_universe_launch/tier4_autoware_api_launch/launch/autoware_api.launch.xml:L7 "<arg name="launch_evaluation_adapter" default="false"/>";
   autoware_launch@0.53.0:autoware_launch/launch/components/tier4_autoware_api_component.launch.xml:L17 "<arg name="launch_evaluation_adapter" value="$(var scenario_simulation)"/>").
   Either the documentation or the default launch is wrong.
8. (#55) **Planners never check input age; the motion velocity planner re-anchors an old pointcloud.**
   behavior velocity planner, elastic band smoother, path optimizer, motion velocity planner,
   velocity smoother and validator accept any cached message (AWF-PLN-005, -007, -008, -011,
   -014). Worse, the motion velocity planner does not drop an obstacle pointcloud 1.0 s or more
   old: it transforms it with the latest TF instead of the TF at its stamp, so obstacles from an
   old scan in a moving sensor frame are placed relative to the current pose:
   autoware_core@1.10.0:planning/motion_velocity_planner/autoware_motion_velocity_planner/src/node.cpp:L245-L246
   "const bool is_pcl_time_valid = (this->get_clock()->now() - rclcpp::Time(msg->header.stamp)) <" "rclcpp::Duration::from_seconds(1.0);",
   L253 "transform = tf_buffer_.lookupTransform("map", msg->header.frame_id, tf2::TimePointZero);".
   Consequence: GAP-PLN-005.
9. (#56) **Design files contradict the code.** The velocity limit selector is declared periodic but has
   no timer (AWF-PLN-012):
   autoware_universe@0.53.2:planning/autoware_external_velocity_limit_selector/design/ExternalVelocityLimitSelector.node.yaml:L44 "- periodic: 10.0".
   The behavior path planner is declared input-triggered but runs on its 10 Hz timer
   (AWF-PLN-001):
   autoware_universe@0.53.2:planning/behavior_path_planner/autoware_behavior_path_planner/design/BehaviorPathPlanner.node.yaml:L125-L126 "- on_input: route" "- on_input: odometry".
10. (#57) **Dead validator rate parameter.** planning_validator.param.yaml sets a rate that the
    trajectory-triggered node never declares (only test utilities set it):
    autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/common/planning_validator/planning_validator.param.yaml:L16 "planning_hz: 10.0".
11. (#58) **Hazard lights selector latches commands with no age.** A dead behavior path planner that
    last requested ENABLE keeps the hazard lights on:
    autoware_universe@0.53.2:planning/autoware_hazard_lights_selector/src/node.cpp:L61 "hazard_lights_command_from_planning_ = msg;", L77 "if (hazard_lights_command_from_planning_) {".
    Consequence: REC-PLN-003.
12. (#59) **Scenario selector drops late trajectories silently.** A trajectory older than 1.0 s is
    dropped with a throttled WARN only, no diagnostic, so the resulting outage is visible only to
    the 1.0 s topic monitor:
    autoware_universe@0.53.2:planning/autoware_scenario_selector/src/node.cpp:L435 ""trajectory is delayed: scenario = %s, delay = %f, th_max_message_delay = %f",".
13. (#60) **Planning input ages use the publish time.** The behavior path planner's timeout reads the
    DDS source timestamp (same defect as control register item 11):
    autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/lane_driving/behavior_planning/behavior_path_planner/behavior_path_planner.param.yaml:L6 "# The timeout means the time between source timestamp and current time.".
    Consequence: REC-PLN-006.
