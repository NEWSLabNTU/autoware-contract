# Localization requirements (LOC, and SEN for the IMU/GNSS leaves)

This register holds the requirements of the 2.1.0 default localization
(`pose_source=ndt`, `twist_source=gyro_odom`): the NDT input chain, NDT, gyro_odometer,
the EKF and its post-processing (stop_filter, twist2accel), the localization
monitors, pose initialization, and the sensing leaves that feed it (IMU corrector,
gyro bias estimator, GNSS poser and the sample sensor kit's IMU/GNSS scopes, under
the `SEN` code). Citations use the names and versions of [../sources.md](../sources.md);
tagging rules are in [../provenance.md](../provenance.md). Class 2 and 3 numbers are
ours, with their arithmetic; `proposed` means a HARA or a measurement
(`play_launch measure`) on the target must confirm them.

## Class 1 — documented by Autoware

### AWF-LOC-001 — localization outputs at 50 Hz or more
- **Class:** 1 (AWF)
- **Applies to:** autoware_twist2accel/launch/twist2accel.contract.yaml — nodes.autoware_twist2accel_node.sub.odom.min_rate; autoware_launch/launch/component_localization.contract.yaml — header
- **Statement:** Pose, twist and acceleration are output at 50 Hz or more. The temporal metrics give AWOV-006 (LiDAR -> EKF via NDT response time) as N/A.
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/localization/index.md:L207 "50 Hz or more"; autoware-documentation@e4a457b:docs/tutorials/others/defining-temporal-performance-metrics.md:L89 "Response time from output of observed data from LiDARs to its consumption in EKF Localizer via NDT Scan Matcher."
- **Status:** adopted

### AWF-LOC-002 — kinematic_state, acceleration, initialization_state QoS
- **Class:** 1 (AWF)
- **Applies to:** autoware_stop_filter/launch/stop_filter.contract.yaml — pub.odom_out.qos; autoware_twist2accel/launch/twist2accel.contract.yaml — pub.accel.qos; autoware_pose_initializer/launch/pose_initializer.contract.yaml — pub.state.qos; autoware_pose_initialization_requester/launch/pose_initialization_requester.contract.yaml — sub.state.qos
- **Statement:** `/localization/kinematic_state` and `/localization/acceleration` are depth 1, reliable, volatile; `/localization/initialization_state` is depth 1, reliable, transient_local.
- **Citation:** autoware_core@1.10.0:common/autoware_component_interface_specs/include/autoware/component_interface_specs/localization.hpp:L49-L52 "static constexpr size_t depth = 1;"; same file:L58-L61; same file:L41-L43 "static constexpr auto durability = RMW_QOS_POLICY_DURABILITY_TRANSIENT_LOCAL;"
- **Status:** adopted

### AWF-LOC-003 — EKF predict timer 50 Hz
- **Class:** 1 (AWF)
- **Applies to:** autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — nodes.autoware_ekf_localizer_node.paths.predict_update.trigger
- **Statement:** The EKF runs one timer at `predict_frequency` (50 Hz, 20 ms).
- **Citation:** autoware_launch@0.53.0:autoware_universe_launch/autoware_localization_config/config/ekf_localizer.param.yaml:L19 "predict_frequency: 50.0"; autoware_core@1.10.0:localization/autoware_ekf_localizer/src/utils/hyper_parameters.cpp:L30 "p.ekf_dt = 1.0 / std::max(p.ekf_rate, 0.1);"
- **Status:** adopted

### AWF-LOC-004 — EKF accepts measurements up to 1.0 s old
- **Class:** 1 (AWF)
- **Applies to:** autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — sub.in_pose_with_covariance.max_outage, sub.in_twist_with_covariance.max_outage; autoware_launch/launch/component_localization.contract.yaml — event_chains.lidar_to_ndt_pose
- **Statement:** The delay compensation covers `extend_state_step` = 50 steps x 20 ms = 1.0 s; an older pose or twist fails the delay gate and is dropped.
- **Citation:** autoware_launch@0.53.0:autoware_universe_launch/autoware_localization_config/config/ekf_localizer.param.yaml:L21 "extend_state_step: 50"; autoware_core@1.10.0:localization/autoware_ekf_localizer/src/ekf_localizer.cpp:L575 "if (delay_step >= params_.extend_state_step) {"; autoware_core@1.10.0:localization/autoware_ndt_scan_matcher/src/ndt_scan_matcher_core.cpp:L429-L430 "the estimated result will be rejected by ekf_localizer."
- **Status:** adopted

### AWF-LOC-005 — EKF I/O depth 1; measurements staged in bounded queues drained by the timer
- **Class:** 1 (AWF)
- **Applies to:** autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — sub.*.qos, sub.*.sampled, pub.*.qos
- **Statement:** All EKF subscriptions and publishers are depth 1. Pose and twist callbacks push into staging queues of at most 5 and 2 entries that the timer drains; overflow drops the oldest.
- **Citation:** autoware_core@1.10.0:localization/autoware_ekf_localizer/src/ekf_localizer_node.cpp:L70 "create_publisher<nav_msgs::msg::Odometry>(\"ekf_odom\", 1);"; autoware_core@1.10.0:localization/autoware_ekf_localizer/src/ekf_localizer.cpp:L84 "pose_queue_tmp_.push(pose_msg);"; autoware_launch@0.53.0:autoware_universe_launch/autoware_localization_config/config/ekf_localizer.param.yaml:L35 "max_twist_queue_size: 2 # if multiple measurements arrive within one ekf_dt, this limits must be adjusted."
- **Status:** adopted

### AWF-LOC-006 — EKF reports a missing pose/twist after 50 (WARN) / 100 (ERROR) ticks
- **Class:** 1 (AWF)
- **Applies to:** autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — header
- **Statement:** 50 ticks = 1.0 s WARN, 100 ticks = 2.0 s ERROR without a pose (or twist) update.
- **Citation:** autoware_launch@0.53.0:autoware_universe_launch/autoware_localization_config/config/ekf_localizer.param.yaml:L53 "pose_no_update_count_threshold_error: 100"; autoware_core@1.10.0:localization/autoware_ekf_localizer/src/utils/diagnostics.cpp:L86 "if (no_update_count >= no_update_count_threshold_error) {"
- **Status:** adopted

### AWF-LOC-007 — EKF outputs carry the tick time
- **Class:** 1 (AWF)
- **Applies to:** autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — header
- **Statement:** Every EKF output is stamped with the timer tick time, not the measurement time.
- **Citation:** autoware_core@1.10.0:localization/autoware_ekf_localizer/src/ekf_localizer.cpp:L332 "result.pose.header.stamp = t_curr;"
- **Status:** adopted

### AWF-LOC-008 — EKF runs a single-threaded executor
- **Class:** 1 (AWF)
- **Applies to:** autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — nodes.autoware_ekf_localizer_node (no `concurrency:`, all paths serialise)
- **Citation:** autoware_core@1.10.0:localization/autoware_ekf_localizer/CMakeLists.txt:L42 "ROS2_EXECUTOR SingleThreadedExecutor"
- **Statement:** The timer and the measurement callbacks share one thread.
- **Status:** adopted

### AWF-LOC-009 — map->base_link TF sent once per EKF tick
- **Class:** 1 (AWF)
- **Applies to:** autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — pub.tf
- **Statement:** The TF is broadcast from the tick's publish step, so its rate is `predict_frequency`; `tf_rate` is read but not used.
- **Citation:** autoware_core@1.10.0:localization/autoware_ekf_localizer/src/ekf_localizer_node.cpp:L331 "tf_br_->sendTransform(transform_stamped);"; autoware_core@1.10.0:localization/autoware_ekf_localizer/src/utils/hyper_parameters.cpp:L31 "p.tf_rate_ = node->declare_parameter<double>(\"node.tf_rate\");"
- **Status:** adopted

### AWF-LOC-010 — NDT scan input: best effort, depth 1
- **Class:** 1 (AWF)
- **Applies to:** autoware_ndt_scan_matcher/launch/ndt_scan_matcher.contract.yaml — sub.points_raw.qos
- **Citation:** autoware_core@1.10.0:localization/autoware_ndt_scan_matcher/src/ndt_scan_matcher_core.cpp:L104 "\"points_raw\", rclcpp::SensorDataQoS().keep_last(1),"
- **Statement:** A scan arriving while NDT is busy replaces the queued one.
- **Status:** adopted

### AWF-LOC-011 — NDT scan age tolerance 1.0 s (warning only)
- **Class:** 1 (AWF)
- **Applies to:** autoware_ndt_scan_matcher/launch/ndt_scan_matcher.contract.yaml — sub.points_raw.max_outage
- **Statement:** NDT raises a WARN for a scan older than `sensor_points.timeout_sec` = 1.0 s and processes it anyway.
- **Citation:** autoware_launch@0.53.0:autoware_universe_launch/autoware_localization_config/config/ndt_scan_matcher/ndt_scan_matcher.param.yaml:L29 "timeout_sec: 1.0"; autoware_core@1.10.0:localization/autoware_ndt_scan_matcher/src/ndt_scan_matcher_core.cpp:L434 "// return false;"
- **Status:** adopted

### AWF-LOC-012 — NDT execution above 100 ms means it probably cannot match
- **Class:** 1 (AWF)
- **Applies to:** autoware_ndt_scan_matcher/launch/ndt_scan_matcher.contract.yaml — paths.scan.max_latency (number read from it, bound decided by GAP-LOC-002)
- **Citation:** autoware_launch@0.53.0:autoware_universe_launch/autoware_localization_config/config/ndt_scan_matcher/ndt_scan_matcher.param.yaml:L81 "critical_upper_bound_exe_time_ms: 100.0"; autoware_core@1.10.0:localization/autoware_ndt_scan_matcher/src/ndt_scan_matcher_core.cpp:L702 "if (exe_time > param_.validation.critical_upper_bound_exe_time_ms) {"
- **Statement:** NDT raises a WARN when one alignment takes longer than 100 ms.
- **Status:** adopted

### AWF-LOC-013 — NDT EKF-pose input and pose outputs depth 10
- **Class:** 1 (AWF)
- **Applies to:** autoware_ndt_scan_matcher/launch/ndt_scan_matcher.contract.yaml — sub.ekf_pose_with_covariance.qos, pub.*.qos
- **Citation:** autoware_core@1.10.0:localization/autoware_ndt_scan_matcher/src/ndt_scan_matcher_core.cpp:L100 "\"ekf_pose_with_covariance\", 10,"; same file:L132 "(\"ndt_pose\", 10);"
- **Statement:** Keep-last 10 on the EKF pose input and the two pose outputs.
- **Status:** adopted

### AWF-LOC-014 — NDT map update: 1 s timer, blocking map-loader call without overall timeout
- **Class:** 1 (AWF)
- **Applies to:** autoware_ndt_scan_matcher/launch/ndt_scan_matcher.contract.yaml — paths.map_update.trigger, cli.pcd_loader_service.call
- **Citation:** autoware_core@1.10.0:localization/autoware_ndt_scan_matcher/src/ndt_scan_matcher_core.cpp:L93 "constexpr double map_update_dt = 1.0;"; same file:L236-L240 "while (status != std::future_status::ready) {"
- **Statement:** The timer waits 1 s at a time until the map loader answers, without bound.
- **Status:** adopted

### AWF-LOC-015 — NDT runs a multi-threaded executor with separate callback groups
- **Class:** 1 (AWF)
- **Applies to:** autoware_ndt_scan_matcher/launch/ndt_scan_matcher.contract.yaml — nodes.ndt_scan_matcher.concurrency
- **Citation:** autoware_core@1.10.0:localization/autoware_ndt_scan_matcher/CMakeLists.txt:L58 "ROS2_EXECUTOR MultiThreadedExecutor"; autoware_core@1.10.0:localization/autoware_ndt_scan_matcher/src/ndt_scan_matcher_core.cpp:L85-L86 "rclcpp::CallbackGroup::SharedPtr sensor_callback_group ="
- **Statement:** The scan, the EKF-pose buffer and the map timer are in three callback groups and may run concurrently.
- **Status:** adopted

### AWF-LOC-016 — NDT interpolates the buffered EKF pose (1.0 s, 10 m validity)
- **Class:** 1 (AWF)
- **Applies to:** autoware_ndt_scan_matcher/launch/ndt_scan_matcher.contract.yaml — sub.ekf_pose_with_covariance.sampled
- **Citation:** autoware_core@1.10.0:localization/autoware_ndt_scan_matcher/src/ndt_scan_matcher_core.cpp:L191 "initial_pose_buffer_ = std::make_unique<SmartPoseBuffer>("; autoware_launch@0.53.0:autoware_universe_launch/autoware_localization_config/config/ndt_scan_matcher/ndt_scan_matcher.param.yaml:L72 "initial_pose_timeout_sec: 1.0"
- **Statement:** The scan callback interpolates the EKF poses bracketing the scan stamp; either one more than 1.0 s from the scan, or 10 m apart, fails the scan.
- **Status:** adopted

### AWF-LOC-017 — gyro_odometer QoS 10
- **Class:** 1 (AWF)
- **Applies to:** autoware_gyro_odometer/launch/gyro_odometer.contract.yaml — sub.*.qos, pub.*.qos
- **Citation:** autoware_core@1.10.0:localization/autoware_gyro_odometer/src/gyro_odometer_node.cpp:L87 "\"vehicle/twist_with_covariance\", rclcpp::QoS{10},"; same file:L91 "\"imu\", rclcpp::QoS{10},"
- **Statement:** Inputs and outputs are keep-last 10.
- **Status:** adopted

### AWF-LOC-018 — gyro_odometer pairs inputs within a relative 0.2 s window
- **Class:** 1 (AWF)
- **Applies to:** autoware_gyro_odometer/launch/gyro_odometer.contract.yaml — sub.*.max_outage (number); paths.fuse (comment: no `sync:`)
- **Statement:** Each arrival attempts a fusion; the newer of the two latest stamps is the reference, and an input more than `message_timeout_sec` = 0.2 s older clears both queues. Output only when both queues hold data.
- **Citation:** autoware_core@1.10.0:localization/autoware_gyro_odometer/config/gyro_odometer.param.yaml:L4 "message_timeout_sec: 0.2"; autoware_core@1.10.0:localization/autoware_gyro_odometer/src/gyro_odometer.cpp:L39 "concat_gyro_and_odometer(std::max(latest_vehicle_twist_ros_time_, latest_imu_ros_time_));"; same file:L100 "if (latest_vehicle_twist_dt > message_timeout_sec_) {"
- **Status:** adopted

### AWF-LOC-019 — gyro_odometer diagnostic timer 100 ms
- **Class:** 1 (AWF)
- **Applies to:** autoware_gyro_odometer/launch/gyro_odometer.contract.yaml — header
- **Citation:** autoware_core@1.10.0:localization/autoware_gyro_odometer/src/gyro_odometer_node.cpp:L107 "this, this->get_clock(), std::chrono::milliseconds(100),"
- **Statement:** The status diagnostic (ERROR on timeout) is published every 100 ms.
- **Status:** adopted

### AWF-LOC-020 — stop_filter QoS 1
- **Class:** 1 (AWF)
- **Applies to:** autoware_stop_filter/launch/stop_filter.contract.yaml — sub.odom_in.qos, pub.stop_flag.qos
- **Citation:** autoware_core@1.10.0:localization/autoware_stop_filter/src/stop_filter_node.cpp:L27 "\"input/odom\", 1,"
- **Statement:** Depth 1 on input and outputs; one output per input.
- **Status:** adopted

### AWF-LOC-021 — twist2accel: QoS 1, output from odometry only (use_odom)
- **Class:** 1 (AWF)
- **Applies to:** autoware_twist2accel/launch/twist2accel.contract.yaml — sub.*.qos, paths.from_twist (output: [])
- **Citation:** autoware_core@1.10.0:localization/autoware_twist2accel/src/twist2accel.cpp:L31 "\"input/odom\", 1, std::bind(&Twist2Accel::callback_odometry, this, _1));"; autoware_launch@0.53.0:autoware_universe_launch/autoware_localization_config/config/twist2accel.param.yaml:L16 "use_odom: true"
- **Statement:** With `use_odom: true` the twist callback returns at once.
- **Status:** adopted

### AWF-LOC-022 — pose_instability_detector: 0.5 s timer over cached inputs
- **Class:** 1 (AWF)
- **Applies to:** autoware_pose_instability_detector/launch/pose_instability_detector.contract.yaml — sub.*, pub.diff_pose.qos, paths.check.trigger
- **Citation:** autoware_launch@0.53.0:autoware_universe_launch/autoware_localization_config/config/pose_instability_detector.param.yaml:L16 "timer_period: 0.5"; autoware_universe@0.53.2:localization/autoware_pose_instability_detector/src/pose_instability_detector.cpp:L64 "\"~/input/odometry\", 10,"
- **Statement:** Depth-10 inputs, read by a 0.5 s timer.
- **Status:** adopted

### AWF-LOC-023 — localization_error_monitor QoS
- **Class:** 1 (AWF)
- **Applies to:** autoware_localization_error_monitor/launch/localization_error_monitor.contract.yaml — sub.odom.qos, pub.ellipse_marker.qos
- **Citation:** autoware_universe@0.53.2:localization/autoware_localization_error_monitor/src/localization_error_monitor.cpp:L47 "\"input/odom\", 1,"; same file:L50-L51 "durable_qos.transient_local();  // option for latching"
- **Statement:** Depth-1 input; latched marker output.
- **Status:** adopted

### AWF-LOC-024 — pose initializer rejects a GNSS pose older than 3.0 s
- **Class:** 1 (AWF)
- **Applies to:** autoware_pose_initializer/launch/pose_initializer.contract.yaml — sub.gnss_pose_cov.{qos,sampled,max_outage}, paths.{on_initialize,align}.reads
- **Citation:** autoware_launch@0.53.0:autoware_universe_launch/autoware_localization_config/config/pose_initializer.param.yaml:L20 "gnss_pose_timeout: 3.0 # [sec]"; autoware_core@1.10.0:localization/autoware_pose_initializer/src/gnss_module.cpp:L53 "if (is_pose_stale(rclcpp::Time(pose_->header.stamp), clock_->now(), timeout_)) {"
- **Statement:** The cached GNSS pose is used for initialization only if it is at most 3.0 s old (header.stamp). No publish age is written: it would start at the u-blox driver, whose source latency no AWF document or register entry gives, and gnss_poser's on_fix path has no budget.
- **Status:** adopted

### AWF-LOC-025 — pose initializer stop-check input and reset output, depth 1
- **Class:** 1 (AWF)
- **Applies to:** autoware_pose_initializer/launch/pose_initializer.contract.yaml — sub.stop_check_twist, paths.on_initialize.reads, pub.pose_reset
- **Citation:** autoware_core@1.10.0:localization/autoware_pose_initializer/src/stop_check_module.cpp:L23 "\"stop_check_twist\", 1, std::bind(&StopCheckModule::on_twist, this, std::placeholders::_1));"; autoware_core@1.10.0:localization/autoware_pose_initializer/src/pose_initializer_core.cpp:L36 "pub_reset_(create_publisher<PoseWithCovarianceStamped>(\"pose_reset\", 1))"
- **Statement:** The twist fills a stop-check buffer read by an initialize request.
- **Status:** adopted

### AWF-LOC-026 — pose initializer client calls block without a timeout
- **Class:** 1 (AWF)
- **Applies to:** autoware_pose_initializer/launch/pose_initializer.contract.yaml — cli.*.call (no `timeout:`)
- **Citation:** autoware_core@1.10.0:localization/autoware_pose_initializer/src/localization_module.cpp:L51 "const auto res = cli_align_->async_send_request(req).get();"; autoware_core@1.10.0:localization/autoware_pose_initializer/src/localization_trigger_module.cpp:L66 "if (future.get()->success) {"; autoware_core@1.10.0:map/autoware_map_height_fitter/src/map_height_fitter.cpp:L148 "while (status != std::future_status::ready) {"
- **Statement:** NDT align, the EKF/NDT triggers and the partial map load are waited for without bound.
- **Status:** adopted

### AWF-LOC-027 — initialization requester: 1 Hz timer, blocking call
- **Class:** 1 (AWF)
- **Applies to:** autoware_pose_initialization_requester/launch/pose_initialization_requester.contract.yaml — paths.request.trigger, cli.initialize.call
- **Citation:** autoware_universe@0.53.2:localization/autoware_pose_initialization_requester/src/pose_initialization_requester.cpp:L31 "const auto period = rclcpp::Rate(1.0).period();"; same file:L45 "cli_initialize_->call(req);  // GNSS is used if pose is empty."
- **Statement:** While UNINITIALIZED, it requests AUTO initialization once a second and waits for the answer.
- **Status:** adopted

### AWF-LOC-028 — localization monitoring covers the EKF pose and the TF only
- **Class:** 1 (AWF)
- **Applies to:** autoware_launch/launch/component_localization.contract.yaml — header (reason for GAP-LOC-010)
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/component_state_monitor/topics.yaml:L32 "topic: /localization/pose_twist_fusion_filter/pose"; autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/localization.yaml:L9-L13 "{ type: link, link: /autoware/localization/topic_rate_check/transform }"
- **Statement:** The rate monitors (WARN 5 Hz, ERROR 1 Hz / 1 s) watch `/localization/pose_twist_fusion_filter/pose` and the TF; the graph adds NDT, accuracy and EKF diagnostics.
- **Status:** adopted

### AWF-LOC-029 — localization assumes steady IMU rate and exact stamps
- **Class:** 1 (AWF)
- **Applies to:** sample_sensor_kit_launch/launch/imu.contract.yaml — header
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/localization/index.md:L348 "Internal sensor observation such as IMU continuously keeps the proper frequency."; same file:L350 "Estimated poses can be inaccurate or unstable if the timestamps are not exact."
- **Statement:** Design assumptions, without numbers.
- **Status:** adopted

### AWF-LOC-030 — kinematic-state freshness 60 ms at a safety consumer (open proposal)
- **Class:** 1 (AWF)
- **Applies to:** autoware_stop_filter/launch/stop_filter.contract.yaml — pub.odom_out (comment: the consumers in the control/system contracts)
- **Citation:** https://github.com/orgs/autowarefoundation/discussions/7288 "| Kinematic state (reference) | `/localization/kinematic_state` | `nav_msgs/Odometry` | 50 Hz | 60 ms |"
- **Statement:** The safety-island reference design discussion (open, not adopted by AWF) sets 50 Hz and a 60 ms age limit for `/localization/kinematic_state` at its consumer. Offered to the control/system contracts for their `max_outage`.
- **Status:** proposed (an AWF discussion, not an AWF decision)

### AWF-LOC-031 — EKF delay compensation trusts header.stamp = sensor time
- **Class:** 1 (AWF)
- **Applies to:** autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — header (input of GAP-LOC-009)
- **Citation:** autoware_core@1.10.0:localization/autoware_ekf_localizer/README.md:L114 "Check header time in pose and twist message is set to sensor time appropriately, because time delay is calculated from this value."
- **Statement:** Measurement stamps must be sensor time.
- **Status:** adopted

### AWF-LOC-032 — pointcloud_preprocessor filters: SensorDataQoS in and out
- **Class:** 1 (AWF)
- **Applies to:** autoware_localization_launch/launch/util.contract.yaml — nodes.*.{sub.input,pub.output}.qos
- **Citation:** autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/src/filter.cpp:L181 "\"input\", rclcpp::SensorDataQoS().keep_last(max_queue_size_), cb);"; same file:L101 "\"output\", rclcpp::SensorDataQoS().keep_last(max_queue_size_), pub_options);"
- **Statement:** Best-effort input and output for the three NDT input filters.
- **Status:** adopted

### AWF-LOC-033 — the pose initializer creates its GNSS and stop-check subscriptions only when those modules are enabled
- **Class:** 1 (AWF)
- **Applies to:** autoware_pose_initializer/launch/pose_initializer.contract.yaml — header, sub.{gnss_pose_cov,stop_check_twist}; tier4_simulator_launch/launch/simulator.contract.yaml — deviations (endpoint-unwired); autoware_launch/launch/logging_simulator.contract.yaml — deviations (endpoint-unwired, stop_check_twist)
- **Statement:** The `GnssModule` (subscription `gnss_pose_cov`) exists only with `gnss_enabled`, the `StopCheckModule` (subscription `stop_check_twist`) only with `stop_check_enabled`. The planning simulator includes the pose initializer with both false (localization_sim_mode `api` and `pose_twist_estimator`), so there the node has neither subscription. The logging simulator runs in `system_run_mode` logging_simulation, for which component_localization.launch.xml turns the stop check off, so there the node has no `stop_check_twist` subscription. In the vehicle tree both exist and are wired.
- **Citation:**
  - autoware_core@1.10.0:localization/autoware_pose_initializer/src/pose_initializer_core.cpp:L52-L54 "if (declare_parameter<bool>(\"gnss_enabled\")) {" "gnss_ = std::make_unique<GnssModule>(this);", L63-L67 "if (declare_parameter<bool>(\"stop_check_enabled\")) {" ... "stop_check_ = std::make_unique<StopCheckModule>(this, stop_check_duration_ + 1.0);"
  - autoware_launch@0.53.0:tier4_universe_launch/tier4_simulator_launch/launch/simulator.launch.xml:L49 "<arg name=\"gnss_enabled\" value=\"false\"/>", L52 "<arg name=\"stop_check_enabled\" value=\"false\"/>"
  - autoware_launch@0.53.0:autoware_launch/launch/components/component_localization.launch.xml:L33 "<let name=\"stop_check_enabled\" unless=\"$(eval &quot;'$(var system_run_mode)'=='online'&quot;)\" value=\"false\"/>"
- **Status:** adopted (the unwired endpoints are kept as deviations in the planning and logging simulators: the grammar has no condition on an endpoint)

### AWF-SEN-001 — imu_corrector raw input: reliable, depth 1
- **Class:** 1 (AWF)
- **Applies to:** autoware_imu_corrector/launch/imu_corrector.contract.yaml — sub.input.qos
- **Citation:** autoware_universe@0.53.2:sensing/autoware_imu_corrector/src/imu_corrector_core.cpp:L82 "\"input\", rclcpp::QoS{1}, std::bind(&ImuCorrector::callback_imu, this, std::placeholders::_1));"
- **Statement:** A sample arriving before the callback ran replaces the queued one; a best-effort driver cannot connect.
- **Status:** adopted

### AWF-SEN-002 — imu_corrector bias/scale inputs (cached) and output QoS
- **Class:** 1 (AWF)
- **Applies to:** autoware_imu_corrector/launch/imu_corrector.contract.yaml — sub.gyro_bias_input, sub.gyro_scale_input, paths.correct.reads, pub.output
- **Citation:** autoware_universe@0.53.2:sensing/autoware_imu_corrector/src/imu_corrector_core.cpp:L84 "\"gyro_bias_input\", rclcpp::SensorDataQoS(),"; same file:L89 "imu_pub_ = create_publisher<sensor_msgs::msg::Imu>(\"output\", rclcpp::QoS{10});"
- **Statement:** Bias and scale are best-effort and cached for the next IMU sample; the output is keep-last 10.
- **Status:** adopted

### AWF-SEN-003 — gyro_bias_estimator QoS and buffering
- **Class:** 1 (AWF)
- **Applies to:** autoware_imu_corrector/launch/gyro_bias_estimator.contract.yaml — sub.*, pub.*, paths.estimate_bias
- **Citation:** autoware_universe@0.53.2:sensing/autoware_imu_corrector/src/gyro_bias_estimator.cpp:L73 "\"~/input/imu_raw\", rclcpp::SensorDataQoS(),"; same file:L309 "pose_buf_.push_back(pose);"; autoware_universe@0.53.2:sensing/autoware_imu_corrector/config/gyro_bias_estimator.param.yaml:L4 "timer_callback_interval_sec: 0.1 # [sec]"
- **Statement:** All inputs and the bias/scale outputs are SensorDataQoS; odometry is buffered for a 0.1 s timer that drains it and re-estimates the bias (same file:L669-L671); the timer publishes nothing, the IMU callback publishes the bias with the next sample (L298).
- **Status:** adopted

### AWF-SEN-004 — gnss_poser QoS 1; projector info latched
- **Class:** 1 (AWF)
- **Applies to:** autoware_gnss_poser/launch/gnss_poser.contract.yaml — sub.*, pub.*, paths.on_fix.reads
- **Citation:** autoware_core@1.10.0:sensing/autoware_gnss_poser/src/gnss_poser_node.cpp:L76 "\"fix\", rclcpp::QoS{1},"; same file:L64 "\"/map/map_projector_info\", rclcpp::QoS{1}.transient_local(),"
- **Statement:** Depth 1 everywhere; one pose per fix.
- **Status:** adopted

### AWF-SEN-005 — the AWF sample IMU driver design runs at 100 Hz
- **Class:** 1 (AWF)
- **Applies to:** sample_sensor_kit_launch/launch/imu.contract.yaml — header (input of GAP-SEN-001)
- **Citation:** autoware_launch@0.53.0:autoware_sample_designs/design/node/sensing/imu/TamagawaImuCanDriver.node.yaml:L33 "- periodic: 100 # Hz"
- **Statement:** The sample design publishes the raw IMU at 100 Hz.
- **Status:** adopted

### AWF-SEN-006 — the sample sensor kit launches no IMU driver
- **Class:** 1 (AWF)
- **Applies to:** sample_sensor_kit_launch/launch/imu.contract.yaml — topics./sensing/imu/tamagawa/imu_raw.external
- **Citation:** autoware_launch@0.53.0:sensor_kit/sample_sensor_kit_launch/sample_sensor_kit_launch/launch/imu.launch.xml:L7 "<!-- <group>"
- **Statement:** The driver block is commented out; the raw IMU topic is a boundary input.
- **Status:** adopted

### AWF-SEN-007 — the u-blox driver is respawned after 1.0 s
- **Class:** 1 (AWF)
- **Applies to:** sample_sensor_kit_launch/launch/gnss.contract.yaml — header
- **Citation:** autoware_launch@0.53.0:sensor_kit/sample_sensor_kit_launch/sample_sensor_kit_launch/launch/gnss.launch.xml:L15 "respawn=\"true\" respawn_delay=\"1.0\""
- **Statement:** A crashed GNSS driver comes back after 1 s.
- **Status:** adopted

## Class 2 — missing from AWF

### GAP-LOC-001 — EKF tick within 10 ms, at most 1 late tick in 10
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — paths.predict_update.max_latency, paths.predict_update.miss
- **Statement:** One tick (predict, queued updates, publish, TF) finishes within 10 ms; at most 1 of any 10 ticks misses it, never 2 in a row.
- **Reason:** The single-threaded executor (AWF-LOC-008) runs the measurement callbacks between ticks; a tick longer than half the 20 ms period delays the next one. A late tick distorts `dt` and the accumulated delay table the 1.0 s gate uses (AWF-LOC-004); AWF only warns at dt > 0.1 s. 10 ms = 20 ms period / 2.
- **Inputs:** AWF-LOC-003, AWF-LOC-008
- **Status:** proposed (confirm with `play_launch measure`)
- **Autoware 2.1.0 meets it:** unknown — measure (the EKF runs one timer on a SingleThreadedExecutor; no tick deadline or miss check)

### GAP-LOC-002 — NDT alignment within 100 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_ndt_scan_matcher/launch/ndt_scan_matcher.contract.yaml — paths.scan.max_latency
- **Statement:** One scan alignment ends within `critical_upper_bound_exe_time_ms` (100 ms).
- **Reason:** Autoware's own threshold is only a WARN (AWF-LOC-012); as a path bound it sizes the LiDAR-to-pose chain (GAP-LOC-006) and keeps NDT inside one 10 Hz scan period, so the depth-1 input (AWF-LOC-010) is not overwritten while NDT is busy.
- **Inputs:** AWF-LOC-012, AWF-LOC-010
- **Status:** adopted
- **Autoware 2.1.0 meets it:** unknown — measure (ndt_scan_matcher_core.cpp only WARNs when exe_time exceeds critical_upper_bound_exe_time_ms; nothing enforces it)

### GAP-LOC-003 — pose input to the EKF at 5 Hz or more
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — sub.in_pose_with_covariance.min_rate
- **Statement:** The pose estimator delivers at least 5 Hz to the EKF.
- **Reason:** AWOV-007 gives 10 Hz as a reference, not a requirement. 5 Hz = half of it: one lost scan of two. Below it the EKF dead-reckons for more than 10 ticks between corrections; AWF notices only after 50 ticks (AWF-LOC-006).
- **Inputs:** AWF-LOC-006
- **Status:** proposed
- **Autoware 2.1.0 meets it:** partly — NDT publishes once per scan (about 10 Hz with the stock LiDAR) but nothing checks the rate; the EKF reacts only at no_update_count 50/100 ticks (diagnostics.cpp L82, L86)

### GAP-LOC-004 — twist input bounds: absolute age 0.2 s, rate 25 Hz
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_gyro_odometer/launch/gyro_odometer.contract.yaml — sub.*.max_outage; autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — sub.in_twist_with_covariance.min_rate
- **Statement:** The vehicle twist and the IMU are each at most 0.2 s old (absolute, now - stamp) at gyro_odometer, and the fused twist reaches the EKF at 25 Hz or more.
- **Reason:** gyro_odometer's timeout is relative (AWF-LOC-018): a common stall of both inputs (one CAN gateway, one driver host) produces no timeout; only the EKF notices, after 1 s. The 0.2 s reuses AWF's own window. 25 Hz = one twist update at least every second EKF tick, below the 30 Hz floor of the vehicle status (GAP-VEH-002) to allow one lost pairing in six.  Spans (rlm v0.3.55): the 0.2 s is written as the hop + silence after publication; the inputs' publish ages (vehicle interface, IMU driver) have no number (GAP-VEH-003, GAP-SEN-002), so no max_publish_age is written.
- **Inputs:** AWF-LOC-018, GAP-VEH-002
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — gyro_odometer ages each input against the newer of the two stamps, never now(); the EKF has no twist-rate check below 50 ticks; add an absolute age check

### GAP-LOC-005 — measurement freshness behind a fresh-looking EKF output
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — header (a hazard for the system contract)
- **Statement:** In AUTONOMOUS, the time since the EKF last applied a pose update is at most 0.5 s and the time since it last applied a twist update at most 0.1 s, both measured on the EKF tick clock (not header.stamp); exceeding either is a localization fault.
- **Reason:** EKF outputs carry the tick time (AWF-LOC-007) and the EKF dead-reckons; AWF raises ERROR only after 2 s (AWF-LOC-006), that is 2 s x odd_speed of dead reckoning (8.3 m at the sample 4.17 m/s; docs/odd.md). The ages are taken on the tick clock because GAP-LOC-004 already admits twist inputs whose stamps are 0.2 s old, which a 0.1 s stamp-age limit would contradict. 0.5 s = 5 NDT periods at 10 Hz; 0.1 s = 5 EKF ticks. Not expressible on a subscriber (the EKF reads its inputs on a timer, so no `fault_reaction` can attach), hence a hazard proposal.
- **Inputs:** AWF-LOC-006, AWF-LOC-007
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — the EKF only counts ticks without an update (WARN 50, ERROR 100) and reports delay_time as a key value; no 0.5 s pose / 0.1 s twist freshness fault exists

### GAP-LOC-006 — LiDAR to NDT pose within 150 ms; to kinematic_state within 200 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/component_localization.contract.yaml — event_chains.lidar_to_ndt_pose.max_latency, event_chains.lidar_to_kinematic_state.max_latency
- **Statement:** From the concatenated cloud to the NDT pose: 150 ms; to `/localization/kinematic_state`: 200 ms.
- **Reason:** AWOV-006 is N/A (AWF-LOC-001). Budget: crop 10 + voxel 20 + random 5 + NDT 100 (GAP-LOC-002) = 135 ms, +15 ms transport and margin = 150 ms; + 40 ms (GAP-LOC-007) = 190, rounded to 200 ms. Far inside the 1.0 s EKF window (AWF-LOC-004), so no result is rejected for age.
- **Inputs:** GAP-LOC-002, GAP-LOC-007, GAP-LOC-011, AWF-LOC-004
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (no end-to-end bound in code; the EKF only drops data older than its 1.0 s window)

### GAP-LOC-007 — pose/twist input to kinematic_state within 40 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/component_localization.contract.yaml — event_chains.ndt_pose_to_kinematic_state.max_latency, event_chains.twist_to_kinematic_state.max_latency
- **Statement:** A pose or twist measurement shows up in `/localization/kinematic_state` within 40 ms.
- **Reason:** One EKF period of sampling (20 ms) + the tick (10 ms, GAP-LOC-001) + stop_filter (1 ms) = 31 ms; 40 ms leaves 9 ms for transport. The checker's derived route is 31 ms.
- **Inputs:** AWF-LOC-003, GAP-LOC-001, GAP-LOC-011
- **Status:** adopted
- **Autoware 2.1.0 meets it:** unknown — measure (no latency check from pose/twist arrival through the EKF tick and stop_filter)

### GAP-LOC-008 — bounded answers from the map loader
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_ndt_scan_matcher/launch/ndt_scan_matcher.contract.yaml — cli.pcd_loader_service (comment); the map contract's servers of `/map/get_differential_pointcloud_map` and `/map/get_partial_pointcloud_map`
- **Statement:** NDT's differential map request is answered within map_margin / odd_speed - 1 s, with map_margin = map_radius - lidar_radius - update_distance = 150 - 100 - 20 = 30 m and odd_speed the deployment's ODD speed (motion_velocity_planner `max_vel`, docs/odd.md): 30 / 4.17 - 1 = 6.2 s at the sample configuration. The map loader server's share of it is GAP-MAP-001 (`max_response` on its server).
- **Reason:** NDT's map timer waits without bound (AWF-LOC-014), as does the pose initializer (AWF-LOC-026). A hung map server freezes map updates while the vehicle drives on. With update_distance 20 m, map_radius 150 m and lidar_radius 100 m (ndt_scan_matcher.param.yaml L141-L147), the scan leaves the loaded map 150 - 100 = 50 m from the last load centre, that is 30 m after the update is requested, and the request is noticed by the 1 s map timer (AWF-LOC-014). So the answer must come within 30 m / odd_speed - 1 s: 6.2 s at the sample 4.17 m/s. The former fixed 5 s held only up to an ODD speed of 30 m / 6 s = 5 m/s (at 16.7 m/s the budget is 0.8 s), so the bound is now stated as a function of odd_speed. The client code has no timeout fact to write, so the bound goes on the server.
- **Inputs:** AWF-LOC-014, AWF-SYS-037
- **Status:** proposed (derived from odd_speed; the server-side share is GAP-MAP-001)
- **Autoware 2.1.0 meets it:** no — differential_map_loader serves PCD loads synchronously with no deadline and the NDT client waits without bound; the server must answer within the bound

### GAP-LOC-009 — one time base for all localization inputs
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/component_localization.contract.yaml — header; autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — header
- **Statement:** LiDAR, IMU, vehicle status and the Autoware host share one clock (e.g. PTP), with each source's offset at most 5 ms (GAP-VEH-005, GAP-SEN-007).
- **Reason:** EKF delay compensation (AWF-LOC-031), NDT pose interpolation (AWF-LOC-016) and gyro_odometer pairing subtract stamps from each other and from now(). AWF assumes exact stamps (AWF-LOC-029) without a bound. 5 ms is 1/4 of the 20 ms EKF step, the bound the vehicle (GAP-VEH-005) and LiDAR/camera (GAP-SEN-007) entries already state. Platform-file fact (link `clock`), not a contract key.
- **Inputs:** AWF-LOC-029, AWF-LOC-031
- **Status:** proposed
- **Autoware 2.1.0 meets it:** n/a (deployment choice) (clock synchronisation is a platform setting; no Autoware code checks the clock offset)

### GAP-LOC-010 — monitor what the consumers read
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/component_localization.contract.yaml — header; autoware_pose_instability_detector/launch/pose_instability_detector.contract.yaml — header
- **Statement:** `/localization/kinematic_state` and `/localization/acceleration` get rate and age monitors (age 100 ms, error after 1 s silence like AWF's), and the gyro_odometer, pose_instability_detector, IMU and GNSS diagnostics join `/autoware/localization`.
- **Reason:** AWF monitors the EKF pose and the TF only (AWF-LOC-028); a stop_filter or twist2accel crash leaves control without input and no diagnostic fires, and gyro_odometer's timeout ERROR never reaches the MRM decision.
- **Inputs:** AWF-LOC-028
- **Status:** proposed (system contract)
- **Autoware 2.1.0 meets it:** no — topics.yaml monitors only the map->base_link /tf and /localization/pose_twist_fusion_filter/pose; diagnostics/localization.yaml has no gyro_odometer, pose_instability, IMU/GNSS, kinematic_state or acceleration unit

### GAP-LOC-011 — hop budgets of the localization chains
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_gyro_odometer/launch/gyro_odometer.contract.yaml, autoware_stop_filter/launch/stop_filter.contract.yaml, autoware_twist2accel/launch/twist2accel.contract.yaml, autoware_localization_error_monitor/launch/localization_error_monitor.contract.yaml, autoware_localization_launch/launch/util.contract.yaml — paths.*.max_latency
- **Statement:** gyro_odometer 2 ms, stop_filter 1 ms, twist2accel 1 ms, localization_error_monitor 2 ms, crop 10 ms, voxel grid 20 ms, random downsample 5 ms.
- **Reason:** An event chain is checkable only when every hop has a cost. The numbers allocate GAP-LOC-006/007 among the hops (`source: allocated`): the small nodes copy or filter one message; the voxel filter dominates the point-cloud preprocessing.
- **Inputs:** GAP-LOC-006, GAP-LOC-007
- **Status:** proposed (confirm with `play_launch measure`)
- **Autoware 2.1.0 meets it:** unknown — measure (no per-hop latency check in gyro_odometer, stop_filter, twist2accel, the error monitor or the preprocessing filters)

### GAP-LOC-012 — initialization is not a run-time path
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_pose_initializer/launch/pose_initializer.contract.yaml — header (for the system contract's modes)
- **Statement:** AUTONOMOUS is unavailable unless `/localization/initialization_state` is INITIALIZED; the unbounded initialization calls (AWF-LOC-026, AWF-LOC-027) are then off every run-time route.
- **Reason:** The initialization chain blocks without timeouts by design (alignment takes seconds); it is safe only if no driving mode depends on it.
- **Inputs:** AWF-LOC-026, AWF-LOC-027
- **Status:** proposed (system contract)
- **Autoware 2.1.0 meets it:** yes — autoware-main.yaml /autoware/modes/autonomous links /autoware/localization/state; default_adapi localization.cpp reports ERROR unless INITIALIZED

### GAP-SEN-001 — raw IMU at 50 Hz or more, at most 200 Hz one at a time
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_imu_corrector/launch/imu_corrector.contract.yaml — sub.input.min_rate, sub.input.arrival_curve
- **Statement:** The IMU driver publishes at no less than 50 Hz and no more than 200 Hz, without bursts.
- **Reason:** AWF assumes "the proper frequency" without a number (AWF-LOC-029). gyro_odometer outputs at the rate of its slower input, so 50 Hz gives one gyro sample per EKF tick. imu_corrector's depth-1 input (AWF-SEN-001) overwrites a second sample before the callback: burst 1. 200 Hz = 2x the sample design (AWF-SEN-005), the rate the corrector and gyro_odometer callbacks are budgeted for.
- **Inputs:** AWF-LOC-029, AWF-SEN-001, AWF-SEN-005
- **Status:** proposed
- **Autoware 2.1.0 meets it:** n/a (deployment choice) (the sample kit's imu.launch.xml has the driver commented out, so the rate is the integrator's driver; imu_corrector checks no rate)

### GAP-SEN-002 — raw IMU at most 100 ms old at the corrector
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_imu_corrector/launch/imu_corrector.contract.yaml — sub.input.max_outage
- **Statement:** The raw IMU sample is received at most 100 ms after its publication (max_latency + max_outage). Its age at publication (the driver's capture to publish) adds to that and is not bounded: no register entry or AWF document gives the IMU driver's source latency, so no max_publish_age is written.
- **Reason:** As GAP-VEH-003: both gyro_odometer inputs within 100 ms keep their spread under the 0.2 s pairing window (AWF-LOC-018). Spans (rlm v0.3.55): the 100 ms were the time from publication to receipt (hop + silence); the publish age is the sensor kit's driver's, the topic's `external.source_latency` (the sample kit runs no IMU driver, AWF-SEN-006). rlm v0.3.55 takes that key only as a literal on the topic, so a deployment cannot pass it as a launch argument; it stays unwritten until rlm reads it from the launch tree.
- **Inputs:** AWF-LOC-018, GAP-VEH-003
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (imu_corrector_core.cpp callback_imu makes no age check; freshness depends on driver and transport)

### GAP-SEN-003 — imu_corrector hop budget 1 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_imu_corrector/launch/imu_corrector.contract.yaml — paths.correct.max_latency
- **Statement:** The corrector publishes within 1 ms.
- **Reason:** Hop cost of the IMU path into the EKF (GAP-LOC-007); the callback subtracts offsets and transforms one vector.
- **Inputs:** GAP-LOC-007
- **Status:** proposed (confirm with `play_launch measure`)
- **Autoware 2.1.0 meets it:** unknown — measure (callback_imu does offset/scale correction plus a TF lookup; never timed)

### GAP-SEN-004 — the IMU driver must offer reliable QoS
- **Class:** 2 (missing from AWF)
- **Applies to:** sample_sensor_kit_launch/launch/imu.contract.yaml — topics./sensing/imu/tamagawa/imu_raw.qos
- **Statement:** The raw IMU publisher offers reliable reliability.
- **Reason:** imu_corrector requests reliable (AWF-SEN-001); a best-effort driver never connects, and localization loses its yaw rate with no error beyond gyro_odometer's "IMU msg has not been arrived yet" WARN.
- **Inputs:** AWF-SEN-001
- **Status:** adopted
- **Autoware 2.1.0 meets it:** n/a (deployment choice) (the stock sample kit launches no IMU driver; the integrator's driver must offer reliable)

## Class 3 — recommended

### REC-LOC-001 — isolate the EKF timer
- **Class:** 3 (recommended)
- **Applies to:** autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — header (platform file)
- **Statement:** Run the EKF timer on its own RT thread (callback-isolated executor) and keep NDT's 4 OpenMP threads off its CPU.
- **Reason:** GAP-LOC-001's 10 ms holds only if nothing preempts the tick; NDT `num_threads: 4` can saturate a small core count. AWF itself moves ekf_localizer, ndt_scan_matcher and vehicle_velocity_converter to callback isolation (https://github.com/autowarefoundation/autoware_core/issues/968), inactive in the default launch.
- **Status:** proposed
- **Autoware 2.1.0 meets it:** n/a (deployment choice) (the default build uses a SingleThreadedExecutor; callback isolation exists only for the Agnocast build)

### REC-LOC-002 — state the TF rate as predict_frequency
- **Class:** 3 (recommended)
- **Applies to:** autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — pub.tf (comment)
- **Statement:** Treat the TF rate as `predict_frequency` and ignore `tf_rate`.
- **Reason:** The docs name both (autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/localization/index.md:L213 "`predict_frequency` and `tf_rate`"), the code reads `tf_rate` and never uses it (AWF-LOC-009); tuning it changes nothing.
- **Status:** adopted
- **Autoware 2.1.0 meets it:** no — hyper_parameters.cpp L31 still declares node.tf_rate into tf_rate_, which nothing uses; remove the parameter and docs or make it work

### REC-LOC-003 — reject scans older than the EKF window
- **Class:** 3 (recommended)
- **Applies to:** autoware_ndt_scan_matcher/launch/ndt_scan_matcher.contract.yaml — sub.points_raw.max_outage (comment)
- **Statement:** NDT returns early for a scan older than `sensor_points.timeout_sec`.
- **Reason:** The EKF drops such a result anyway (AWF-LOC-004); the code comment already argues for it and keeps `return false` commented out (AWF-LOC-011). Aligning it costs up to 100 ms of CPU under the overload that made it late.
- **Status:** proposed (code change)
- **Autoware 2.1.0 meets it:** no — ndt_scan_matcher_core.cpp L434 still has "// return false;" after the sensor_points delay check; enable the early return

### REC-LOC-004 — publish the EKF measurement ages
- **Class:** 3 (recommended)
- **Applies to:** autoware_ekf_localizer/launch/ekf_localizer.contract.yaml — header
- **Statement:** Publish the age of the last applied pose and twist as a topic (today only diagnostic key values).
- **Reason:** Lets GAP-LOC-005 be enforced by a monitor instead of parsing /diagnostics strings.
- **Status:** proposed (code change)
- **Autoware 2.1.0 meets it:** no — the EKF exposes delay_time and no_update_count only as /diagnostics key values; no age topic exists

### REC-SEN-001 — SensorDataQoS on imu_corrector's raw input
- **Class:** 3 (recommended)
- **Applies to:** autoware_imu_corrector/launch/imu_corrector.contract.yaml — sub.input.qos (comment)
- **Statement:** Subscribe the raw IMU best-effort, as gyro_bias_estimator does on the same topic (AWF-SEN-003).
- **Reason:** Removes the silent incompatibility GAP-SEN-004 guards against; once adopted, GAP-SEN-004 can be withdrawn (a reliable or best-effort driver then both connect).
- **Status:** proposed (code change)
- **Autoware 2.1.0 meets it:** no — imu_corrector_core.cpp L82 subscribes "input" with rclcpp::QoS{1} (reliable); switch to SensorDataQoS

## Upstream defects found

- EKF `tf_rate` is declared and documented but unused: autoware_core@1.10.0:localization/autoware_ekf_localizer/src/utils/hyper_parameters.cpp:L31 "p.tf_rate_ = node->declare_parameter<double>(\"node.tf_rate\");" vs autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/localization/index.md:L213 "`predict_frequency` and `tf_rate`" (REC-LOC-002).
- gyro_odometer's timeout is relative to the newer input, so a common stall raises nothing (AWF-LOC-018); its README describes the relative check, the design docs read it as absolute (worked around by GAP-LOC-004).
- NDT keeps processing scans it knows the EKF will reject (`// return false;`, AWF-LOC-011; REC-LOC-003).
- NDT's map-loader call and every pose-initializer call wait without an overall timeout (AWF-LOC-014, AWF-LOC-026; GAP-LOC-008, GAP-LOC-012).
- imu_corrector (reliable) and gyro_bias_estimator (best effort) subscribe the same raw IMU topic with incompatible-by-default QoS expectations (AWF-SEN-001, AWF-SEN-003; REC-SEN-001).
- The diagnostic graph omits gyro_odometer, pose_instability_detector, IMU and GNSS status (AWF-LOC-028; GAP-LOC-010).
