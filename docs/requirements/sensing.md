# Sensing requirements register (SEN)

This register holds the requirements of the 2.1.0 LiDAR and camera sensing that
`autoware.launch.xml` starts with `sensor_model:=sample_sensor_kit`: the four Velodyne
drivers and their per-LiDAR preprocessing (crop boxes, distortion corrector, ring outlier
filter), the concatenation into `/sensing/lidar/concatenated/pointcloud`, the Velodyne
monitors, and the camera inputs of traffic light recognition. The IMU and GNSS leaves
(imu_corrector, gyro_bias_estimator, gnss_poser, the sample kit's IMU/GNSS scopes) are in
[localization.md](localization.md) under this code (AWF-SEN-001..007, GAP-SEN-001..004,
REC-SEN-001), as are the localization filters downstream of the concatenated cloud
(AWF-LOC-032, GAP-LOC-006); their IDs are not reused here. Citations use the names and
versions of [../sources.md](../sources.md) (`nebula@v1.2.0` and `cuda_blackboard@0.5.0` are
in its table); tagging rules are in [../provenance.md](../provenance.md). Every line
number was re-read at the pinned version.

The sensor kit is deployment-provided ([../deployment.md](../deployment.md)): the contracts
planned for `sample_sensor_kit_launch` are templates. What Autoware needs from any sensor
kit is stated on Autoware's consumers of the kit's outputs: `/sensing/lidar/concatenated/pointcloud`
(obstacle segmentation, centerpoint, the occupancy grid; localization's crop filter is
localization's) and the camera topics read by traffic light recognition. Requirements on
the per-LiDAR chain apply to the sample kit and to every kit that reuses
`autoware_sensing_launch`'s shared launch files.

| node (resolved FQN) | process | trigger |
|---|---|---|
| /sensing/lidar/{top,left,right,rear}/velodyne_ros_wrapper_node | /sensing/lidar/<l>/pointcloud_preprocessor/pointcloud_container (top: component_container_mt; others: component_container) | UDP packets, one cloud per rotation |
| /sensing/lidar/<l>/{crop_box_filter_self,crop_box_filter_mirror,distortion_corrector_node,ring_outlier_filter} | same container, intra-process | cloud arrival |
| /sensing/lidar/concatenate_data | /pointcloud_container (component_container_mt, shared with perception and the localization filters) | cloud arrival, or its collector timer (timeout_sec) |
| /sensing/lidar/<l>/velodyne_monitor | standalone, respawn 5 s | diagnostic updater, HTTP to the sensor |
| /sensing/autoware_vehicle_velocity_converter_node-1 | standalone (vehicle register, AWF-VEH-013) | velocity report arrival |

No camera driver is launched (AWF-SEN-017); `/sensing/camera/camera{6,7}/image_raw/compressed`
and `camera_info` are boundary inputs.

## Class 1 — documented by Autoware

### AWF-SEN-008 — the sample kit's LiDAR set: four Velodynes at 600 rpm, one container each
- **Class:** 1 (AWF)
- **Applies to:** sample_sensor_kit_launch/launch/lidar.contract.yaml (template) — header; autoware_sensor_driver_launch/launch/nebula_velodyne.contract.yaml (template) — nodes.velodyne_ros_wrapper_node.paths.scan.trigger; autoware_sensing_launch/launch/pointcloud_crop_boxes.contract.yaml, pointcloud_preprocessor_cpu.contract.yaml — header
- **Statement:** The sample kit runs a VLS-128 on top (max range 250 m) and VLP-16s left, right (max range 5.0 m) and rear (max range 1.5 m). Each LiDAR has its own component container (the top one multi-threaded, the others single-threaded) holding its driver and its preprocessing chain, connected intra-process. The drivers spin at the launch default `rotation_speed` 600 rpm, one full scan per 100 ms (10 Hz). The documented pipeline per LiDAR is driver, self crop box, mirror crop box, distortion corrector, ring outlier filter, then one concatenation of all LiDARs.
- **Citation:**
  - autoware_launch@0.53.0:sensor_kit/sample_sensor_kit_launch/sample_sensor_kit_launch/launch/lidar.launch.xml:L20 "<arg name=\"use_multithread\" value=\"true\"/>", L23 "velodyne_VLS128.launch.xml", L27 "<arg name=\"max_range\" value=\"250.0\"/>", L50 "<arg name=\"use_multithread\" value=\"false\"/>", L57 "<arg name=\"max_range\" value=\"5.0\"/>", L121 "<arg name=\"max_range\" value=\"1.5\"/>"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_sensor_driver_launch/launch/nebula_velodyne.launch.xml:L17 "<arg name=\"rotation_speed\" default=\"600\" description=\"rotational frequency\"/>"
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/sensing/data-types/point-cloud.md:L19 "Decodes the LiDAR packets and publishes", L24 "Collects the point clouds of all LiDARs by time stamp, compensates the motion between them"
- **Status:** adopted

### AWF-SEN-009 — Velodyne driver output: sensor-data QoS depth 10, stamped with the host receive time
- **Class:** 1 (AWF)
- **Applies to:** autoware_sensor_driver_launch/launch/nebula_velodyne.contract.yaml (template) — nodes.velodyne_ros_wrapper_node.pub.{velodyne_points,velodyne_packets}.qos, pub.velodyne_points.source_latency (60 s / rotation_speed: the cloud is published when its scan completes, one rotation after the stamp), topics.pointcloud_raw_ex; input to GAP-SEN-006, GAP-SEN-007
- **Statement:** The Nebula Velodyne wrapper publishes the cloud (remapped to `pointcloud_raw_ex`) best effort, volatile, keep-last 10, only while it has a subscriber. Its header.stamp is the time of the first packet of the scan, taken on the host from `std::chrono::high_resolution_clock` when the packet is received: the host system clock at receipt, not a sensor (PTP/GPS) time and not the ROS clock. Autoware's documentation expects the header to carry the time of the earliest point, and a full cycle to take 100 ms or less.
- **Citation:**
  - nebula@v1.2.0:src/nebula_velodyne/nebula_velodyne/src/decoder_wrapper.cpp:L64 "auto qos_profile = rmw_qos_profile_sensor_data;", L66 "rclcpp::QoS(rclcpp::QoSInitialization(qos_profile.history, 10), qos_profile);", L203 "nebula_points_pub_->get_subscription_count() > 0 ||", L207-L208 "rclcpp::Time(seconds_to_chrono_nano_seconds(std::get<1>(pointcloud_ts)).count());"
  - nebula@v1.2.0:src/nebula_velodyne/nebula_velodyne/src/velodyne_ros_wrapper.cpp:L255 "const auto now = std::chrono::high_resolution_clock::now();", L260 "msg_ptr->stamp.sec = static_cast<int>(timestamp_ns / 1'000'000'000);"
  - nebula@v1.2.0:src/nebula_velodyne/nebula_velodyne_decoders/src/decoders/vls128_decoder.cpp:L221 "auto block_timestamp = packet_seconds;", L223 "scan_timestamp_ = block_timestamp;"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_sensor_driver_launch/launch/nebula_velodyne.launch.xml:L28 "<remap from=\"velodyne_points\" to=\"pointcloud_raw_ex\"/>"
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/sensing/data-types/point-cloud.md:L220 "The header of the point cloud message is expected to have the time of the earliest point it has.", L238 "A full cycle of a usual point cloud takes 100 ms or less."
- **Status:** adopted

### AWF-SEN-010 — the driver's 100 ms cloud watchdog only logs
- **Class:** 1 (AWF)
- **Applies to:** autoware_sensor_driver_launch/launch/nebula_velodyne.contract.yaml (template) — header; nodes.velodyne_ros_wrapper_node.paths.hw_diagnostics (input to GAP-SEN-010)
- **Statement:** The Velodyne wrapper arms a 100 ms watchdog fed by every decoded cloud; a miss produces a WARN log throttled to 5 s, no diagnostic.
- **Citation:** nebula@v1.2.0:src/nebula_velodyne/nebula_velodyne/src/decoder_wrapper.cpp:L78 "std::make_shared<WatchdogTimer>(*parent_node, 100'000us, [this, parent_node](bool ok) {", L81 "logger_, *parent_node->get_clock(), 5000, \"Missed pointcloud output deadline\");"
- **Status:** adopted

### AWF-SEN-011 — per-LiDAR preprocessing QoS and stamps
- **Class:** 1 (AWF)
- **Applies to:** autoware_sensing_launch/launch/pointcloud_preprocessor_cpu.contract.yaml, autoware_sensing_launch/launch/pointcloud_crop_boxes.contract.yaml — header; nodes.*.{sub,pub}.qos
- **Statement:** The crop box and ring outlier filters use the pointcloud_preprocessor Filter base: input and output SensorDataQoS with keep-last `max_queue_size` (default 5; the sample kit does not set it), output header.stamp copied from the input (AWF-LOC-032 cites the QoS lines). The distortion corrector subscribes and publishes SensorDataQoS (keep-last 5). The ring outlier filter publishes `pointcloud_before_sync` in the sensor frame.
- **Citation:**
  - autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/src/filter.cpp:L77 "max_queue_size_ = static_cast<std::size_t>(this->declare_parameter(\"max_queue_size\", 5));", L228 "output->header.stamp = input->header.stamp;"
  - autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/src/distortion_corrector/distortion_corrector_node.cpp:L57 "\"~/output/pointcloud\", rclcpp::SensorDataQoS(), pub_options);", L73 "\"~/input/pointcloud\", rclcpp::SensorDataQoS(),"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_sensing_launch/launch/pointcloud_preprocessor_cpu.launch.xml:L50 "<param name=\"output_frame\" value=\"$(if $(var output_as_sensor_frame) $(var frame_id))\"/>"
- **Inputs:** AWF-LOC-032
- **Status:** adopted

### AWF-SEN-012 — per-stage processing-time threshold 10 ms, a WARN only
- **Class:** 1 (AWF)
- **Applies to:** autoware_sensing_launch/launch/pointcloud_preprocessor_cpu.contract.yaml, pointcloud_crop_boxes.contract.yaml — header; nodes.*.paths.*.max_latency (input to GAP-SEN-008)
- **Statement:** Each crop box, the distortion corrector and the ring outlier filter compare their callback's processing time with `processing_time_threshold_sec` = 0.01 s and set their diagnostic to WARN above it. They also compute the pipeline latency (now − header.stamp) and report it as a value without judging it.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_sensing_launch/launch/pointcloud_crop_boxes.launch.xml:L23 "<param name=\"processing_time_threshold_sec\" value=\"0.01\"/>"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_sensing_launch/config/distortion_corrector_node.param.yaml:L7 "processing_time_threshold_sec: 0.01"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_sensing_launch/config/ring_outlier_filter_node.param.yaml:L14 "processing_time_threshold_sec: 0.01"
  - autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/include/autoware/pointcloud_preprocessor/diagnostics/latency_diagnostics.hpp:L52 "if (processing_time_ms_ > processing_time_threshold_ms_) {", L54 "diagnostic_msgs::msg::DiagnosticStatus::WARN,"
- **Status:** adopted

### AWF-SEN-013 — distortion correction needs twist and IMU within 100 ms of each point
- **Class:** 1 (AWF)
- **Applies to:** autoware_sensing_launch/launch/pointcloud_preprocessor_cpu.contract.yaml — nodes.distortion_corrector_node.sub.{twist,imu}.{qos,sampled}, paths.correct.reads, topics./sensing/vehicle_velocity_converter/twist_with_covariance; input to GAP-SEN-011
- **Statement:** Twist (`/sensing/vehicle_velocity_converter/twist_with_covariance`) and IMU (`/sensing/imu/imu_data`) are polled once per cloud with the All policy from depth-100 queues and kept for 1 s. A point whose nearest twist or IMU sample is more than 0.1 s away counts as a mismatch and is corrected with the nearest sample anyway; a mismatch fraction above `timestamp_mismatch_fraction_threshold` = 0.01 sets the diagnostic to ERROR. With an empty twist queue the cloud is published uncorrected after a WARN log throttled to 10 s, and the diagnostic stays OK (Findings 3).
- **Citation:**
  - autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/src/distortion_corrector/distortion_corrector_node.cpp:L63 "const uint16_t TWIST_QUEUE_SIZE = 100;", L67 "geometry_msgs::msg::TwistWithCovarianceStamped, autoware_utils::polling_policy::All>::", L100 "twist_sub_->take_data();"
  - autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/src/distortion_corrector/distortion_corrector.cpp:L65 "auto cutoff_time = rclcpp::Time(msg.header.stamp) - rclcpp::Duration::from_seconds(1.0);", L353 "constexpr double time_diff = 0.1;", L367 "if (std::abs(current_point_stamp - twist_stamp) > time_diff) {", L321-L323 "if (twist_queue_.empty()) {" "\"Twist queue is empty.\""
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_sensing_launch/config/distortion_corrector_node.param.yaml:L8 "timestamp_mismatch_fraction_threshold: 0.01"
  - autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/include/autoware/pointcloud_preprocessor/diagnostics/distortion_corrector_diagnostics.hpp:L53 "if (timestamp_mismatch_fraction_ > timestamp_mismatch_fraction_threshold_) {", L55 "diagnostic_msgs::msg::DiagnosticStatus::ERROR,"
- **Status:** adopted

### AWF-SEN-014 — concatenation: inputs, QoS, matching window, 0.2 s collector timeout, output stamp
- **Class:** 1 (AWF)
- **Applies to:** autoware_sensing_launch/launch/pointcloud_concatenation_cpu.contract.yaml — header; nodes.concatenate_data.{sub.*.qos, sub.twist.sampled, pub.*.qos, paths.concatenate.{sync,reads}}
- **Statement:** concatenate_data subscribes the `pointcloud_before_sync` of right, top and left (not rear, Findings 1) and the twist (QoS{100}); the clouds in and the concatenated cloud out are SensorDataQoS keep-last `maximum_queue_size` = 5. With the advanced matching strategy a cloud joins the collector whose reference time (its stamp minus its LiDAR's offset, 0.0 / 0.015 / 0.016 s) lies within the noise window (0.01 s). The first cloud of a collector starts a timer of `timeout_sec` = 0.2 s; the collector concatenates when all inputs are in or when the timer fires. The output is motion-compensated into `base_link` with the twist, refusing twist gaps over 0.1 s, and carries the stamp of the oldest input cloud.
- **Citation:**
  - autoware_launch@0.53.0:sensor_kit/sample_sensor_kit_launch/sample_sensor_kit_launch/config/concatenate_and_time_sync_node.param.yaml:L5 "maximum_queue_size: 5", L6 "timeout_sec: 0.2", L14 "\"/sensing/lidar/right/pointcloud_before_sync\",", L15 "\"/sensing/lidar/top/pointcloud_before_sync\",", L16 "\"/sensing/lidar/left/pointcloud_before_sync\",", L18 "output_frame: base_link", L20 "type: advanced", L21 "lidar_timestamp_offsets: [0.0, 0.015, 0.016]", L22 "lidar_timestamp_noise_window: [0.01, 0.01, 0.01]"
  - autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/src/concatenate_data/concatenate_and_time_sync_node.cpp:L38 "\"output\", rclcpp::SensorDataQoS().keep_last(params_.maximum_queue_size));", L61 "topic, rclcpp::SensorDataQoS().keep_last(params_.maximum_queue_size), callback);"
  - autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/include/autoware/pointcloud_preprocessor/concatenate_data/concatenate_and_time_sync_node.ipp:L87 "\"~/input/twist\", rclcpp::QoS{100},"
  - autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/include/autoware/pointcloud_preprocessor/concatenate_data/cloud_collector.ipp:L82-L83 "// First cloud of a new group: start counting towards the timeout." "timer_->reset();", L93-L94 "if (result.ready_to_concatenate) {" "concatenate_callback();"
  - autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/src/concatenate_data/combine_cloud_handler.cpp:L343 "const builtin_interfaces::msg::Time oldest_stamp = pc_stamps.back();", L319 "concatenate_cloud.header.stamp = oldest_stamp;"
  - autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/src/concatenate_data/combine_cloud_handler_base.cpp:L143-L144 "if (std::fabs(dt) > 0.1) {" "MotionCompensationStatus::kTwistTimeGapTooLarge;"
  - autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/docs/concatenate-data.md:L29 "The collector begins to concatenate the point clouds either when all point clouds defined in"
- **Status:** adopted

### AWF-SEN-015 — concatenation on a missing or late LiDAR: publish without it, diagnose ERROR
- **Class:** 1 (AWF)
- **Applies to:** autoware_sensing_launch/launch/pointcloud_concatenation_cpu.contract.yaml — header (behaviour); input to GAP-SEN-010
- **Statement:** When the timer fires with a LiDAR missing, the cloud is published without it and the node's diagnostic is ERROR ("published but misses some topics"). A concatenated cloud older than the last published one is dropped (ERROR). The diagnostic is published only from the publish path, so if every input stops the node publishes neither a cloud nor a diagnostic. The diagnostic carries the node's fully qualified name; no diagnostic-graph unit reads it (AWF-SEN-016).
- **Citation:**
  - autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/src/concatenate_data/concatenation_diagnostics.cpp:L125-L127 "} else if (topic_miss) {" "level = diagnostic_msgs::msg::DiagnosticStatus::ERROR;" "Concatenated pointcloud is published but misses some topics"
  - autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/include/autoware/pointcloud_preprocessor/concatenate_data/concatenate_and_time_sync_node.ipp:L339 "current_concatenate_cloud_timestamp_ < latest_concatenate_cloud_timestamp_ &&", L347 "drop_previous_but_late_pointcloud = true;  // Otherwise, drop the late pointcloud", L112 "std::make_unique<autoware_utils::DiagnosticsInterface>(this, this->get_fully_qualified_name());", L399 "check_concat_status(diagnostic_info);"
- **Status:** adopted

### AWF-SEN-016 — no sensing diagnostic reaches a mode; a LiDAR outage is seen only through obstacle segmentation at 1.0 s
- **Class:** 1 (AWF)
- **Applies to:** sample_sensor_kit_launch/launch/lidar.contract.yaml (template), autoware_sensing_launch/launch/pointcloud_concatenation_cpu.contract.yaml, autoware_velodyne_monitor/launch/velodyne_monitor.contract.yaml — header; input to GAP-SEN-010
- **Statement:** The graph file has no sensing unit. /autoware/perception links only two topic-rate checks, on `/perception/object_recognition/objects` and `/perception/obstacle_segmentation/pointcloud`; the latter (best effort, warn 5 Hz, error 1 Hz, timeout 1.0 s) is the only route by which a LiDAR outage removes the autonomous mode. The concatenation, distortion-corrector, crop-box, ring-outlier and Velodyne-monitor diagnostics are not linked.
- **Citation:**
  - autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/autoware-main.yaml:L1-L8 "files:" (control, localization, map, perception, planning, system, vehicle; no sensing)
  - autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/perception.yaml:L5 "- { type: link, link: /autoware/perception/topic_rate_check/objects }", L6 "- { type: link, link: /autoware/perception/topic_rate_check/pointcloud }"
  - autoware_launch@0.53.0:autoware_launch/config/system/component_state_monitor/topics.yaml:L45 "topic: /perception/obstacle_segmentation/pointcloud", L47 "best_effort: true", L51 "timeout: 1.0"
- **Inputs:** AWF-SYS-022, AWF-SYS-023, AWF-SYS-024
- **Status:** adopted

### AWF-SEN-017 — the camera inputs of traffic light recognition are boundary topics
- **Class:** 1 (AWF)
- **Applies to:** autoware_perception_launch/launch/traffic_light_detector_fine.contract.yaml and traffic_light_detector_rough.contract.yaml — topics./sensing/camera/<camera>/{image_raw/compressed,camera_info}.external (`{ side: pub, source_latency: $(var camera_source_latency) ms }`, GAP-SEN-012; unset in the sample deployment, which has no camera, so the decompressor reports publish-age-unbounded, rlm v0.3.57); input to GAP-SEN-012
- **Statement:** The sample kit's camera include is commented out, so no camera driver runs. Traffic light recognition reads `/sensing/camera/camera6` and `camera7` (fixed in its launcher): the compressed image (SensorDataQoS, decompressed with the header copied) and `camera_info` (SensorDataQoS, AWF-PER-013), whose stamp every recognition output then carries. The kit's own camera.launch.xml, if enabled, relays into `/sensing/camera/traffic_light/`, which nothing reads (Findings 5).
- **Citation:**
  - autoware_launch@0.53.0:sensor_kit/sample_sensor_kit_launch/sample_sensor_kit_launch/launch/sensing.launch.xml:L15 "<!-- <include file=\"$(find-pkg-share sample_sensor_kit_launch)/launch/camera.launch.xml\">"
  - autoware_launch@0.53.0:sensor_kit/sample_sensor_kit_launch/sample_sensor_kit_launch/launch/camera.launch.xml:L8 "<push-ros-namespace namespace=\"traffic_light\"/>"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_launch/launch/traffic_light_recognition/traffic_light_recognition_fine.launch.xml:L87 "<arg name=\"camera_namespaces\" value=\"[camera6, camera7]\"/>"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_launch/launch/traffic_light_recognition/traffic_light_detector_fine.launch.xml:L29 "<let name=\"camera/image\" value=\"/sensing/camera/$(var camera_namespace)/image_raw\"/>", L30 "<let name=\"camera/camera_info\" value=\"/sensing/camera/$(var camera_namespace)/camera_info\"/>"
  - autoware_universe@0.53.2:sensing/autoware_image_transport_decompressor/src/image_transport_decompressor_node.cpp:L31 "\"~/input/compressed_image\", rclcpp::SensorDataQoS(),"
  - autoware_universe@0.53.2:sensing/autoware_image_transport_decompressor/src/image_transport_decompressor.cpp:L80 "cv_image.header = compressed_image.header;"
- **Status:** adopted

### AWF-SEN-018 — Velodyne monitor: HTTP health checks, 5 s timeout, VLP-16 thresholds
- **Class:** 1 (AWF)
- **Applies to:** autoware_velodyne_monitor/launch/velodyne_monitor.contract.yaml — header; nodes.velodyne_monitor.paths.check.trigger
- **Statement:** One monitor per LiDAR polls the sensor's HTTP interface from its diagnostic updater (connection, temperature, motor rpm) with a 5.0 s request timeout; rpm below 0.70 of the set value is ERROR. The launch default loads the VLP-16 parameter file for every model, the VLS-128 included (Findings 6). The node is respawned after 5 s.
- **Citation:**
  - autoware_universe@0.53.2:system/autoware_velodyne_monitor/launch/velodyne_monitor.launch.xml:L2 "config/VLP-16.param.yaml", L5 "respawn=\"true\" respawn_delay=\"5.0\""
  - autoware_universe@0.53.2:system/autoware_velodyne_monitor/config/VLP-16.param.yaml:L4 "timeout: 5.0", L10 "rpm_ratio_error: 0.70"
  - autoware_universe@0.53.2:system/autoware_velodyne_monitor/src/velodyne_monitor.cpp:L48 "updater_.add(\"velodyne_connection\", this, &VelodyneMonitor::checkConnection);", L50 "updater_.add(\"velodyne_rpm\", this, &VelodyneMonitor::checkMotorRpm);"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_sensor_driver_launch/launch/velodyne_VLS128.launch.xml:L37-L38 "launch/velodyne_monitor.launch.xml\" if=\"$(var launch_driver)\">" "<arg name=\"ip_address\" value=\"$(var sensor_ip)\"/>"
- **Status:** adopted

### AWF-SEN-019 — Autoware's time model: the sensor's stamp, or the receive time when the sensor gives none
- **Class:** 1 (AWF)
- **Applies to:** sample_sensor_kit_launch/launch/lidar.contract.yaml (template) — header; input to GAP-SEN-006, GAP-SEN-007
- **Statement:** The temporal metrics start every chain at the sensor's timestamp (CPA #0) and fall back to the time Autoware receives the data when the sensor gives none (CPA #1).
- **Citation:** autoware-documentation@e4a457b:docs/tutorials/others/defining-temporal-performance-metrics.md:L100 "If the sensors are not configured to output the timestamp, the time when Autoware receives the pointcloud is used instead."
- **Status:** adopted

## Class 2 — missing from AWF

### AWF-SEN-020 — the CARLA sensor kit runs no driver: crop boxes and a relay for its one LiDAR
- **Class:** 1 (AWF)
- **Applies to:** carla_sensor_kit_launch/launch/lidar.contract.yaml — header, nodes.pointcloud_relay; autoware_sensing_launch/launch/pointcloud_crop_boxes.contract.yaml — topics (keyed by the launch arguments)
- **Statement:** carla_sensor_kit_launch starts no LiDAR, camera, IMU or GNSS driver: the CARLA bridge publishes the raw data (AWF-VEH-029). For the one LiDAR the kit includes the shared crop boxes on /sensing/lidar/top/pointcloud_before_sync (no distortion corrector and no outlier filter: the CARLA cloud has no ring information) and a topic_tools relay that republishes the mirror-cropped cloud as /sensing/lidar/concatenated/pointcloud, all in pointcloud_container with intra-process comms; there is no concatenation. The IMU corrector and the gyro bias estimator take the bridge's raw IMU, and the vehicle velocity converter the bridge's velocity status. The rough traffic light recognition's occlusion predictor reads /sensing/lidar/top/pointcloud_raw_ex (its launch default), which no node publishes in CARLA mode: it never has a cloud there and reports no occlusion after its wait (AWF-PER-015); check-carla reports the topic dangling.
- **Citation:**
  - autoware_launch@0.53.0:sensor_kit/carla_sensor_kit_launch/carla_sensor_kit_launch/launch/sensing.launch.xml:L3 "<!-- Launch driver argument is not used since CARLA doesn't need any hardware drivers. -->"
  - autoware_launch@0.53.0:sensor_kit/carla_sensor_kit_launch/carla_sensor_kit_launch/launch/lidar.launch.xml:L2 "<!-- CARLA publishes an undistorted pointcloud without ring information; only the crop boxes apply -->", L13 "<arg name=\"input/pointcloud\" value=\"/sensing/lidar/top/pointcloud_before_sync\"/>", L21-L26 "<composable_node pkg=\"topic_tools\" plugin=\"topic_tools::RelayNode\" name=\"pointcloud_relay\">" ... "<param name=\"output_topic\" value=\"/sensing/lidar/concatenated/pointcloud\"/>"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_launch/launch/traffic_light_recognition/traffic_light_recognition_rough.launch.xml:L12 "<arg name=\"input/pointcloud\" default=\"/sensing/lidar/top/pointcloud_raw_ex\" description=\"pointcloud for the occlusion predictors\"/>"
  - autoware_launch@0.53.0:sensor_kit/carla_sensor_kit_launch/carla_sensor_kit_launch/launch/imu.launch.xml:L8 "<include file=\"$(find-pkg-share autoware_imu_corrector)/launch/imu_corrector.launch.xml\">"
- **Status:** adopted
### GAP-SEN-005 — the concatenated cloud at 10 Hz, at least 9 Hz at every consumer
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_perception_launch/launch/ground_segmentation_rule_based.contract.yaml — nodes.crop_box_filter.sub.input.min_rate; autoware_lidar_centerpoint/launch/lidar_centerpoint.contract.yaml — sub.pointcloud.min_rate; autoware_probabilistic_occupancy_grid_map/launch/pointcloud_based_occupancy_grid_map.contract.yaml — sub.raw_pointcloud.min_rate (placed with the publish ages of GAP-SEN-006); autoware_sensing_launch/launch/pointcloud_crop_boxes.contract.yaml — nodes.crop_box_filter_self.sub.input.{min_rate,max_rate} = 1 / lidar_scan_period (the deployment's launch argument, docs/deployment.md; 10 Hz in the sample), the consistency check of the argument against each LiDAR driver's rotation
- **Statement:** `/sensing/lidar/concatenated/pointcloud` arrives at every Autoware consumer at no less than 9 Hz (nominal 10 Hz). Each LiDAR's cloud has the rate of the deployment's `lidar_scan_period`, exactly.
- **Reason:** No document states the cloud's rate; it follows from the 600 rpm drivers (AWF-SEN-008) and the 10 Hz the temporal metrics observe downstream (AWF-PER-002). Every perception budget is written per 100 ms LiDAR period (GAP-PER-001), the tracker treats a channel silent for 0.3 s as stale (AWF-PER-008), and the planners' cloud and grid outage bounds (GAP-PLN-014: 2 x 100 ms + jitter) assume 10 Hz. 9 Hz tolerates one late collector per second; a lower rate is a degraded sensor, not jitter, and GAP-SEN-010 makes it a fault. Stated on Autoware's consumers because the kit is deployment-provided. The planners, AEB and the tracker cannot read the drivers' rotation_speed (they also run in the planning simulator, which has no driver), so they read the scan period from the deployment's launch argument `lidar_scan_period` (#133; GAP-PER-003, GAP-PLN-014, GAP-CTL-015), and nothing tied that argument to the drivers: a period passed off the rotation would silently shift every bound written over it. The first subscriber of each driver's cloud, the self crop box, therefore states `min_rate` and `max_rate` both as `1 / lidar_scan_period`; the driver's scan timer derives the cloud's rate from its rotation_speed (60 s / rotation_speed, AWF-SEN-008), so where a driver runs a longer period is `rate-hierarchy` (the cloud is faster than the max_rate) and a shorter one `derived-rate-hierarchy` (slower than the min_rate), each naming the LiDAR's pointcloud_raw_ex. No number is added: the two bounds are the argument itself. Where no driver runs (the planning and logging simulators) the topic has no derived rate and nothing is judged.
- **Inputs:** AWF-SEN-008, AWF-SEN-014, AWF-PER-002, AWF-PER-008, GAP-PLN-014
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (no rate is checked on the cloud; the only monitor is on the obstacle-segmentation output, error below 1 Hz, AWF-SEN-016)

### GAP-SEN-006 — the concatenated cloud reaches its consumers within 150 ms of its stamp
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_sensor_driver_launch/launch/nebula_velodyne.contract.yaml (template) — pub.velodyne_points.source_latency (one rotation, AWF-SEN-009); the consumers of the concatenated cloud — autoware_perception_launch/launch/ground_segmentation_rule_based.contract.yaml crop_box_filter.sub.input, autoware_lidar_centerpoint/launch/lidar_centerpoint.contract.yaml sub.pointcloud, autoware_probabilistic_occupancy_grid_map/launch/pointcloud_based_occupancy_grid_map.contract.yaml sub.raw_pointcloud, autoware_localization_launch/launch/util.contract.yaml crop_box_filter_measurement_range.sub.input — max_publish_age = lidar_scan_period + 50 ms + 4 × hop_same_process + hop_same_host (the deployment's arguments, the scan period tied to the drivers' rotation where they run, GAP-SEN-005; 200 ms in the sample; read from the top LiDAR's driver until #137, which made the CARLA kit, with no driver, unresolvable); autoware_sensing_launch/launch/pointcloud_concatenation_cpu.contract.yaml — nodes.concatenate_data.sub.{right,top,left}.max_publish_age = 60 s / rotation_speed + 30 ms + 4 × hop_same_process (each LiDAR's driver; 170 ms in the sample), max_latency = hop_same_host, max_outage = 60 s / rotation_speed + 30 ms − hop_same_host (each LiDAR's driver and the deployment's `$(var hop_same_host)`; 10 and 120 ms in the sample); sample_sensor_kit_launch/launch/lidar.contract.yaml (template) — event_chains.{top,left,right}_scan_to_cloud.max_latency = 50 ms + hop_same_host (60 ms in the sample); autoware_launch/launch/autoware.contract.yaml — let.cloud_age (the consumers' publish age)
- **Statement:** The concatenated cloud is published at most one rotation + 50 ms + the hops it crosses (four same_process hops in each per-LiDAR chain and the same_host hop into the concatenation) after its header.stamp (the first point of the oldest scan, AWF-SEN-014): its publish age (max_publish_age at every consumer), 150 ms + 4 × hop_same_process + hop_same_host, 200 ms at the sample deployment (600 rpm, 10 ms hops). Each per-LiDAR cloud reaches the concatenation published at most one rotation + 30 ms + 4 × hop_same_process (170 ms in the sample) after its stamp.
- **Reason:** The stamp is the scan's first point (AWF-SEN-009), so a cloud is already one rotation (100 ms at the sample's 600 rpm, AWF-SEN-008) old when its driver publishes it: the driver's source_latency, read from its rotation_speed. Arithmetic: rotation + 30 ms per-LiDAR chain (GAP-SEN-008) + 20 ms concatenation (GAP-SEN-009, which holds the 16 ms LiDAR offset wait, AWF-SEN-014) = 150 ms. Until rlm v0.3.55 this was stated as the age at arrival and squeezed into max_outage; it is the publish age (rlm splits the data age into max_publish_age + max_latency + max_outage), and the consumer's hop is its own max_latency. At the concatenation's inputs the outage (120 ms) is now a silence only: one rotation plus 20 ms of the per-LiDAR chain's jitter, no lost scan (GAP-SEN-010 reacts to a missing LiDAR); the value is the former one. It is still written over the 30 ms share alone and does not widen with the four same_process hops, which now add to the publication spread (the open behaviour question of #133, item 4). This segment lies before the start of the end-to-end chain of GAP-E2E-001, which begins at the concatenated cloud's publication; the obstacle is seen at the stamp, so this publish age is driven toward it as well, and GAP-E2E-001 takes it off its bound (let cloud_age, the same expression). It is also the floor of every planner input age derived from the cloud (GAP-PER-003, GAP-PLN-014). The 30 ms and 50 ms are compute shares and hold no transport. Since #131 every bound over them adds the hops it crosses, each read from the deployment (GAP-PLT-004): at the concatenation's inputs the four same_process hops of the per-LiDAR chain (driver to self crop box, to mirror crop box, to the distortion corrector, to the ring outlier filter), 30 ms + 4 × hop_same_process; at the consumers also the same_host hop into the concatenation (it runs in /pointcloud_container, another process), 50 ms + 4 × hop_same_process + hop_same_host. At the sample's unsourced 10 ms these are 170 ms and 200 ms, which the publish-age walk composes exactly, so the former publish-age-exceeds deviations are gone. The {top,left,right}_scan_to_cloud chains charge only the hops that name a link, here the same_host hop into the concatenation (the per-LiDAR subscribers name none), so their bound is 50 ms + hop_same_host, 60 ms in the sample, which the critical path meets exactly. GAP-E2E-001 takes off the whole publish age (let cloud_age: 200 ms in the sample, 150 ms before #131).
- **Inputs:** AWF-SEN-008, AWF-SEN-009, AWF-SEN-014, AWF-SEN-019, GAP-SEN-008, GAP-E2E-001, GAP-PLN-014
- **Checker (play_launch 1de76c7b, rlm v0.3.49):** `{top,left,right}_scan_to_cloud` pass. Before 1de76c7b the route started at the path that publishes the chain's input (velodyne_ros_wrapper_node `scan`, written as a timer) and charged that path's 100 ms period (150 ms, `chain-sampling-feasibility`), though the chain's stimulus is the publication itself and the rotation is already in the stamp; play_launch now charges the stimulus nothing (#86). The scheduling side still counts the period and reports `sched:chain-infeasible` for the three chains (rlm `derive`, tracked upstream as NEWSLabNTU/ros-launch-manifest#18); those three warnings are expected until it is fixed. The 100 ms is not the concatenation: in the nominal case the collector concatenates on the input that completes the set (autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/include/autoware/pointcloud_preprocessor/concatenate_data/cloud_collector.ipp:L93-L94 "if (result.ready_to_concatenate) { concatenate_callback();"), and its timer fires only after timeout_sec (0.2 s) for an incomplete set (L48-L51, reset by the first cloud of a set, L82-L83), a degraded case REC-SEN-002 bounds.
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (the concatenation reports a per-input "Pipeline latency (ms)" diagnostic value and never judges it)

### GAP-SEN-007 — LiDAR and camera stamps: first point / exposure time, in the Autoware time base, within 5 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** sample_sensor_kit_launch/launch/lidar.contract.yaml (template), autoware_sensor_driver_launch/launch/nebula_velodyne.contract.yaml (template) — header; the consumers of GAP-SEN-005 and GAP-SEN-012 — header (time-base requirement)
- **Statement:** Every LiDAR cloud is stamped with the time of its first point and every camera image and camera_info with its exposure time, in the clock the rest of Autoware runs on, with an error of at most 5 ms.
- **Reason:** Autoware relies on these stamps without checking them (AWF-SEN-019): distortion correction pairs points with twist and IMU within 0.1 s (AWF-SEN-013), concatenation matches clouds within a 10 ms noise window (AWF-SEN-014), and the tracker, the occupancy grid and the traffic light detector look up TF at the stamp. A stamp error beyond the noise window splits one scan set into two collectors, each published incomplete after the 0.2 s timeout. 5 ms is half the window and the vehicle-status skew of GAP-VEH-005. The sample driver stamps with the host system clock at packet receipt (AWF-SEN-009): it is in the time base only on a synchronised host, carries the network delay, and ignores simulated time.
- **Inputs:** AWF-SEN-009, AWF-SEN-013, AWF-SEN-014, AWF-SEN-019, GAP-VEH-005, GAP-LOC-009
- **Status:** proposed
- **Autoware 2.1.0 meets it:** partly — the Velodyne driver uses the host receive time from the system clock (in the base on a synchronised host, late by the network delay, wrong under simulated time); the camera driver is n/a (deployment choice)

### GAP-SEN-008 — per-LiDAR preprocessing within 30 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_sensing_launch/launch/pointcloud_preprocessor_cpu.contract.yaml — event_chains.raw_to_before_sync.max_latency, nodes.{distortion_corrector_node.paths.correct,ring_outlier_filter.paths.filter}.max_latency = 10 ms; autoware_sensing_launch/launch/pointcloud_crop_boxes.contract.yaml — nodes.{crop_box_filter_self,crop_box_filter_mirror}.paths.filter.max_latency = 5 ms
- **Statement:** From the driver's publication of `pointcloud_raw_ex` to `pointcloud_before_sync`: at most 30 ms; each crop box at most 5 ms, the distortion corrector and the ring outlier filter at most 10 ms each.
- **Reason:** Autoware sets 10 ms per stage, as a WARN only (AWF-SEN-012); four stages at 10 ms are 40 ms. The budgets are compute only: the four same_process hops between the driver and the last stage are added from the deployment wherever a bound spans them (GAP-SEN-006: 30 ms + 4 × hop_same_process at the concatenation's inputs, #131). The crop boxes are single linear passes, budgeted at half of Autoware's threshold, which gives 30 ms. The chain runs intra-process in one container per LiDAR (AWF-SEN-008), so a stage over its budget delays every later stage of that LiDAR and, through the concatenation's wait, the whole cloud (GAP-SEN-006).
- **Inputs:** AWF-SEN-008, AWF-SEN-012, GAP-SEN-006
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (each stage publishes debug/processing_time_ms; its 10 ms threshold is a WARN reaching no unit)

### GAP-SEN-009 — concatenation within 20 ms of its last input
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_sensing_launch/launch/pointcloud_concatenation_cpu.contract.yaml — nodes.concatenate_data.paths.concatenate.max_latency; deviations (sync-budget)
- **Statement:** The concatenation (motion compensation, transform to base_link, merge, publish) completes within 20 ms of the arrival that completes its collector.
- **Reason:** It is a share of GAP-SEN-006 and runs in `/pointcloud_container` beside perception and the localization filters (AWF-PER-003); without a bound its run time and its interference with them are unknown to the scheduler. 20 ms covers the 4 ms of GAP-SEN-006 plus the 16 ms offset wait it overlaps with (the collector cannot run before its last LiDAR).
- **Inputs:** AWF-SEN-014, AWF-PER-003, GAP-SEN-006
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure

### GAP-SEN-010 — a missing LiDAR is a graph fault within 300 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_sensing_launch/launch/pointcloud_concatenation_cpu.contract.yaml — nodes.concatenate_data.sub.{right,top,left}.fault_reaction (within = 3 rotations, read from each LiDAR's driver `rotation_speed`; 300 ms in the sample); sample_sensor_kit_launch/launch/lidar.contract.yaml (template) — header; autoware_launch/config/system/diagnostics/perception.yaml (deployment overlay) — a unit linking the concatenation diagnostic and a silence monitor of the concatenated cloud into /autoware/perception
- **Statement:** When any configured LiDAR is absent from the concatenated cloud, or the concatenated cloud itself is silent, for 3 LiDAR periods (300 ms), a diagnostic ERROR reaches a unit of /autoware/perception, so the autonomous mode becomes unavailable and the MRM handler acts.
- **Reason:** The concatenation diagnoses a missing LiDAR as ERROR (AWF-SEN-015), but no unit reads it and a total stop silences it; the driver's watchdog only logs (AWF-SEN-010); the only route to a mode is the obstacle-segmentation topic monitor with a 1.0 s timeout (AWF-SEN-016), 1.2 s FDTI (GAP-SYS-006). Losing the top VLS-128 alone is never detected: the 5 m VLP-16s (AWF-SEN-008) keep the cloud and every monitored topic alive while perception is blind beyond 5 m. 300 ms is the tracker's own staleness horizon for a channel (AWF-PER-008) and about the planners' input outage bounds (GAP-PLN-014: 295 ms cloud, 345 ms grid).
- **Inputs:** AWF-SEN-008, AWF-SEN-010, AWF-SEN-015, AWF-SEN-016, AWF-PER-008, GAP-SYS-006, GAP-PLN-014
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — link the concatenation diagnostic and a 0.3 s monitor of the concatenated cloud into the graph (deployment graph and parameter change), and have the concatenation report a missing input from a timer even when nothing arrives (code change)

### GAP-SEN-011 — distortion correction runs on fresh motion data or reports a fault
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_sensing_launch/launch/pointcloud_preprocessor_cpu.contract.yaml — nodes.distortion_corrector_node.sub.{twist,imu}.{max_outage = 100 ms − hop_same_host, fault_reaction: { reaction: correct, within: lidar_scan_period + 10 ms }} (the cloud callback that drains the queues is the reaction, rlm v0.3.61, #123: the next cloud's release plus its 10 ms budget, GAP-SEN-008); pointcloud_concatenation_cpu.contract.yaml — nodes.concatenate_data.sub.twist.max_outage = 100 ms − hop_same_host (the deployment's `$(var hop_same_host)`, GAP-PLT-004; 90 ms in the sample)
- **Statement:** At each cloud the twist and IMU samples used are within 100 ms of every point (Autoware's own association window); an empty or older queue is a diagnostic ERROR, not a silent pass-through of the uncorrected cloud.
- **Reason:** A point is up to 100 ms younger than its cloud's stamp; uncorrected it is displaced by speed × 0.1 s (0.42 m at Autoware's sample 4.17 m/s, AWF-SYS-037) and by yaw rate × range, which shifts obstacles and degrades NDT matching. Autoware counts mismatches only while a queue exists and reports OK when no twist ever arrived (AWF-SEN-013, Findings 3). The producers' ages are bounded by GAP-VEH-003 (twist) and GAP-SEN-002 (IMU).
- **Inputs:** AWF-SEN-013, AWF-SEN-014, AWF-SYS-037, GAP-VEH-003, GAP-SEN-002
- **Status:** proposed
- **Autoware 2.1.0 meets it:** partly — a mismatch above 1 % is ERROR, but an empty twist queue passes the cloud uncorrected with an OK diagnostic, and no diagnostic reaches a unit

### GAP-SEN-012 — traffic light camera inputs: at least 8 Hz, identical image and camera_info stamps
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_perception_launch/launch/traffic_light_detector_fine.contract.yaml and traffic_light_detector_rough.contract.yaml — nodes.traffic_light_image_decompressor.sub.compressed_image.max_publish_age = 50 ms; topics./sensing/camera/<camera>/{image_raw/compressed,camera_info}.external.source_latency = the deployment's launch argument `camera_source_latency` (ms, no default; rlm v0.3.56, #133; unset in the sample deployment, publish-age-unbounded at the decompressors, rlm v0.3.57); planned: compressed_image.{min_rate,max_outage}, autoware_traffic_light_map_based_detector/launch/traffic_light_map_based_detector.contract.yaml — sub.camera_info.min_rate
- **Statement:** Each traffic light camera delivers the compressed image and camera_info at no less than 8 Hz (nominal 10 Hz), each pair with the same header.stamp, each published at most 50 ms after exposure (the publish age at the decompressor).
- **Reason:** Recognition runs once per camera_info (AWF-PER-013) and joins the camera_info-stamped ROIs with the image by exact time (AWF-PER-014, AWF-PER-016): an image whose stamp differs from its camera_info is never classified, and the chain produces nothing without an error. Autoware documents 10 Hz for the recognition (APER-001, AWF-PER-002); 8 Hz tolerates one lost frame in five. 50 ms is the camera's share from exposure to arrival; the recognition chains start at the compressed image's arrival (GAP-PER-010, GAP-PER-012, GAP-PER-013 since #139), so this share is not in them and the two together bound a signal's age from exposure. Since rlm v0.3.55 the 50 ms are the publish age (max_publish_age), which ends at publication, before the hop to the decompressor. The camera is outside the tree (AWF-SEN-017), so its exposure-to-publication time is the topic's `external.source_latency`, a fact of the deployment's camera; since rlm v0.3.56 that key reads the launch tree (#133), so it is the deployment's launch argument `camera_source_latency` (ms, no default; docs/deployment.md), and the walk judges the 50 ms against it. A deployment with traffic-light cameras passes their exposure-to-publication time. The sample deployment runs no camera (AWF-SEN-017), so it has no such time to give and leaves the argument unset: since rlm v0.3.57 an unset configuration in `external.source_latency` makes the value unknown rather than an error, and the walk reports `publish-age-unbounded` at each decompressor, naming `camera_source_latency`. Until v0.3.57 the sample passed the 50 ms allotment itself, with no source, which only restated the requirement as the fact.
- **Inputs:** AWF-SEN-017, AWF-PER-002, AWF-PER-013, AWF-PER-014, AWF-PER-016, GAP-PER-010
- **Status:** proposed (max_publish_age placed with rlm v0.3.55, the camera's source latency with v0.3.56, unset in the sample since v0.3.57)
- **Autoware 2.1.0 meets it:** n/a (deployment choice) (the sample kit launches no camera driver)

## Class 3 — recommended

### REC-SEN-002 — shorten the concatenation timeout to the LiDAR spread
- **Class:** 3 (recommended)
- **Applies to:** sample_sensor_kit_launch/launch/lidar.contract.yaml (template), autoware_sensing_launch/launch/pointcloud_concatenation_cpu.contract.yaml — header, deviations (sync-budget); the kit's concatenate_and_time_sync_node.param.yaml `timeout_sec`
- **Statement:** Set `timeout_sec` to the largest LiDAR offset plus the noise window plus the per-LiDAR chain's jitter, about 50 ms for the sample kit (0.016 + 0.01 + ~0.02 s), instead of 0.2 s.
- **Reason:** With one LiDAR missing every collector waits the full timeout (AWF-SEN-014; Autoware's own example uses 0.12 s, concatenate-data.md L113): at 0.2 s every concatenated cloud is 200 ms late, which alone breaks GAP-SEN-006 and consumes most of GAP-E2E-002, and the next scan set arrives while the previous collector still waits. A short timeout keeps a degraded sensor set on time; GAP-SEN-010 makes the degradation visible.
- **Inputs:** AWF-SEN-014, GAP-SEN-006, GAP-SEN-010, GAP-E2E-002
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — a parameter change in the kit

### REC-SEN-003 — feed the Velodyne monitor and a blockage diagnostic into the graph
- **Class:** 3 (recommended)
- **Applies to:** autoware_velodyne_monitor/launch/velodyne_monitor.contract.yaml — header; autoware_launch/config/system/diagnostics/perception.yaml (deployment overlay)
- **Statement:** Link each monitor's velodyne_connection and velodyne_rpm diagnostics (with the model's own parameter file) and a blockage diagnostic per LiDAR into /autoware/perception.
- **Reason:** A stopped motor or a blocked window yields clouds that are on time but empty in a sector, which no rate or age requirement can see. The monitor exists (AWF-SEN-018) and a blockage node ships with the preprocessor but the default pipeline does not launch it (point-cloud.md L33); neither reaches a mode (AWF-SEN-016). Recommended rather than required: the HTTP check has a 5 s timeout and gives no detection-time bound.
- **Inputs:** AWF-SEN-016, AWF-SEN-018
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — graph and launch change

### REC-SEN-004 — depth 1 on the per-LiDAR chain and the concatenation inputs
- **Class:** 3 (recommended)
- **Applies to:** autoware_sensing_launch/launch/pointcloud_preprocessor_cpu.contract.yaml, pointcloud_crop_boxes.contract.yaml, pointcloud_concatenation_cpu.contract.yaml — sub.*.qos.depth
- **Statement:** Use keep-last 1 (Filter `max_queue_size` 1, concatenation `maximum_queue_size` 1) instead of 5.
- **Reason:** With depth 5 (AWF-SEN-011, AWF-SEN-014) a stage that falls behind processes up to five old scans back to back, so a transient overrun becomes up to 500 ms of stale output instead of one dropped scan; a dropped scan is visible to GAP-SEN-005 and GAP-SEN-010, a backlog is not.
- **Inputs:** AWF-SEN-011, AWF-SEN-014
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — parameter change (the distortion corrector's SensorDataQoS is hard-coded: a code change)

## Findings

Autoware 2.1.0 defects found while extracting this register, with the evidence lines, for
filing as C-finding issues.

1. (#61) **The rear LiDAR is launched and preprocessed but never concatenated.** The sample kit starts a
   fourth Velodyne with its own container and full preprocessing chain
   (autoware_launch@0.53.0:sensor_kit/sample_sensor_kit_launch/sample_sensor_kit_launch/launch/lidar.launch.xml:L108 "<push-ros-namespace namespace=\"rear\"/>"),
   but the concatenation lists only right, top and left
   (autoware_launch@0.53.0:sensor_kit/sample_sensor_kit_launch/sample_sensor_kit_launch/config/concatenate_and_time_sync_node.param.yaml:L13 "input_topics: [").
   The rear chain costs CPU, its output reaches nothing, and its loss is invisible. Either add
   it to the concatenation (with a fourth offset) or do not launch it, and document which.
2. (#62) **The Velodyne driver stamps clouds with the host's receive time from a non-ROS clock.**
   nebula@v1.2.0:src/nebula_velodyne/nebula_velodyne/src/velodyne_ros_wrapper.cpp:L255 "const auto now = std::chrono::high_resolution_clock::now();"
   becomes the scan stamp
   (nebula@v1.2.0:src/nebula_velodyne/nebula_velodyne_decoders/src/decoders/vls128_decoder.cpp:L221 "auto block_timestamp = packet_seconds;").
   The stamp includes the network and socket delay, cannot use the sensor's PTP/GPS time, and
   ignores `use_sim_time`, while the documentation expects the time of the earliest point
   (autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/sensing/data-types/point-cloud.md:L220 "expected to have the time of the earliest point")
   and the time model prefers the sensor's own stamp (AWF-SEN-019). Consequence: GAP-SEN-007.
3. (#63) **Distortion correction reports OK while it does nothing.** With an empty twist queue the
   cloud is published uncorrected after a throttled WARN, before the mismatch count is
   computed, so the diagnostic reports success:
   autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/src/distortion_corrector/distortion_corrector.cpp:L321 "if (twist_queue_.empty()) {", L324 "return;";
   autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/src/distortion_corrector/distortion_corrector_node.cpp:L181 "message = \"Distortion correction successful\";".
   A queue holding only old twists is used with its last sample
   (distortion_corrector.cpp L146 "it_twist = it_twist == std::end(twist_queue_) ? std::end(twist_queue_) - 1 : it_twist;"),
   counted only as a mismatch. Consequence: GAP-SEN-011.
4. (#64) **A missing LiDAR is diagnosed but reaches no mode, and a total stop is not diagnosed at all.**
   autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/src/concatenate_data/concatenation_diagnostics.cpp:L127 "Concatenated pointcloud is published but misses some topics"
   is published only from the publish path
   (autoware_universe@0.53.2:sensing/autoware_pointcloud_preprocessor/include/autoware/pointcloud_preprocessor/concatenate_data/concatenate_and_time_sync_node.ipp:L399 "check_concat_status(diagnostic_info);")
   and no graph unit reads it
   (autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/perception.yaml:L5-L6 "topic_rate_check/objects" "topic_rate_check/pointcloud").
   Losing the only long-range LiDAR keeps every monitored topic alive. Consequence: GAP-SEN-010.
5. (#65) **The sample kit's camera path does not connect to traffic light recognition.** The camera
   include is commented out
   (autoware_launch@0.53.0:sensor_kit/sample_sensor_kit_launch/sample_sensor_kit_launch/launch/sensing.launch.xml:L15 "<!-- <include file=\"$(find-pkg-share sample_sensor_kit_launch)/launch/camera.launch.xml\">"),
   and if enabled it relays into `/sensing/camera/traffic_light/`
   (autoware_launch@0.53.0:sensor_kit/sample_sensor_kit_launch/sample_sensor_kit_launch/launch/camera.launch.xml:L8 "<push-ros-namespace namespace=\"traffic_light\"/>"),
   while recognition reads `/sensing/camera/camera6` and `camera7`
   (autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_launch/launch/traffic_light_recognition/traffic_light_recognition_fine.launch.xml:L87 "<arg name=\"camera_namespaces\" value=\"[camera6, camera7]\"/>").
   In the default real-vehicle tree no traffic signal is ever published, and the traffic-signal
   topic monitor is not linked into the graph (perception.md Findings 4), so the autonomous mode
   stays available. Consequence: GAP-SEN-012, GAP-PER-011.
6. (#66) **The VLS-128 is monitored with the VLP-16's thresholds.** velodyne_VLS128.launch.xml passes
   no parameter file
   (autoware_launch@0.53.0:autoware_universe_launch/autoware_sensor_driver_launch/launch/velodyne_VLS128.launch.xml:L38 "<arg name=\"ip_address\" value=\"$(var sensor_ip)\"/>", the only argument)
   and the monitor's default is
   autoware_universe@0.53.2:system/autoware_velodyne_monitor/launch/velodyne_monitor.launch.xml:L2 "config/VLP-16.param.yaml",
   although a VLS-128 file with other limits ships beside it
   (autoware_universe@0.53.2:system/autoware_velodyne_monitor/config/VLS-128.param.yaml:L5 "temp_cold_warn: -15.0").
7. (#67) **The driver's cloud deadline is a log line.** The 100 ms watchdog exists but only logs
   (nebula@v1.2.0:src/nebula_velodyne/nebula_velodyne/src/decoder_wrapper.cpp:L81 "Missed pointcloud output deadline"),
   so a stalled LiDAR is seen only downstream. Consequence: GAP-SEN-010.
