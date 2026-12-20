# Perception requirements register (PER)

This register holds the requirements of the 2.1.0 perception that `autoware.launch.xml`
starts through `component_perception.launch.xml` and `component_traffic_light.launch.xml`
with their defaults: LiDAR-only object recognition (`lidar_detection_model:=centerpoint`,
rule-based clustering in parallel, no object validator), rule-based ground segmentation,
the pointcloud-based occupancy grid, and fine traffic light recognition on `camera6` and
`camera7`; `e2e_simulator.launch.xml` runs rough recognition on the one camera
`traffic_light` instead (AWF-PER-021, GAP-PER-012). The sensor side up to `/sensing/lidar/concatenated/pointcloud` is in
[sensing.md](sensing.md). Citations use the names and versions of [../sources.md](../sources.md);
tagging rules are in [../provenance.md](../provenance.md). Every line number was re-read at
the pinned version. Class-2 and class-3 numbers are ours with their arithmetic;
`proposed` means a HARA or a measurement (`play_launch measure`) on the target must
confirm them. Speeds are never requirement values here ([../odd.md](../odd.md)); where an
example needs one it uses Autoware's sample `max_vel` 4.17 m/s (AWF-SYS-037).

| node (resolved FQN) | process | trigger |
|---|---|---|
| /perception/obstacle_segmentation/{crop_box_filter,common_ground_filter} | /pointcloud_container (component_container_mt) | cloud arrival |
| /perception/occupancy_grid_map/occupancy_grid_map_node | /pointcloud_container | obstacle and raw clouds with equal stamps |
| /perception/object_recognition/detection/centerpoint/lidar_centerpoint | /pointcloud_container | cloud arrival (cuda_blackboard) |
| /perception/object_recognition/detection/{voxel_grid_downsample_filter,voxel_based_compare_map_filter} | /pointcloud_container | cloud arrival; map update timer 100 ms |
| /perception/object_recognition/detection/clustering/euclidean_cluster | /pointcloud_container | cloud arrival |
| /perception/object_recognition/detection/clustering/detected_object_feature_remover | standalone | objects arrival |
| /perception/object_recognition/detection/object_lanelet_filter | standalone | objects arrival |
| /perception/object_recognition/tracking/multi_object_tracker | standalone | target-channel arrival (update); 100 Hz check timer (publish, 10 Hz) |
| /perception/object_recognition/prediction/map_based_prediction | standalone | tracked objects arrival |
| /perception/traffic_light_recognition/camera{6,7}/{traffic_light_image_decompressor,detection/traffic_light_fine_detector,classification/car_traffic_light_classifier,classification/pedestrian_traffic_light_classifier,traffic_light_roi_visualizer} | /perception/traffic_light_recognition/camera{6,7}/traffic_light_node_container (component_container_mt) | image / ROI arrival |
| /perception/traffic_light_recognition/camera{6,7}/{detection/traffic_light_map_based_detector,classification/traffic_light_occlusion_predictor,traffic_light_camera_info_relay} | standalone | camera_info arrival; signal arrival |
| /perception/traffic_light_recognition/{traffic_light_multi_camera_fusion,traffic_light_arbiter,crosswalk_traffic_light_estimator} | standalone | input arrival |

The object path is: concatenated cloud → (centerpoint) and (crop box → ground filter →
voxel downsample → compare map → euclidean cluster → feature remover → lanelet filter) →
multi_object_tracker → map_based_prediction → `/perception/object_recognition/objects`.
The traffic light path is: camera_info → map-based detector → (with the image) fine
detector → car and pedestrian classifiers → occlusion predictor → multi-camera fusion →
arbiter → crosswalk estimator → `/perception/traffic_light_recognition/traffic_signals`.
`/autoware_perception_analytics_publisher_node-1` (informational) and the ROI visualizers
are not on either path.

## Class 1 — documented by Autoware

### AWF-PER-001 — perception output interfaces: depth 1, reliable, volatile
- **Class:** 1 (AWF)
- **Applies to:** autoware_map_based_prediction/launch/map_based_prediction.contract.yaml, autoware_crosswalk_traffic_light_estimator/launch/crosswalk_traffic_light_estimator.contract.yaml, autoware_multi_object_tracker/launch/multi_object_tracker.contract.yaml, autoware_probabilistic_occupancy_grid_map/launch/pointcloud_based_occupancy_grid_map.contract.yaml — pub.*.qos
- **Statement:** `/perception/object_recognition/objects` (PredictedObjects), `/perception/traffic_light_recognition/traffic_signals` (TrafficLightGroupArray) and `/perception/object_recognition/tracking/objects` are specified depth 1, reliable, volatile. The documented outputs also include the obstacle pointcloud and the occupancy grid; the grid has no spec and is published depth 1 (reliable, volatile). The interface page states no rate and no stamp semantics for any output.
- **Citation:**
  - autoware_core@1.10.0:common/autoware_component_interface_specs/include/autoware/component_interface_specs/perception.hpp:L33 "static constexpr char name[] = \"/perception/object_recognition/objects\";", L34 "static constexpr size_t depth = 1;", L35 "static constexpr auto reliability = RMW_QOS_POLICY_RELIABILITY_RELIABLE;", L36 "static constexpr auto durability = RMW_QOS_POLICY_DURABILITY_VOLATILE;", L42 "static constexpr char name[] = \"/perception/traffic_light_recognition/traffic_signals\";", L51 "static constexpr char name[] = \"/perception/object_recognition/tracking/objects\";"
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/perception.md:L53 "/perception/obstacle_segmentation/pointcloud", L54 "/perception/occupancy_grid_map/map"
  - autoware_universe@0.53.2:perception/autoware_probabilistic_occupancy_grid_map/src/pointcloud_based_occupancy_grid_map/pointcloud_based_occupancy_grid_map_node.cpp:L76 "occupancy_grid_map_pub_ = create_publisher<OccupancyGrid>(\"~/output/occupancy_grid_map\", 1);"
- **Status:** adopted

### AWF-PER-002 — documented perception rates 10 Hz; every perception response time N/A
- **Class:** 1 (AWF)
- **Applies to:** autoware_launch/launch/component_perception.contract.yaml, autoware_launch/launch/component_traffic_light.contract.yaml — header; input to GAP-PER-001, GAP-PER-008, GAP-PER-009, GAP-PER-010
- **Statement:** Autoware observed (reference values, not requirements, AWF-E2E-001): prediction to planning 10 Hz (AWOV-001), detection to tracking 10 Hz (AWOV-005, in AWF-E2E-002), traffic light recognition 10 Hz (APER-001), occupancy grid and obstacle segmentation to planning 10 Hz (OSEG-001, OSEG-003). Every response time is N/A: tracking output to planning (AWOV-003), sensing and detection (AWOV-004), camera to planning for traffic lights (APER-002), LiDAR to planning via the grid or the obstacle cloud (OSEG-002, OSEG-004).
- **Citation:** autoware-documentation@e4a457b:docs/tutorials/others/defining-temporal-performance-metrics.md:L84 "Update rate of result from Prediction to Planning.", L86 "Response time from Tracking output of Tracking to its data consumption in Planning.", L87 "Duration to process pointcloud data in Sensing and Detection.", L117 "Update rate of Traffic Light Recognition.", L118 "Response time from camera input to consumption of the result in Planning.", L155 "Update rate of Occupancy grid map received by Planning", L156 "Response time to consume Occupancy grid map after LiDARs output sensing data.", L157 "Update rate of obstacle segmentation received by Planning", L158 "Response time to consume Obstacle segmentation after LiDARs output sensing data."
- **Inputs:** AWF-E2E-001, AWF-E2E-002
- **Status:** adopted

### AWF-PER-003 — perception processes: the LiDAR stages share /pointcloud_container
- **Class:** 1 (AWF)
- **Applies to:** autoware_launch/launch/component_perception.contract.yaml — header (process model), and the header of every perception contract; input to GAP-PER-002
- **Statement:** Obstacle segmentation, the occupancy grid, centerpoint, the map filter and euclidean clustering are composable nodes loaded into the one multi-threaded `/pointcloud_container`, which also holds the sensing concatenation and localization's NDT input filters. Tracker, prediction, feature remover, lanelet filter and the traffic light map-based detector, occlusion predictor, fusion, arbiter and crosswalk estimator are standalone processes; each traffic light camera has its own multi-threaded container for decompression, detection and classification.
- **Citation:**
  - autoware_launch@0.53.0:autoware_launch/launch/pointcloud_container.launch.py:L47 "pointcloud_container = ComposableNodeContainer("
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_launch/launch/obstacle_segmentation/ground_segmentation_rule_based.launch.xml:L20 "exec=\"crop_box_filter_node\" name=\"crop_box_filter\" target=\"$(var target_container)\"", L32 "exec=\"scan_ground_filter_node\" name=\"common_ground_filter\" target=\"$(var target_container)\""
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_launch/launch/object_recognition/detection/detector/lidar_dnn_detector.launch.xml:L46 "<arg name=\"use_pointcloud_container\" value=\"true\"/>"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_launch/launch/object_recognition/detection/detector/lidar_rule_detector.launch.xml:L28 "<arg name=\"use_pointcloud_container\" value=\"true\"/>"
  - autoware_universe@0.53.2:perception/autoware_multi_object_tracker/launch/multi_object_tracker.launch.xml:L39 "<node pkg=\"autoware_multi_object_tracker\" exec=\"multi_object_tracker_node\""
  - autoware_universe@0.53.2:perception/autoware_map_based_prediction/launch/map_based_prediction.launch.xml:L12 "<node pkg=\"autoware_map_based_prediction\" exec=\"map_based_prediction\""
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_launch/launch/traffic_light_recognition/traffic_light_detector_fine.launch.xml:L52 "<node_container pkg=\"rclcpp_components\" exec=\"component_container_mt\" name=\"traffic_light_node_container\""
- **Status:** adopted

### AWF-PER-004 — obstacle segmentation: crop box and scan ground filter, sensor-data QoS, stamp kept
- **Class:** 1 (AWF)
- **Applies to:** autoware_perception_launch/launch/ground_segmentation_rule_based.contract.yaml — nodes.{crop_box_filter,common_ground_filter}
- **Statement:** Both stages run on the pointcloud_preprocessor Filter base (input and output SensorDataQoS, keep-last 5, stamp copied, AWF-SEN-011). The range crop box warns above 10 ms of processing; the ground filter has no diagnostic. `/perception/obstacle_segmentation/pointcloud` therefore carries the concatenated cloud's stamp (the first point of the oldest scan, AWF-SEN-014).
- **Citation:**
  - autoware_universe@0.53.2:perception/autoware_ground_segmentation/src/scan_ground_filter/node.cpp:L40 ": autoware::pointcloud_preprocessor::AgnocastFilter(\"ScanGroundFilter\", options)"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/obstacle_segmentation/ground_segmentation/crop_box_filter.param.yaml:L8 "processing_time_threshold_sec: 0.01"
- **Inputs:** AWF-SEN-011, AWF-SEN-014, AWF-LOC-032
- **Status:** adopted

### AWF-PER-005 — occupancy grid: exact-stamp pair of obstacle and raw clouds, 50 ms processing tolerance
- **Class:** 1 (AWF)
- **Applies to:** autoware_probabilistic_occupancy_grid_map/launch/pointcloud_based_occupancy_grid_map.contract.yaml — nodes.occupancy_grid_map_node.{sub,pub,paths.update} (`sync: { policy: exact }`: the pair is matched by equal stamps, not by a window spanning the period; since rlm v0.3.61, #124, sync-feasibility judges it by the common source, so the former deviation is gone)
- **Statement:** The node subscribes the obstacle cloud and the raw concatenated cloud with SensorDataQoS keep-last 1 and computes a grid only when the two last messages have equal stamps; the grid carries the raw cloud's stamp. A missing TF at that stamp skips the cycle with a WARN log. Processing above `processing_time_tolerance_ms` = 50 ms is WARN, above it continuously for 1000 ms ERROR.
- **Citation:**
  - autoware_universe@0.53.2:perception/autoware_probabilistic_occupancy_grid_map/src/pointcloud_based_occupancy_grid_map/pointcloud_based_occupancy_grid_map_node.cpp:L70 "\"~/input/obstacle_pointcloud\", rclcpp::SensorDataQoS{}.keep_last(1),", L73 "\"~/input/raw_pointcloud\", rclcpp::SensorDataQoS{}.keep_last(1),", L160 "if (obstacle_pointcloud_.header.stamp == raw_pointcloud_.header.stamp) {", L265 "robot_pose = utils::getPose(raw_pointcloud_.header.stamp, tf2_, base_link_frame_, map_frame_);", L271-L272 "RCLCPP_WARN_STREAM(get_logger(), ex.what());" "return;", L200 "level = diagnostic_msgs::msg::DiagnosticStatus::ERROR;"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/occupancy_grid_map/pointcloud_based_occupancy_grid_map.param.yaml:L51 "processing_time_tolerance_ms: 50.0 # [ms]", L52 "processing_time_consecutive_excess_tolerance_ms: 1000.0 # [ms]"
- **Status:** adopted

### AWF-PER-006 — centerpoint: sensor-data input via cuda_blackboard, output depth 1 with the cloud's stamp, 200 ms diagnostic
- **Class:** 1 (AWF)
- **Applies to:** autoware_lidar_centerpoint/launch/lidar_centerpoint.contract.yaml — nodes.lidar_centerpoint.{sub,pub,paths.diagnose}
- **Statement:** The cloud is received through cuda_blackboard, whose ROS fallback subscription is SensorDataQoS (keep-last 5); objects are published QoS{1} with the input header. A failed inference returns without output or diagnostic. A 100 ms diagnostic timer reports WARN when the last processing time exceeded `max_allowed_processing_time_ms` = 200 ms and ERROR when that state lasted more than `max_acceptable_consecutive_delay_ms` = 1000 ms; it judges the last recorded processing time, not whether inference still runs.
- **Citation:**
  - autoware_universe@0.53.2:perception/autoware_lidar_centerpoint/src/node.cpp:L215 "std::make_unique<cuda_blackboard::CudaBlackboardSubscriber<cuda_blackboard::CudaPointCloud2>>(", L219 "\"~/output/objects\", rclcpp::QoS{1});", L268-L269 "if (!is_success) {" "return;", L290 "output_msg.header = input_pointcloud_msg->header;", L334 "if (last_processing_time_ms_ > max_allowed_processing_time_ms_) {", L366 "diag_level = diagnostic_msgs::msg::DiagnosticStatus::ERROR;"
  - cuda_blackboard@0.5.0:src/cuda_blackboard_subscriber.cpp:L64 "topic_name, rclcpp::SensorDataQoS(),"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/object_recognition/detection/lidar_model/centerpoint_common.param.yaml:L27 "max_allowed_processing_time_ms: 200.0", L30 "max_acceptable_consecutive_delay_ms: 1000.0", L32 "validation_callback_interval_ms: 100.0"
- **Status:** adopted

### AWF-PER-007 — clustering branch: map filter, euclidean cluster, feature remover, lanelet filter
- **Class:** 1 (AWF)
- **Applies to:** autoware_perception_launch/launch/pointcloud_map_filter.contract.yaml, autoware_euclidean_cluster/launch/voxel_grid_based_euclidean_cluster.contract.yaml, autoware_detected_object_feature_remover/launch/detected_object_feature_remover.contract.yaml, autoware_detected_object_validation/launch/object_lanelet_filter.contract.yaml
- **Statement:** The voxel downsample filter (Filter base) feeds the voxel-based compare-map filter, which loads the map around the ego pose from a 100 ms timer through the differential map service and, in its constructor, waits for that service without a limit. euclidean_cluster subscribes SensorDataQoS keep-last 1, publishes QoS{1} and publishes an empty result for an empty cloud. The feature remover and the lanelet filter are QoS{1} in and out and keep the input header; the lanelet filter publishes nothing until the vector map arrives (ERROR log).
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/object_recognition/detection/pointcloud_filter/voxel_based_compare_map_filter.param.yaml:L17 "use_dynamic_map_loading: true", L19 "timer_interval_ms: 100"
  - autoware_universe@0.53.2:perception/autoware_compare_map_segmentation/lib/voxel_grid_map_loader.cpp:L396 "while (!map_update_client_->wait_for_service(std::chrono::seconds(1)) && rclcpp::ok()) {", L403 "map_update_timer_ = rclcpp::create_timer("
  - autoware_universe@0.53.2:perception/autoware_euclidean_cluster/src/voxel_grid_based_euclidean_cluster_node.cpp:L45 "\"input\", rclcpp::SensorDataQoS().keep_last(1),", L49 "tier4_perception_msgs::msg::DetectedObjectsWithFeature, \"output\", rclcpp::QoS{1});", L64 "if (input_msg->data.empty() || input_msg->width == 0 || input_msg->height == 0) {"
  - autoware_universe@0.53.2:perception/autoware_detected_object_feature_remover/src/detected_object_feature_remover_node.cpp:L27 "pub_ = this->create_publisher<DetectedObjects>(\"~/output\", rclcpp::QoS(1));", L29 "\"~/input\", rclcpp::QoS{1},"
  - autoware_universe@0.53.2:perception/autoware_detected_object_validation/src/lanelet_filter/lanelet_filter_base.cpp:L109 "\"input/object\", rclcpp::QoS{1},", L111 "object_pub_ = this->create_publisher<ObjsMsgType>(\"output/object\", rclcpp::QoS{1});", L346 "output_object_msg->header = input_msg->header;", L348-L350 "if (!lanelet_map_ptr_) {" "No vector map received."
- **Status:** adopted

### AWF-PER-008 — tracker inputs: one depth-1 channel per detector, processed on the slowest fresh channel
- **Class:** 1 (AWF)
- **Applies to:** autoware_multi_object_tracker/launch/multi_object_tracker.contract.yaml — nodes.multi_object_tracker.sub.{detection01,detection03}.qos
- **Statement:** Each enabled channel (detection01 = centerpoint, detection03 = clustering) is subscribed QoS{1}. A measurement is buffered; the batch is processed when the target channel arrives, the target being the fresh channel with the largest mean latency, re-chosen by a timer at `publish_rate`. A channel is fresh while its last message is at most min(mean interval, 0.2 s) + 0.2 s old, 0.3 s at 10 Hz; when the target goes stale the tracker fails over to a fresh channel. Staleness only steers this choice: it raises no diagnostic.
- **Citation:**
  - autoware_universe@0.53.2:perception/autoware_multi_object_tracker/src/multi_object_tracker_node.cpp:L260 "input_channel_topic, rclcpp::QoS{1},", L287 "const auto channel_optimizer_timer_period = rclcpp::Rate(params_.publish_rate).period();"
  - autoware_universe@0.53.2:perception/autoware_multi_object_tracker/src/multi_object_tracker_core.cpp:L200 "result.should_process = (channel_index == state.input_manager->getTargetChannelIdx());"
  - autoware_universe@0.53.2:perception/autoware_multi_object_tracker/src/processor/input_manager.cpp:L364 "constexpr double freshness_margin = 0.2;  // [s]", L366 "const double freshness_timeout = std::min(expected_interval, freshness_margin) + freshness_margin;", L399 "// the current target stream is stale, fail over to the fresh candidate immediately"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_launch/launch/object_recognition/object_recognition_lidar.launch.xml:L154 "<let name=\"input/detection01/channel\" value=\"lidar_$(var lidar_detection_model_type)\"/>", L162 "<let name=\"input/detection03/channel\" value=\"lidar_clustering\"/>"
- **Status:** adopted

### AWF-PER-009 — the tracker publishes every ~100 ms with or without input, stamped with the publish time
- **Class:** 1 (AWF)
- **Applies to:** autoware_multi_object_tracker/launch/multi_object_tracker.contract.yaml — nodes.multi_object_tracker.sub.*.sampled, paths.publish; input to GAP-PER-004, GAP-PER-005, GAP-PER-006; the reason no max_publish_age is stated on the objects' consumers (GAP-PLN-005, REC-PLN-006): the stamp is the publish time, so the age at publication says nothing of the measurement
- **Statement:** On its 100 Hz check timer (AWF-E2E-003) the tracker publishes when at least 0.85 publish periods have passed and a measurement was processed since the last publication, and in any case after 1.05 periods: it keeps publishing at about 10 Hz when no detection arrives. With `delay_compensation: full` the tracked objects are predicted to, and stamped with, the publish time; map_based_prediction copies that header (AWF-PER-012). The stamp of `/perception/object_recognition/objects` is therefore the tracker's publish time, not the sensor time.
- **Citation:** autoware_universe@0.53.2:perception/autoware_multi_object_tracker/src/multi_object_tracker_core.cpp:L112 "static constexpr double minimum_publish_interval_ratio = 0.85;", L113 "static constexpr double maximum_publish_interval_ratio = 1.05;", L124 "bool should_publish = state.last_publish_time < state.last_updated_time;", L129 "should_publish = should_publish || elapsed_time > maximum_publish_interval;", L310-L311 "case DelayReference::FULL:" "result.object_time = current_time;"
- **Inputs:** AWF-E2E-003
- **Status:** adopted

### AWF-PER-010 — tracks expire 1.0 s after their last update, measured against the newest measurement time
- **Class:** 1 (AWF)
- **Applies to:** autoware_multi_object_tracker/launch/multi_object_tracker.contract.yaml — header; input to GAP-PER-007
- **Statement:** At each publication the tracker prunes tracks whose last update is more than 1.0 s (or whose existence probability is below 0.015) before `last_tracker_time`, the stamp of the newest processed measurement. That time does not advance while no measurement arrives (Findings 1).
- **Citation:**
  - autoware_universe@0.53.2:perception/autoware_multi_object_tracker/lib/tracker/trackers/tracker_base.cpp:L532 "constexpr double EXPIRED_TIME_THRESHOLD = 1.0;  // [sec]", L538 "constexpr double EXPIRED_PROBABILITY_THRESHOLD = 0.015;"
  - autoware_universe@0.53.2:perception/autoware_multi_object_tracker/src/multi_object_tracker_core.cpp:L316 "state.processor->prune(last_tracker_time);", L272 "state.last_tracker_time = objects_with_associations.back().getTimestamp();"
- **Status:** adopted

### AWF-PER-011 — tracker timing diagnostic: 0.5 s warn, ERROR after 1.0 s, OK with no tracks
- **Class:** 1 (AWF)
- **Applies to:** autoware_multi_object_tracker/launch/multi_object_tracker.contract.yaml — header; input to GAP-PER-005, REC-PER-001
- **Statement:** "Tracker Timing Diagnostics" runs at 10 Hz and is force-updated at every publication. It reports the detection delay (WARN at 0.5 s, ERROR at 1.0 s) and the extrapolation time, publish time minus the newest measurement stamp (WARN above 0.5 s, ERROR once that has lasted 1.0 s). With no tracked object it is OK whatever the timing.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/object_recognition/tracking/multi_object_tracker/multi_object_tracker_node.param.yaml:L61 "diagnostics_warn_delay: 0.5      # [sec]", L62 "diagnostics_error_delay: 1.0     # [sec]", L63 "diagnostics_warn_extrapolation: 0.5      # [sec]", L64 "diagnostics_error_extrapolation: 1.0      # [sec]"
  - autoware_universe@0.53.2:perception/autoware_multi_object_tracker/src/debugger/debugger.cpp:L100 "diagnostic_updater_->add(\"Tracker Timing Diagnostics\", this, &TrackerDebugger::checkAllTiming);", L101 "diagnostic_updater_->setPeriod(0.1);", L158 "if (consecutive_warning_duration_s > debug_settings_.diagnostics_error_extrapolation) {", L177-L179 "if (no_published_trackers) {" "[OK] No objects currently being tracked"
  - autoware_universe@0.53.2:perception/autoware_multi_object_tracker/src/multi_object_tracker_core.cpp:L341 "const double dt = (object_time - state.last_tracker_time).seconds();"
- **Status:** adopted

### AWF-PER-012 — map_based_prediction: per tracked-objects message, header copied, nothing without the map
- **Class:** 1 (AWF)
- **Applies to:** autoware_map_based_prediction/launch/map_based_prediction.contract.yaml — nodes.map_based_prediction.{sub,pub,paths.predict}
- **Statement:** Prediction runs once per tracked-objects message (depth 1) and publishes `/perception/object_recognition/objects` (QoS{1}) with the input header in frame map. Traffic signals are polled (QoS{1}); the vector map is transient_local. Until the map has arrived it publishes nothing, without a log. Processing above `processing_time_tolerance` = 0.5 s is WARN, above it continuously for 1.0 s ERROR.
- **Citation:**
  - autoware_universe@0.53.2:perception/autoware_map_based_prediction/src/map_based_prediction_node.cpp:L215 "this->create_publisher<PredictedObjects>(\"~/output/objects\", rclcpp::QoS{1}));", L260 "\"~/input/objects\", 1,", L266 "\"/vector_map\", rclcpp::QoS{1}.transient_local(),"
  - autoware_universe@0.53.2:perception/autoware_map_based_prediction/lib/map_based_prediction_node/callbacks.cpp:L77 "node, \"/traffic_signals\", rclcpp::QoS{1});", L118 "if (!state_.lanelet_map_ptr) return;", L138 "output.header = in_objects->header;"
  - autoware_universe@0.53.2:perception/autoware_map_based_prediction/lib/map_based_prediction_node/diagnostics.cpp:L62 "diagnostic_msgs::msg::DiagnosticStatus::WARN, oss.str());", L87 "diagnostic_msgs::msg::DiagnosticStatus::ERROR, oss.str());"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/object_recognition/prediction/map_based_prediction.param.yaml:L80 "processing_time_tolerance: 0.5 #[s]", L81 "processing_time_consecutive_excess_tolerance: 1.0 #[s]"
- **Status:** adopted

### AWF-PER-013 — traffic light map-based detector: runs per camera_info, waits up to 0.2 s for TF
- **Class:** 1 (AWF)
- **Applies to:** autoware_traffic_light_map_based_detector/launch/traffic_light_map_based_detector.contract.yaml — nodes.traffic_light_map_based_detector.{sub,pub,paths.detect}
- **Statement:** Each camera_info (SensorDataQoS) triggers a projection of the route's traffic lights; the callback blocks up to 0.2 s for the map-to-camera TF at the camera stamp, and skips with a throttled WARN if it is not there. The rough and expected ROIs (depth 1) carry the camera_info header. The pose search window is `min_timestamp_offset` −0.3 s to `max_timestamp_offset` 0.0 s around the stamp.
- **Citation:**
  - autoware_universe@0.53.2:perception/autoware_traffic_light_map_based_detector/src/traffic_light_map_based_detector_node.cpp:L48 "\"~/input/camera_info\", rclcpp::SensorDataQoS(),", L78 "rclcpp::Duration::from_seconds(0.2), &error_msg)) {", L87 "roi_pub_->publish(result.rough_rois);"
  - autoware_universe@0.53.2:perception/autoware_traffic_light_map_based_detector/src/traffic_light_map_based_detector.cpp:L242 "result.rough_rois.header = camera_info.header;"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/traffic_light_recognition/traffic_light_map_based_detector/base_traffic_light_map_based_detector.param.yaml:L22 "min_timestamp_offset: -0.3", L23 "max_timestamp_offset: 0.0"
- **Status:** adopted

### AWF-PER-014 — fine detector and classifiers: exact-time join of image and ROIs, queue 10
- **Class:** 1 (AWF)
- **Applies to:** autoware_perception_launch/launch/traffic_light_detector_fine.contract.yaml — nodes.{traffic_light_image_decompressor,traffic_light_fine_detector,car_traffic_light_classifier,pedestrian_traffic_light_classifier}
- **Statement:** The fine detector joins the image (sensor-data QoS), the rough and the expected ROIs (QoS 1) by exact time in a queue of 10 (`approximate_sync: false`) and subscribes lazily from a 100 ms timer while its output has a subscriber. Each classifier joins the image and the fine ROIs the same way and publishes QoS{1}.
- **Citation:**
  - autoware_universe@0.53.2:perception/autoware_traffic_light_fine_detector/src/traffic_light_fine_detector_node.cpp:L78 "this, get_clock(), 100ms, std::bind(&TrafficLightFineDetectorNode::connectCb, this));", L90 "sync_.reset(new Sync(SyncPolicy(10), image_sub_, rough_roi_sub_, expect_roi_sub_));", L108 "image_sub_.subscribe(this, \"~/input/image\", \"raw\", rmw_qos_profile_sensor_data);"
  - autoware_universe@0.53.2:perception/autoware_traffic_light_classifier/src/traffic_light_classifier_node.cpp:L60 "sync_.reset(new Sync(SyncPolicy(10), image_sub_, roi_sub_));", L66 "\"~/output/traffic_signals\", rclcpp::QoS{1});"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/traffic_light_recognition/traffic_light_fine_detector/traffic_light_fine_detector.param.yaml:L19 "approximate_sync: false"
- **Status:** adopted

### AWF-PER-015 — occlusion predictor: waits up to 50 ms for a cloud within 0.5 s of the image
- **Class:** 1 (AWF)
- **Applies to:** autoware_traffic_light_occlusion_predictor/launch/traffic_light_occlusion_predictor.contract.yaml — nodes.traffic_light_occlusion_predictor
- **Statement:** Per traffic light type, the classifier result is joined (sensor-data QoS) with the ROIs, the camera_info and the top LiDAR's raw cloud `/sensing/lidar/top/pointcloud_raw_ex`; the node waits at most `max_wait_t` = 0.05 s for a cloud within `max_image_cloud_delay` = 0.5 s of the image and otherwise reports no occlusion. It publishes once both the car and the pedestrian results are in, with the signal header.
- **Citation:**
  - autoware_universe@0.53.2:perception/autoware_traffic_light_occlusion_predictor/src/node.cpp:L83 "const std::vector<rclcpp::QoS> qos(topics.size(), rclcpp::SensorDataQoS());", L185 "if (std::all_of(subscribed_.begin(), subscribed_.end(), [](bool v) { return v; })) {", L187 "pub_msg->header = in_signal_msg->header;"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/traffic_light_recognition/traffic_light_occlusion_predictor/traffic_light_occlusion_predictor.param.yaml:L22 "max_image_cloud_delay: 0.5", L23 "max_wait_t: 0.05"
- **Status:** adopted

### AWF-PER-016 — multi-camera fusion: exact-time per camera, 0.12 s lifespan, camera stamp out
- **Class:** 1 (AWF)
- **Applies to:** autoware_traffic_light_multi_camera_fusion/launch/traffic_light_multi_camera_fusion.contract.yaml — nodes.traffic_light_multi_camera_fusion; autoware_launch/launch/component_traffic_light.contract.yaml — header
- **Statement:** For each camera, camera_info (sensor-data QoS), ROIs and signals (QoS 1) are joined by exact time (queue 10). Each joined set is fused with the other cameras' records no older than `message_lifespan` = 0.12 s relative to the newest record, and the result is published (QoS{1}) with that camera_info's stamp. The node is event-driven: it publishes nothing when no camera delivers.
- **Citation:**
  - autoware_universe@0.53.2:perception/autoware_traffic_light_multi_camera_fusion/src/traffic_light_multi_camera_fusion_node.cpp:L55 "this, cam_info_topic, rclcpp::SensorDataQoS().get_rmw_qos_profile()));", L58 "ExactSyncPolicy(10), *(cam_info_subs_.back()), *(roi_subs_.back()),", L76 "signal_pub_ = create_publisher<NewSignalArrayType>(\"~/output/traffic_signals\", rclcpp::QoS{1});"
  - autoware_universe@0.53.2:perception/autoware_traffic_light_multi_camera_fusion/src/traffic_light_multi_camera_fusion.cpp:L218 "msg_out.stamp = cam_info.header.stamp;", L236 "rclcpp::Duration::from_seconds(message_lifespan)) {"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/traffic_light_recognition/traffic_light_multi_camera_fusion/traffic_light_multi_camera_fusion.param.yaml:L16 "message_lifespan: 0.12 # {OVERRIDE}"
- **Status:** adopted

### AWF-PER-017 — arbiter: per input, trigger stamp kept, perception tolerance 1.0 s, external 5.0 s
- **Class:** 1 (AWF)
- **Applies to:** autoware_traffic_light_arbiter/launch/traffic_light_arbiter.contract.yaml — nodes.traffic_light_arbiter
- **Statement:** Each perception or external signal message (QoS 1) triggers an arbitration published QoS 1 with the trigger's stamp. Perception signals lagging the newest external signals by more than `perception_time_tolerance` = 1.0 s are replaced by an empty set; external signals are dropped beyond 5.0 s.
- **Citation:**
  - autoware_universe@0.53.2:perception/autoware_traffic_light_arbiter/src/traffic_light_arbiter_node.cpp:L56 "\"~/sub/perception_traffic_signals\", rclcpp::QoS(1),", L63 "pub_ = create_publisher<TrafficSignalArray>(\"~/pub/traffic_signals\", rclcpp::QoS(1));", L107 "result.output->stamp = stamp;"
  - autoware_universe@0.53.2:perception/autoware_traffic_light_arbiter/src/traffic_light_arbiter.cpp:L85 "(external.max_stamp - perception_stamp).seconds() > perception_time_tolerance;"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/traffic_light_recognition/traffic_light_arbiter/traffic_light_arbiter.param.yaml:L16 "external_delay_tolerance: 5.0", L18 "perception_time_tolerance: 1.0"
- **Status:** adopted

### AWF-PER-018 — crosswalk estimator: per input, holds a detected colour 2.0 s
- **Class:** 1 (AWF)
- **Applies to:** autoware_crosswalk_traffic_light_estimator/launch/crosswalk_traffic_light_estimator.contract.yaml — nodes.crosswalk_traffic_light_estimator
- **Statement:** The estimator publishes `/perception/traffic_light_recognition/traffic_signals` (QoS{1}) once per arbitrated message (QoS{1}), nothing before the map arrives, and keeps reporting a light's last detected colour for `last_detect_color_hold_time` = 2.0 s after it is lost.
- **Citation:**
  - autoware_universe@0.53.2:perception/autoware_crosswalk_traffic_light_estimator/src/node.cpp:L44 "\"~/input/classified/traffic_signals\", rclcpp::QoS{1},", L48 "this->create_publisher<TrafficSignalArray>(\"~/output/traffic_signals\", rclcpp::QoS{1});", L69 "if (!estimator_.is_map_loaded()) {", L84 "pub_traffic_light_array_->publish(std::move(output_ptr));"
  - autoware_universe@0.53.2:perception/autoware_crosswalk_traffic_light_estimator/src/crosswalk_traffic_light_estimator.cpp:L405 "if (time_from_last_detected > config_.last_detect_color_hold_time) {"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/traffic_light_recognition/crosswalk_traffic_light_estimator/crosswalk_traffic_light_estimator.param.yaml:L32 "last_detect_color_hold_time: 2.0"
- **Status:** adopted

### AWF-PER-019 — perception's route into the graph: two topic monitors at 1.0 s
- **Class:** 1 (AWF)
- **Applies to:** autoware_launch/launch/component_perception.contract.yaml, autoware_crosswalk_traffic_light_estimator/launch/crosswalk_traffic_light_estimator.contract.yaml, autoware_probabilistic_occupancy_grid_map/launch/pointcloud_based_occupancy_grid_map.contract.yaml — header; input to GAP-PER-005, GAP-PER-006, GAP-PER-011
- **Statement:** /autoware/perception, which the autonomous and comfortable-stop modes require (AWF-SYS-022), is the AND of two topic-rate checks: `/perception/object_recognition/objects` and `/perception/obstacle_segmentation/pointcloud` (warn 5 Hz, error 1 Hz, timeout 1.0 s, AWF-SYS-024). A monitor of `/perception/traffic_light_recognition/traffic_signals` with the same thresholds runs but no unit links it. No perception node's own diagnostic is linked.
- **Citation:**
  - autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/perception.yaml:L3 "type: and", L5 "- { type: link, link: /autoware/perception/topic_rate_check/objects }", L6 "- { type: link, link: /autoware/perception/topic_rate_check/pointcloud }"
  - autoware_launch@0.53.0:autoware_launch/config/system/component_state_monitor/topics.yaml:L58 "topic: /perception/object_recognition/objects", L71 "topic: /perception/traffic_light_recognition/traffic_signals", L77 "timeout: 1.0"
- **Inputs:** AWF-SYS-022, AWF-SYS-024
- **Status:** adopted

### AWF-PER-020 — the tracker creates no subscription for a channel left 'none'
- **Class:** 1 (AWF)
- **Applies to:** autoware_multi_object_tracker/launch/multi_object_tracker.contract.yaml — sub.detection03, topics (comment); autoware_launch/launch/perception_simulation.contract.yaml — deviations (endpoint-unwired)
- **Statement:** A detection channel whose `input/detectionNN/channel` is empty or `none` (the launch default) is disabled, and the node creates no subscription for it. The vehicle tree feeds detection01 (centerpoint) and detection03 (clustering); the planning simulator feeds only detection01 (the dummy detections), so there the node has no detection03 subscription.
- **Citation:**
  - autoware_universe@0.53.2:perception/autoware_multi_object_tracker/src/multi_object_tracker_node.cpp:L91-L92 "if (input_channel.empty() || input_channel == \"none\") {" "input_channel_config.is_enabled = false;", L248-L250 "if (!input_channel.is_enabled) {" "continue;"
  - autoware_universe@0.53.2:perception/autoware_multi_object_tracker/launch/multi_object_tracker.launch.xml:L23 "<arg name=\"input/detection03/channel\" default=\"none\"/>"
  - autoware_launch@0.53.0:autoware_launch/launch/planning_simulator/perception_simulation.launch.xml:L94-L96 "<include file=\"$(find-pkg-share autoware_multi_object_tracker)/launch/multi_object_tracker.launch.xml\">" ... "<arg name=\"input/detection01/channel\" value=\"detected_objects\"/>"
- **Status:** adopted (the unwired endpoint is kept as a deviation in the planning simulator: the grammar has no condition on an endpoint)


### AWF-PER-021 — rough traffic light recognition: map-based ROIs straight to the classifiers, one camera
- **Class:** 1 (AWF)
- **Applies to:** autoware_perception_launch/launch/traffic_light_detector_rough.contract.yaml — header, deviations (expected ROIs unread); autoware_launch/launch/component_traffic_light.contract.yaml, autoware_traffic_light_map_based_detector/launch/traffic_light_map_based_detector.contract.yaml — header; input to GAP-PER-012
- **Statement:** `e2e_simulator.launch.xml` sets `traffic_light_recognition/use_high_accuracy_detection` false, so `component_traffic_light.launch.xml` launches `traffic_light_recognition_rough.launch.xml` instead of the fine path: one camera, namespace `traffic_light`, whose map-based detector publishes its ROIs to `/perception/traffic_light_recognition/traffic_light/detection/rois`, read directly by the car and pedestrian classifiers (exact-time join with the image, AWF-PER-014), the ROI visualizer and the occlusion predictor; the fusion runs with `camera_namespaces` `[traffic_light]`. No fine detector is launched, so the detector's expected ROIs, which it always publishes, have no subscriber.
- **Citation:**
  - autoware_launch@0.53.0:autoware_launch/launch/e2e_simulator.launch.xml:L84 "<arg name=\"traffic_light_recognition/use_high_accuracy_detection\" value=\"false\"/>"
  - autoware_launch@0.53.0:autoware_launch/launch/components/component_traffic_light.launch.xml:L97 "<group unless=\"$(var traffic_light_recognition/use_high_accuracy_detection)\">"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_launch/launch/traffic_light_recognition/traffic_light_recognition_rough.launch.xml:L30 "<arg name=\"camera_namespace\" value=\"traffic_light\"/>", L55 "<arg name=\"camera_namespaces\" value=\"[traffic_light]\"/>"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_launch/launch/traffic_light_recognition/traffic_light_detector_rough.launch.xml:L28 "<let name=\"camera/rois\" value=\"/perception/traffic_light_recognition/$(var camera_namespace)/detection/rois\"/>", L43 "<arg name=\"expect/rois\" value=\"expect/rois\"/>", L44 "<arg name=\"output/rois\" value=\"$(var camera/rois)\"/>", L58 "<remap from=\"~/input/rois\" to=\"$(var camera/rois)\"/>", L76 "<param name=\"use_high_accuracy_detection\" value=\"false\"/>"
  - autoware_universe@0.53.2:perception/autoware_traffic_light_map_based_detector/src/traffic_light_map_based_detector_node.cpp:L57-L58 "expect_roi_pub_ =" "this->create_publisher<tier4_perception_msgs::msg::TrafficLightRoiArray>(\"~/expect/rois\", 1);", L88 "expect_roi_pub_->publish(result.expect_rois);"
- **Status:** adopted

### AWF-PER-022 — whole-image traffic light recognition: YOLOX on the whole image, a selector, a category merger
- **Class:** 1 (AWF)
- **Applies to:** autoware_perception_launch/launch/traffic_light_detector_whole_image.contract.yaml — header, QoS of the whole-image detector, selector and category merger, the selector's and merger's `sync`; autoware_perception_launch/launch/traffic_light_recognition_whole_image.contract.yaml — header, deviations (fusion endpoints of the unlisted camera); autoware_launch/launch/component_traffic_light.contract.yaml — header; input to GAP-PER-013
- **Statement:** With `traffic_light_recognition/use_high_accuracy_detection` true and `traffic_light_recognition/high_accuracy_detection_type` `whole_image_detection` (default `fine_detection`; no entry file of autoware_launch 2.1.0 passes it, so only a launch argument selects it), `component_traffic_light.launch.xml` launches `traffic_light_recognition_whole_image.launch.xml`: the whole-image detector once per camera (camera6, camera7) and the fusion with `camera_namespaces` `[camera6, camera7]`; no occlusion predictor. Per camera, one multi-threaded container holds the decompressor, a YOLOX node over the whole image (lazily subscribed from a 100 ms timer while its output has a subscriber; output header = the image header), the traffic light selector (ApproximateTime join, queue 10, of the detections, the map-based detector's rough and expected ROIs and camera_info; output header = the detections' header), the car and pedestrian classifiers (exact-time join, AWF-PER-014), the category merger (ApproximateTime join of the two classifiers' signals; output header = the car signals' header) and the ROI visualizer. The map-based detector is a separate process, as on the other paths. No ApproximateTime join sets a maximum interval.
- **Citation:**
  - autoware_launch@0.53.0:autoware_launch/launch/components/component_traffic_light.launch.xml:L15 "description=\"select high accuracy detector type for traffic light recognition: fine_detection or whole_image_detection\"", L78-L79 "<group if=\"$(eval &quot;'$(var traffic_light_recognition/high_accuracy_detection_type)'=='whole_image_detection'&quot;)\">" "<include file=\"$(find-pkg-share autoware_perception_launch)/launch/traffic_light_recognition/traffic_light_recognition_whole_image.launch.xml\">"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_launch/launch/traffic_light_recognition/traffic_light_recognition_whole_image.launch.xml:L32 "<arg name=\"camera_namespace\" value=\"camera6\"/>", L52 "<arg name=\"camera_namespace\" value=\"camera7\"/>", L72 "<arg name=\"camera_namespaces\" value=\"[camera6, camera7]\"/>"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_launch/launch/traffic_light_recognition/traffic_light_detector_whole_image.launch.xml:L52 "<node_container pkg=\"rclcpp_components\" exec=\"component_container_mt\" name=\"traffic_light_node_container\" namespace=\"\" output=\"both\">", L61-L62 "<remap from=\"~/in/image\" to=\"$(var camera/image)\"/>" "<remap from=\"~/out/objects\" to=\"traffic_light_whole_image_detector/rois\"/>", L70-L74 (selector inputs: detections, rough/rois, expect/rois, camera_info; output the camera's detection/rois), L101-L104 (category merger: car/ and pedestrian/traffic_signals to the camera's classification/traffic_signals)
  - autoware_universe@0.53.2:perception/autoware_tensorrt_yolox/src/tensorrt_yolox_node.cpp:L83 "rclcpp::create_timer(this, get_clock(), 100ms, std::bind(&TrtYoloXNode::onConnect, this));", L85-L86 "objects_pub_ = this->create_publisher<tier4_perception_msgs::msg::DetectedObjectsWithFeature>(" "\"~/out/objects\", 1);", L107-L109 "image_sub_ = image_transport::create_subscription(" "this, \"~/in/image\", std::bind(&TrtYoloXNode::onImage, this, _1), \"raw\"," "rmw_qos_profile_sensor_data);"
  - autoware_universe@0.53.2:perception/autoware_tensorrt_yolox/src/tensorrt_yolox_detector.cpp:L163 "out_objects.header = image_msg.header;"
  - autoware_universe@0.53.2:perception/autoware_traffic_light_selector/src/traffic_light_selector_node.cpp:L24-L28 "detected_rois_sub_(this, \"input/detected_rois\", rclcpp::QoS{1}.get_rmw_qos_profile())," ... "camera_info_sub_(this, \"input/camera_info\", rclcpp::SensorDataQoS().get_rmw_qos_profile())," "sync_(SyncPolicy(10), detected_rois_sub_, rough_rois_sub_, expected_rois_sub_, camera_info_sub_)", L46 "create_publisher<TrafficLightRoiArray>(\"output/traffic_rois\", rclcpp::QoS{1});"
  - autoware_universe@0.53.2:perception/autoware_traffic_light_selector/src/traffic_light_selector_node.hpp:L50-L53 "typedef message_filters::sync_policies::ApproximateTime<" ... "SyncPolicy;"
  - autoware_universe@0.53.2:perception/autoware_traffic_light_selector/src/traffic_light_selector.cpp:L109 "output.header = detected_traffic_light_msg.header;"
  - autoware_universe@0.53.2:perception/autoware_traffic_light_category_merger/src/traffic_light_category_merger_node.cpp:L25-L27 "car_signal_sub_(this, \"input/car_signals\", rclcpp::QoS{1}.get_rmw_qos_profile())," "pedestrian_signal_sub_(this, \"input/pedestrian_signals\", rclcpp::QoS{1}.get_rmw_qos_profile())," "sync_(SyncPolicy(10), car_signal_sub_, pedestrian_signal_sub_)", L34 "create_publisher<TrafficLightArray>(\"output/traffic_signals\", rclcpp::QoS{1});"
  - autoware_universe@0.53.2:perception/autoware_traffic_light_category_merger/src/traffic_light_category_merger_node.hpp:L44 "typedef message_filters::sync_policies::ApproximateTime<TrafficLightArray, TrafficLightArray>"
  - autoware_universe@0.53.2:perception/autoware_traffic_light_category_merger/src/traffic_light_category_merger.cpp:L24 "output.header = car_signals.header;"
- **Status:** adopted

## Class 2 — missing from AWF

### GAP-PER-001 — the 250 ms of GAP-E2E-002, allocated: 100 + 20 + 100 + 25 + 5
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/component_perception.contract.yaml — event_chains.cloud_to_tracked.max_latency = 225 ms, cloud_to_objects.max_latency = 250 ms (its per-branch chains are GAP-PER-002's); the node budgets of GAP-PER-002 and GAP-PER-004
- **Statement:** From the arrival of a concatenated cloud to the publication of `/perception/object_recognition/objects` that reflects it: detection on both branches 100 ms (GAP-PER-002), tracker update 20 ms, wait for and run the tracker publication 100 ms, prediction 25 ms (GAP-PER-004), all transports 5 ms; total 250 ms.
- **Reason:** GAP-E2E-002 gives perception 250 ms and Autoware states no response time inside it (AWF-PER-002). The tracker updates only when the slowest fresh channel arrives (AWF-PER-008), so the detection share is the slower branch, bounded by one LiDAR period so that neither branch falls behind its 10 Hz input. The publication wait is up to one publish period by design (AWF-E2E-003, AWF-PER-009). Prediction and the four inter-process hops (feature remover, lanelet filter, tracker, prediction are standalone, AWF-PER-003) take the rest. The segment before the cloud's arrival is GAP-SEN-006's.
- **Inputs:** GAP-E2E-002, AWF-E2E-003, AWF-PER-002, AWF-PER-003, AWF-PER-008, AWF-PER-009, GAP-SEN-006
- **Status:** proposed (confirm with `play_launch measure`)
- **Autoware 2.1.0 meets it:** unknown — measure

### GAP-PER-002 — detection branches within one LiDAR period, per-stage budgets
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_lidar_centerpoint/launch/lidar_centerpoint.contract.yaml — paths.detect.max_latency = 100 ms; autoware_perception_launch/launch/ground_segmentation_rule_based.contract.yaml — crop_box_filter 10 ms, common_ground_filter 25 ms; autoware_perception_launch/launch/pointcloud_map_filter.contract.yaml — voxel_grid_downsample_filter 10 ms, voxel_based_compare_map_filter 15 ms; autoware_euclidean_cluster/launch/voxel_grid_based_euclidean_cluster.contract.yaml — 30 ms; autoware_detected_object_feature_remover/launch/detected_object_feature_remover.contract.yaml — 2 ms; autoware_detected_object_validation/launch/object_lanelet_filter.contract.yaml — 5 ms (paths.*.max_latency); autoware_launch/launch/component_perception.contract.yaml — event_chains.cloud_to_centerpoint_objects, cloud_to_clustering_objects.max_latency = 100 ms
- **Statement:** Centerpoint publishes within 100 ms of the cloud's arrival (host-to-GPU copy included). The clustering branch publishes within 100 ms: range crop 10, ground filter 25, voxel downsample 10, compare map 15, euclidean cluster 30, feature remover 2, lanelet filter 5 ms, and 3 ms for its two inter-process hops.
- **Reason:** The share of GAP-PER-001. A stage longer than the 100 ms period does not keep up with its input; with the sensor-data depth of 5 (AWF-PER-006, AWF-SEN-011) it then processes queued old clouds and its latency grows to several periods instead of failing. Autoware's own centerpoint alarm is at 200 ms, two periods (AWF-PER-006), and its 10 ms crop-box threshold is only a WARN (AWF-PER-004). The clustering stages are split by their work: the cluster search dominates, the object-list stages are small. The 3 ms for the two inter-process hops is an unsourced allowance that the event chain keeps (it charges only hops that name a link); the publish-age walk charges all seven hops of the branch at their class bounds (into the crop box, the ground filter, the downsample, the compare map filter and the cluster, same_process; into the feature remover and the lanelet filter, same_host), so the tracker's detection03 publish age takes the stages' 97 ms and adds 5 × hop_same_process + 2 × hop_same_host from the deployment (GAP-PER-005, GAP-PLT-004, #131). All of the LiDAR stages share `/pointcloud_container` with the concatenation and the localization filters (AWF-PER-003), so these budgets also bound their interference.
- **Inputs:** GAP-PER-001, AWF-PER-003, AWF-PER-004, AWF-PER-006, AWF-PER-007, AWF-SEN-011
- **Status:** proposed (confirm with `play_launch measure` on the target GPU)
- **Autoware 2.1.0 meets it:** unknown — measure (each node publishes debug/processing_time_ms; only centerpoint compares it with a threshold, at 200 ms)

### GAP-PER-003 — obstacle pointcloud within 35 ms and occupancy grid within 85 ms of the cloud
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/component_perception.contract.yaml — event_chains.cloud_to_obstacle_pointcloud.max_latency = 35 ms, cloud_to_occupancy_grid.max_latency = 85 ms; autoware_probabilistic_occupancy_grid_map/launch/pointcloud_based_occupancy_grid_map.contract.yaml — paths.update.max_latency = 50 ms; the planners' and AEB's max_publish_age (lidar_scan_period + 85 ms + 6 × hop_same_process + hop_same_host for the cloud, lidar_scan_period + 135 ms + 7 × hop_same_process + hop_same_host for the grid, the deployment's launch arguments since #133 and #131; 255 and 315 ms in the sample; GAP-PLN-014, GAP-CTL-015)
- **Statement:** `/perception/obstacle_segmentation/pointcloud` is published within 35 ms (crop 10 + ground 25, GAP-PER-002) and `/perception/occupancy_grid_map/map` within 85 ms (35 + 50 ms grid update) of the concatenated cloud's arrival.
- **Reason:** The planners read both by polling and age them from header.stamp, the scan's first point (AWF-PER-004, AWF-PER-005; GAP-PLN-005); OSEG-002 and OSEG-004 have no reference value (AWF-PER-002). The grid budget is Autoware's own tolerance (50 ms, AWF-PER-005) made a bound. With GAP-SEN-006 (150 ms), the obstacle cloud is at most 185 ms and the grid at most 235 ms old at publication, before the hops (below). Neither can be younger than the 100 ms rotation already in the stamp (AWF-SEN-009), so successive publications spread by at most 85 ms (cloud) and 135 ms (grid) plus the hops. The planners' silence bounds are derived from that spread (GAP-PLN-014: one lost scan, 365 ms and 425 ms at the sample deployment). These budgets are therefore what the planners rely on: tightening them would let GAP-PLN-014 shrink, and loosening them breaks it. They are not cut further to fit a 300 ms header-stamp age at the planner (#77). The rotation is physics, and the 50 ms grid update is Autoware's own tolerance.  Since rlm v0.3.55 the 185 ms and 235 ms are the publish age (max_publish_age) at the planners and AEB: GAP-SEN-006's 150 ms (now the concatenated cloud's publish age) + 35 / 85 ms. Since #131 they add the hops the walk crosses, read from the deployment (GAP-PLT-004): the cloud's five (GAP-SEN-006: 4 same_process, 1 same_host) and the same_process hops into the crop box and the ground filter, and for the grid one more into the grid node: + 6 × hop_same_process + hop_same_host (cloud) and + 7 × hop_same_process + hop_same_host (grid), 255 ms and 315 ms at the sample's unsourced 10 ms, which the walk composes exactly (the former publish-age-exceeds deviations are gone). The event chains cloud_to_obstacle_pointcloud and cloud_to_occupancy_grid keep 35 and 85 ms: none of their hops names a link.
- **Inputs:** GAP-PER-002, AWF-PER-002, AWF-PER-004, AWF-PER-005, AWF-SEN-009, GAP-SEN-006, GAP-PLN-014, AWF-PLN-005, AWF-PLN-008
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure

### GAP-PER-004 — tracker update 20 ms, tracker publication within 100 ms of it, prediction 25 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_multi_object_tracker/launch/multi_object_tracker.contract.yaml — paths.publish.max_latency = 5 ms, event_chains.{centerpoint_to_tracked,clustering_to_tracked}.max_latency = 120 ms (the 20 ms update + publication within 100 ms of it; the update has no path of its own, because the detection channels are sampled inputs of the publish timer); autoware_map_based_prediction/launch/map_based_prediction.contract.yaml — paths.predict.max_latency = 25 ms
- **Statement:** The tracker processes a measurement batch within 20 ms; the tracked objects that include it are published within 100 ms of that update (the publish callback itself within 5 ms); prediction publishes within 25 ms of the tracked objects.
- **Reason:** The shares of GAP-PER-001. The publication waits for the next 100 Hz check after 0.85 publish periods (AWF-PER-009): at most 85 + 10 ms after the update plus the 5 ms callback, 100 ms. Autoware's prediction tolerance is 0.5 s, five LiDAR periods (AWF-PER-012), which alone would exceed GAP-E2E-002 twice; 25 ms keeps prediction a fraction of the period.
- **Inputs:** GAP-PER-001, AWF-E2E-003, AWF-PER-009, AWF-PER-012
- **Status:** proposed (confirm with `play_launch measure`)
- **Autoware 2.1.0 meets it:** not on the reference host as measured, unscheduled (run M1, docs/requirements/platform.md "Measurements": map_based_prediction/predict response max 331.05 ms > 25 ms, of which 2.27 ms CPU: the rest is waiting for the CPU); otherwise unknown — measure (both publish processing times; prediction warns only above 500 ms)

### GAP-PER-005 — the objects reflect a measurement at most 400 ms plus its hops old, or perception is faulted within 100 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_multi_object_tracker/launch/multi_object_tracker.contract.yaml — sub.detection01.max_publish_age = lidar_scan_period + 150 ms + 5 × hop_same_process + hop_same_host, sub.detection03.max_publish_age = lidar_scan_period + 147 ms + 9 × hop_same_process + 3 × hop_same_host, sub.{detection01,detection03}.{max_latency = hop_same_host, max_outage = 140 ms} (the deployment's launch arguments, docs/odd.md and docs/deployment.md; 310, 367 and 10 ms in the sample) with fault_reaction (reaction: publish); autoware_launch/config/system/diagnostics/perception.yaml (deployment overlay) — a unit linking "Tracker Timing Diagnostics" into /autoware/perception
- **Statement:** At each publication, publish time minus the stamp of the newest measurement reflected (the tracker's extrapolation time) is at most the channel's publish age + its hop + 140 ms: 400 ms before the hops, which the deployment adds (460 ms for centerpoint and 517 ms for clustering at the sample deployment); a violation is a diagnostic ERROR that reaches /autoware/perception within one publish period (100 ms), also when no object is tracked.
- **Reason:** The objects' header.stamp is the tracker's publish time (AWF-PER-009), so every consumer's age check on objects, including the planners' 300 ms (GAP-PLN-005), measures only what follows the tracker and cannot see late or frozen detections; a publish age stated on the objects would mean nothing for the same reason. The tracker computes the true age, but warns only above 0.5 s, errors only after a further 1.0 s, is OK with no tracks, and reaches no unit (AWF-PER-011, AWF-PER-019). Arithmetic: 150 ms from the scan's first point to the cloud's publication (GAP-SEN-006) + 100 detection + 20 update + 100 publication (GAP-PER-001, -004) + 5 transport = 375 ms, rounded to 400 ms. On each detection channel the three spans (rlm v0.3.55) are: publish age 250 ms (cloud 150 + detection 100), hop 10 ms (same_host, GAP-PLT-004; 10 ms in the sample, unsourced), silence 140 ms, which holds the 20 ms update, the publication within 100 ms of it and 20 ms of jitter. The 390 ms of silence written before counted the stamp's age as silence; with the publish age stated, the 400 ms allow no lost detection, as the 375 ms arithmetic already showed. Since #131 the publish ages add the hops the walk crosses, from the deployment (GAP-PLT-004): centerpoint, the cloud's 4 same_process and 1 same_host hops and the same_process hop into centerpoint (+ 5 × hop_same_process + hop_same_host, 310 ms in the sample); clustering, the cloud's hops and the branch's 5 same_process and 2 same_host, on the stages' 97 ms instead of GAP-PER-002's 100 ms, whose 3 ms were a hop allowance (lidar_scan_period + 147 ms + 9 × hop_same_process + 3 × hop_same_host, 367 ms in the sample). The walk composes both exactly; the former deviations are gone. The 140 ms silence is derived from the tracker's own update and publication, not from the publish age, so it is unchanged (whether it stays is #133, item 4), and the 400 ms grows by the same hop terms: 460 ms and 517 ms at the sample deployment. REC-PER-001's threshold has to follow it. 100 ms is the tracker's own diagnostic period. The publish age is written over the deployment's launch argument `lidar_scan_period` (ms, no default; 250 ms at the sample kit's 600 rpm, #133): the tracker is also in the planning simulator's tree, which runs no LiDAR driver to read rotation_speed from. Where a driver runs, a period passed shorter than its rotation shows in the walk as publish-age-exceeds.
- **Inputs:** AWF-PER-009, AWF-PER-011, AWF-PER-019, GAP-PER-001, GAP-PER-002, GAP-PER-004, GAP-SEN-006, GAP-PLN-005, GAP-PLT-004
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — thresholds and the no-track exemption are wrong for this (REC-PER-001 sets the parameters; the exemption and the graph link need a code and a graph change)

### GAP-PER-006 — a silent detection channel is a graph fault within 300 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_multi_object_tracker/launch/multi_object_tracker.contract.yaml — sub.{detection01,detection03}.fault_reaction { on: [omission, late], reaction: publish, within: 100 ms } (the 300 ms silence has no key of its own; the stated detector is GAP-PER-005's max_outage); perception.yaml (deployment overlay)
- **Statement:** When an enabled detection channel (centerpoint, clustering) delivers nothing for 300 ms while its input cloud is fresh, a diagnostic ERROR reaches /autoware/perception within 100 ms.
- **Reason:** The tracker keeps publishing at 10 Hz without any input (AWF-PER-009), so the objects topic monitor, perception's only object check (AWF-PER-019), stays OK when a detector dies; the tracker's own channel-freshness test (0.3 s) only selects the target channel (AWF-PER-008), and its timing diagnostic is OK when nothing is tracked (AWF-PER-011). A dead centerpoint leaves only clustering, whose existence probability, extent and orientation the tracker is configured not to trust (the tracker's input_channels parameters); a dead clustering branch loses the unknown obstacles the network does not classify. 300 ms is the tracker's own freshness horizon at 10 Hz.
- **Inputs:** AWF-PER-008, AWF-PER-009, AWF-PER-011, AWF-PER-019
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — the freshness test exists but raises nothing; a diagnostic and a graph unit are needed

### GAP-PER-007 — tracks expire on the publish clock when detections stop
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_multi_object_tracker/launch/multi_object_tracker.contract.yaml — header (behaviour of paths.publish)
- **Statement:** A track not updated for 1.0 s is removed even when no measurement arrives at all: its age is measured against the publish time, so no object is extrapolated more than 1.0 s past its last measurement.
- **Reason:** Expiry is measured against the newest measurement time (AWF-PER-010), which stops while no detection arrives, while the tracker keeps publishing the tracks predicted to the current time (AWF-PER-009). On a total detection outage the last scene is extrapolated indefinitely with fresh stamps: moving objects drift along their last velocity and the stop decisions of planning act on phantom positions (Findings 1). Autoware's own track lifetime (1.0 s) is kept as the bound.
- **Inputs:** AWF-PER-009, AWF-PER-010
- **Status:** proposed (confirm the code reading with a replay that cuts both detection channels)
- **Autoware 2.1.0 meets it:** no — prune with the publish time (or cap the extrapolation); a code change

### GAP-PER-008 — the objects at 10 Hz, at least 9 Hz
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_map_based_prediction/launch/map_based_prediction.contract.yaml — pub.objects.min_rate = 9 Hz; autoware_multi_object_tracker/launch/multi_object_tracker.contract.yaml — pub.objects.min_rate = 9 Hz
- **Statement:** `/perception/object_recognition/tracking/objects` and `/perception/object_recognition/objects` are published at no less than 9 Hz.
- **Reason:** Autoware documents 10 Hz to planning (AWOV-001, AWF-PER-002) and the planners poll on a 10 Hz tick (AWF-PLN-001); the topic monitor warns only below 5 Hz and errors below 1 Hz (AWF-PER-019). The tracker's own cadence is 10 Hz with a 1.05-period backstop (AWF-PER-009), so 9 Hz is met unless the tracker or prediction overruns; GAP-PER-004 bounds that.
- **Inputs:** AWF-PER-002, AWF-PER-009, AWF-PER-019, AWF-PLN-001, GAP-PER-004
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure

### GAP-PER-009 — traffic signals at 10 Hz, at least 8 Hz
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_crosswalk_traffic_light_estimator/launch/crosswalk_traffic_light_estimator.contract.yaml — pub.traffic_signals.min_rate = 8 Hz; autoware_launch/launch/component_traffic_light.contract.yaml — header
- **Statement:** `/perception/traffic_light_recognition/traffic_signals` is published at no less than 8 Hz while the cameras deliver (GAP-SEN-012).
- **Reason:** Autoware documents 10 Hz (APER-001, AWF-PER-002) and the planning validator treats signals older than 0.5 s as unknown (AWF-PLN-018); the chain is event-driven from camera_info (AWF-PER-013 to AWF-PER-018), so its rate is the camera rate minus the frames lost in its exact-time joins. 8 Hz is the camera floor of GAP-SEN-012: the recognition loses no further frame.
- **Inputs:** AWF-PER-002, AWF-PER-013, AWF-PER-016, AWF-PLN-018, GAP-SEN-012
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure

### GAP-PER-010 — fine path: compressed image to traffic signals within 95 ms, the longer input branch and the route's hops
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/component_traffic_light.contract.yaml — event_chains.{camera6_to_traffic_signals,camera7_to_traffic_signals}.max_latency = max(10 ms + hop_same_process, 20 ms + hop_same_host) + 95 ms + hop_same_process + 4 × hop_same_host (175 ms at the sample deployment); paths.*.max_latency of autoware_perception_launch/launch/traffic_light_detector_fine.contract.yaml (decompressor 10, fine detector 40, each classifier 25), autoware_traffic_light_map_based_detector/launch/traffic_light_map_based_detector.contract.yaml (20), autoware_traffic_light_occlusion_predictor/launch/traffic_light_occlusion_predictor.contract.yaml (20 per traffic light type; deviations record that the 50 ms cloud wait is not budgeted), autoware_traffic_light_multi_camera_fusion/launch/traffic_light_multi_camera_fusion.contract.yaml (5 per camera), autoware_traffic_light_arbiter/launch/traffic_light_arbiter.contract.yaml (2), autoware_crosswalk_traffic_light_estimator/launch/crosswalk_traffic_light_estimator.contract.yaml (3 ms); the same shares on the rough path (autoware_perception_launch/launch/traffic_light_detector_rough.contract.yaml, fusion's fuse_traffic_light), whose bound is GAP-PER-012; the occlusion predictor's deviations are stated once in its own contract and match every camera instance (play_launch's rlm v0.3.61 bump, #84)
- **Statement:** On the fine path, from the arrival of a camera's compressed image to the publication of `/perception/traffic_light_recognition/traffic_signals` carrying its stamp: at most the stage sum (95 ms after the fine detector's input join, and the longer of the decompressor's 10 ms and the map-based detector's 20 ms before it) plus the deployment's bound for each hop the route crosses.
- **Reason:** APER-002 has no reference value (AWF-PER-002). The output keeps the camera stamp (AWF-PER-016, -017), and the planning validator drops signals older than 0.5 s (AWF-PLN-018); the planners poll them on their 10 Hz tick. 200 ms of recognition + up to 100 ms of polling wait + transport keeps the signal well inside 0.5 s at use. Arithmetic, from the compressed image's arrival: the fine detector joins the image and the map-based detector's ROIs by exact time, so its input is ready after the longer branch, max(decompression 10 + one same_process hop, map-based detector 20 + one same_host hop; the map-based detector runs in parallel on camera_info and finds the TF within one 20 ms EKF period, AWF-LOC-003); then fine detector 40 + classifiers 25 (in parallel) + occlusion predictor 20 + fusion 5 + arbiter 2 + estimator 3 = 95 ms, with one same_process hop (detector to classifiers, inside the camera container) and four same_host hops (classifiers, occlusion predictor, fusion, arbiter, estimator are separate processes after the container). At the sample deployment's 10 ms hops: 30 + 95 + 10 + 40 = 175 ms. The hops are not constants (GAP-PLT-004). Until #139 the bound was 200 ms from the camera stamp: 50 ms exposure to arrival + the same stages (taking max(10, 20) = 20) + five inter-process hops at 4 ms = 185 ms, rounded up; the exposure is now the deployment's `camera_source_latency`, charged by the publish-age walk at the decompressor (GAP-SEN-012), and the hops the deployment's. The occlusion predictor's 50 ms cloud wait (AWF-PER-015) is not budgeted: the top LiDAR delivers a cloud within its 0.5 s window every 100 ms, so the wait is a fault case.
- **Inputs:** AWF-PER-002, AWF-PER-013, AWF-PER-015, AWF-PER-016, AWF-PER-017, AWF-PLN-018, AWF-LOC-003, GAP-SEN-012
- **Status:** proposed (confirm with `play_launch measure`)
- **Autoware 2.1.0 meets it:** unknown — measure

### GAP-PER-011 — a traffic-signal outage is a graph fault within 500 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/config/system/diagnostics/perception.yaml (deployment overlay) — link the traffic-signal topic monitor into /autoware/perception; autoware_launch/config/system/component_state_monitor/topics.yaml (deployment overlay) — its timeout 0.5 s; autoware_crosswalk_traffic_light_estimator/launch/crosswalk_traffic_light_estimator.contract.yaml, autoware_launch/launch/component_traffic_light.contract.yaml — header
- **Statement:** When `/perception/traffic_light_recognition/traffic_signals` is silent for 500 ms during autonomous driving, a diagnostic ERROR reaches /autoware/perception.
- **Reason:** The monitor exists with a 1.0 s timeout, but no unit links it (AWF-PER-019): with no camera input (the sample kit's default, Findings 5 of sensing.md) the autonomous mode stays available with no traffic light recognition at all. 500 ms is the age at which the planning validator already treats signals as unknown (AWF-PLN-018); a stream silent that long has nothing valid to offer.
- **Inputs:** AWF-PER-019, AWF-PLN-018, GAP-PER-009
- **Status:** proposed (a deployment that drives without traffic lights may exclude it, with the exclusion stated in its safety case)
- **Autoware 2.1.0 meets it:** no — a graph and parameter change


### GAP-PER-012 — rough path: compressed image to traffic signals within 55 ms, the longer input branch and the route's hops
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/component_traffic_light.contract.yaml — event_chains.traffic_light_to_traffic_signals.max_latency = max(10 ms + hop_same_process, 20 ms + hop_same_host) + 55 ms + 4 × hop_same_host (125 ms at the sample deployment; when use_high_accuracy_detection is false); the per-node shares are GAP-PER-010's (traffic_light_detector_rough.contract.yaml: decompressor 10, each classifier 25; map-based detector 20, occlusion predictor 20, fusion 5, arbiter 2, estimator 3)
- **Statement:** On the rough path (AWF-PER-021), from the arrival of the camera's compressed image to the publication of `/perception/traffic_light_recognition/traffic_signals` carrying its stamp: at most the stage sum (55 ms after the classifiers' input join, and the longer of the decompressor's 10 ms and the map-based detector's 20 ms before it) plus the deployment's bound for each hop the route crosses.
- **Reason:** GAP-PER-010's arithmetic without the fine detector, which the rough path does not launch, from the compressed image's arrival: max(decompression 10 + one same_process hop, map-based detector 20 + one same_host hop; its ROIs go straight to the classifiers' exact-time join) + classifiers 25 (in parallel) + occlusion predictor 20 + fusion 5 + arbiter 2 + estimator 3 = 55 ms, with four same_host hops (the fine detector shared the classifiers' container, so its same_process hop goes with it); 30 + 55 + 40 = 125 ms at the sample deployment's 10 ms hops. Until #139 the bound was 160 ms from the camera stamp (50 ms exposure + 20 + 55 + five hops at 4 ms = 145 ms, rounded up), the fine bound less the detector's 40 ms; the exposure is now the deployment's `camera_source_latency` (GAP-SEN-012). Keeping the fine bound would let the rough path spend the 40 ms the detector no longer needs and hide a slow classifier or occlusion stage; the signal stays inside the planning validator's 0.5 s either way (AWF-PLN-018). The occlusion predictor's 50 ms cloud wait is a fault case, as on the fine path.
- **Inputs:** GAP-PER-010, AWF-PER-021, AWF-PER-013, AWF-PER-014, AWF-PER-015, AWF-PER-016, AWF-PLN-018, GAP-SEN-012
- **Status:** proposed (confirm with `play_launch measure`)
- **Autoware 2.1.0 meets it:** unknown — measure

### GAP-PER-013 — whole-image path: compressed image to traffic signals within 92 ms plus the route's hops
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/component_traffic_light.contract.yaml — event_chains.{camera6_whole_image_to_traffic_signals,camera7_whole_image_to_traffic_signals}.max_latency = 92 ms + 4 × hop_same_process + 3 × hop_same_host (162 ms at the sample deployment), when use_high_accuracy_detection is true and high_accuracy_detection_type is whole_image_detection; paths.*.max_latency of autoware_perception_launch/launch/traffic_light_detector_whole_image.contract.yaml (decompressor 10, whole-image detector 40, selector 5, each classifier 25, category merger 2); the map-based detector (20), fusion (5), arbiter (2) and estimator (3) keep GAP-PER-010's shares
- **Statement:** On the whole-image path (AWF-PER-022), from the arrival of a camera's compressed image to the publication of `/perception/traffic_light_recognition/traffic_signals` carrying its stamp: at most 92 ms plus the deployment's bound for each hop the route crosses (four same_process, three same_host).
- **Reason:** Autoware states no response time for traffic light recognition (APER-002, AWF-PER-002), and the planning validator drops signals older than 0.5 s (AWF-PLN-018), so the recognition must have a bound like the fine and rough paths (GAP-PER-010, GAP-PER-012, which since #139 are written the same way); without one the whole-image mode, which Autoware ships as a choice of the same component, would be the only traffic light path with no end-to-end requirement. The shares are GAP-PER-010's where the stage is the same (decompression 10, classifiers 25 in parallel, fusion 5, arbiter 2, estimator 3; the map-based detector's 20 ms on camera_info runs in parallel with the decompressor and the detector and is the shorter branch: 20 + one same_host hop against 50 + two same_process hops at any hop bounds where same_host ≤ 30 ms + 2 × same_process). The new stages take the shares of the stages they replace or resemble: the whole-image detector the fine detector's 40 ms (the same YOLOX-s network class: yolox_s_car_ped_tl_detector_960_960_batch_1 against tlr_car_ped_yolox_s_batch_6, run once on the image instead of on the ROI crops), the selector the fusion's per-camera 5 ms (both match ROIs of one camera frame), the merger the arbiter's 2 ms (both concatenate two signal arrays). 10 + 40 + 5 + 25 + 2 + 5 + 2 + 3 = 92 ms. The hops are not constants (GAP-PLT-004): the four inside the camera container (decompressor → detector → selector → classifiers → merger, composables with intra-process comms) are same_process, and merger → fusion → arbiter → estimator are three standalone processes, same_host; at the sample deployment's 10 ms each, 92 + 40 + 30 = 162 ms. The chain starts at the compressed image's arrival, so the camera's own exposure-to-publication time is not in it: that is the deployment's `camera_source_latency`, charged by the publish-age walk at the decompressor (GAP-SEN-012). The route's subscribers name no link yet, so the checker charges no transport on them; the budget still holds the hops, as a deployment bounds them.
- **Inputs:** AWF-PER-002, AWF-PER-014, AWF-PER-016, AWF-PER-022, AWF-PLN-018, GAP-PER-010, GAP-PLT-004, GAP-SEN-012
- **Status:** proposed (confirm with `play_launch measure` on a whole-image deployment)
- **Autoware 2.1.0 meets it:** unknown — measure (no AWF timing for the whole-image detector; the ApproximateTime joins set no maximum interval, so a lost frame on one input is not bounded by the join itself)

## Class 3 — recommended

### REC-PER-001 — tracker diagnostic thresholds set to the measurement-age bound
- **Class:** 3 (recommended)
- **Applies to:** the deployment's multi_object_tracker_node.param.yaml; autoware_multi_object_tracker/launch/multi_object_tracker.contract.yaml — header
- **Statement:** Set `diagnostics_warn_extrapolation` to GAP-PER-005's bound at the deployment (the slower channel's publish age + its hop + 140 ms: 0.517 s for clustering at the sample deployment's 10 ms hops; 0.4 s before #131 counted the hops) and `diagnostics_error_extrapolation` to 0.0 s, so the extrapolation check reports ERROR at the first publication beyond GAP-PER-005.
- **Reason:** The existing check measures exactly GAP-PER-005's quantity (AWF-PER-011); with Autoware's 0.5 s + 1.0 s it reports after 1.5 s, more than the 1.2 s FDTI the system assumes (GAP-SYS-006).
- **Inputs:** AWF-PER-011, GAP-PER-005, GAP-SYS-006
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — a parameter change

### REC-PER-002 — depth 1 at the detectors' inputs
- **Class:** 3 (recommended)
- **Applies to:** the deployment's parameters and cuda_blackboard; autoware_lidar_centerpoint/launch/lidar_centerpoint.contract.yaml, autoware_perception_launch/launch/ground_segmentation_rule_based.contract.yaml, autoware_perception_launch/launch/pointcloud_map_filter.contract.yaml — header (their sub.*.qos.depth states Autoware's 5)
- **Statement:** Subscribe the clouds with keep-last 1 (centerpoint's cuda_blackboard fallback subscription, the Filter base's `max_queue_size`).
- **Reason:** With keep-last 5 (AWF-PER-006, AWF-PER-004) an overrun turns into a backlog of up to five stale clouds, 500 ms of age that no output stamp reveals until GAP-PER-005 trips; with depth 1 an overrun drops a cloud, which the tracker absorbs. euclidean_cluster already uses depth 1 (AWF-PER-007).
- **Inputs:** AWF-PER-004, AWF-PER-006, AWF-PER-007, GAP-PER-005
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — a parameter change (Filter) and a code change (cuda_blackboard's fixed SensorDataQoS)

### REC-PER-003 — centerpoint diagnostic at one period, judging liveness
- **Class:** 3 (recommended)
- **Applies to:** the deployment's centerpoint parameters; autoware_lidar_centerpoint/launch/lidar_centerpoint.contract.yaml — header
- **Statement:** Set `max_allowed_processing_time_ms` to 100 ms and report ERROR when no inference completed in the last 300 ms.
- **Reason:** 200 ms is two LiDAR periods (AWF-PER-006), beyond GAP-PER-002; and the check judges the last recorded time, so a detector that stops receiving or whose inference fails stays OK (Findings 5). The liveness half overlaps GAP-PER-006 at the source, where the fault is localised.
- **Inputs:** AWF-PER-006, GAP-PER-002, GAP-PER-006
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — a parameter change and a code change

### REC-PER-004 — monitor the occupancy grid at its producer
- **Class:** 3 (recommended)
- **Applies to:** topics.yaml, perception.yaml (deployment overlay); autoware_probabilistic_occupancy_grid_map/launch/pointcloud_based_occupancy_grid_map.contract.yaml — header
- **Statement:** Add a topic monitor on `/perception/occupancy_grid_map/map` (10 Hz nominal, 0.3 s timeout) linked into /autoware/perception.
- **Reason:** The grid is read by the behavior and motion planners (AWF-PER-001) but nothing monitors it (AWF-PER-019); the grid stops silently when the two clouds' stamps stop matching or TF fails (AWF-PER-005). The consumers' age checks (GAP-PLN-006) also catch it, but only where it is read and without naming the producer.
- **Inputs:** AWF-PER-001, AWF-PER-005, AWF-PER-019, GAP-PLN-006
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — configuration change

### REC-PER-005 — prediction's processing tolerance at its budget
- **Class:** 3 (recommended)
- **Applies to:** the deployment's map_based_prediction.param.yaml; autoware_map_based_prediction/launch/map_based_prediction.contract.yaml — header
- **Statement:** Set `processing_time_tolerance` to 0.05 s (twice GAP-PER-004's 25 ms) and `processing_time_consecutive_excess_tolerance` to 0.3 s.
- **Reason:** At 0.5 s and 1.0 s (AWF-PER-012) the diagnostic fires long after GAP-E2E-002 is lost; a tolerance near the budget turns the existing diagnostic into a useful early warning, without being a requirement itself (the contract's runtime monitor checks GAP-PER-004).
- **Inputs:** AWF-PER-012, GAP-PER-004, GAP-E2E-002
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — a parameter change

### REC-PER-006 — keep the localization filters out of the perception container
- **Class:** 3 (recommended)
- **Applies to:** autoware_launch/launch/component_perception.contract.yaml — header; the deployment's platform file
- **Statement:** Load NDT's input filters into a container of their own (or give them a callback group and thread reserved for them) rather than into `/pointcloud_container`.
- **Reason:** One multi-threaded container runs the concatenation, five perception LiDAR stages including the GPU detector, and localization's filters (AWF-PER-003); a perception overrun then delays NDT (GAP-LOC-006) through shared threads, coupling two chains that the system treats as independent faults.
- **Inputs:** AWF-PER-003, GAP-LOC-006
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — a launch change

## Consistency with other registers

- GAP-SEN-006 (150 ms from the scan's first point to the cloud's arrival) lies before the start
  of GAP-E2E-001, whose chain starts at the concatenated cloud; the obstacle-to-command
  bound does not charge it, and with 9.5 ms left in that allocation it cannot absorb it.
- (#77, resolved) The planners' bounds on the obstacle pointcloud and the occupancy grid are
  GAP-PLN-014's: max_outage 295 ms and 345 ms (+ max_latency at the same_host link's bound, GAP-PLT-004, 10 ms in the sample). These are one lost scan at
  the worst publication spread this register allows (GAP-PER-003 age at publication less the
  100 ms rotation: 85 and 135 ms), plus the hop. They replace GAP-PLN-005's 300 ms header-stamp
  age, which the grid could not meet: it is up to 235 ms old at publication and 335 ms after a
  polling wait. Read from header.stamp, a planner sees the grid at most 345 ms old with no scan
  lost (445 ms with one), and the obstacle cloud at most 295 ms (395 ms). The objects keep
  GAP-PLN-005's 290 ms, because their stamp is the publish time (AWF-PER-009); their sensor age
  is GAP-PER-005's.

## Findings

Autoware 2.1.0 defects found while extracting this register, with the evidence lines, for
filing as C-finding issues.

1. (#68) **The tracker extrapolates its last scene indefinitely when every detection stops.** Tracks
   expire 1.0 s after their last update measured against the newest measurement time
   (autoware_universe@0.53.2:perception/autoware_multi_object_tracker/src/multi_object_tracker_core.cpp:L316 "state.processor->prune(last_tracker_time);";
   autoware_universe@0.53.2:perception/autoware_multi_object_tracker/lib/tracker/trackers/tracker_base.cpp:L533 "if (elapsed_time > EXPIRED_TIME_THRESHOLD) {"),
   which only advances with a measurement (multi_object_tracker_core.cpp L272 "state.last_tracker_time = objects_with_associations.back().getTimestamp();"),
   while the timer publishes the tracks predicted to now (multi_object_tracker_core.cpp L129 "should_publish = should_publish || elapsed_time > maximum_publish_interval;", L311 "result.object_time = current_time;").
   Code reading; confirm with a replay that cuts both channels. Consequence: GAP-PER-007.
2. (#69) **The objects stream stays healthy when detection is dead.** Because of the publish backstop
   (Findings 1, L129) `/perception/object_recognition/objects` keeps 10 Hz without input, so
   its topic monitor, perception's only object check
   (autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/perception.yaml:L5 "topic_rate_check/objects"),
   never fires; the tracker's freshness test only picks the target channel
   (autoware_universe@0.53.2:perception/autoware_multi_object_tracker/src/processor/input_manager.cpp:L391 "// no fresh stream is available, keep the current target stream"),
   and its timing diagnostic is OK with nothing tracked
   (autoware_universe@0.53.2:perception/autoware_multi_object_tracker/src/debugger/debugger.cpp:L179 "[OK] No objects currently being tracked (normal operation when no detections)").
   Consequence: GAP-PER-006.
3. (#70) **The objects' stamp hides their age, and the interface does not say so.** With the
   `delay_compensation: full` override the stamp is the tracker's publish time
   (autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/object_recognition/tracking/multi_object_tracker/multi_object_tracker_node.param.yaml:L28 "delay_compensation: full # {OVERRIDE}"),
   so every consumer's age check on objects measures only what follows the tracker; the
   interface page lists the output without any stamp semantics
   (autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/perception.md:L51 "Objects that were not in the map when it was made, with their class, shape, and predicted paths.").
   Consequence: GAP-PER-005.
4. (#71) **No perception diagnostic reaches a mode, and the traffic-signal monitor is not linked.**
   /autoware/perception is two topic monitors
   (autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/perception.yaml:L5-L6),
   while a monitor of the traffic signals is configured
   (autoware_launch@0.53.0:autoware_launch/config/system/component_state_monitor/topics.yaml:L70 "node_name_suffix: traffic_light_recognition_traffic_signals")
   and reaches only the component state, not the graph. Centerpoint's processing, the tracker's
   timing, prediction's processing and the grid's processing diagnostics are all unlinked.
   Consequence: GAP-PER-005, GAP-PER-006, GAP-PER-011.
5. (#72) **Centerpoint's diagnostic misses a stopped or failing detector, and alarms only at two periods.**
   autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/object_recognition/detection/lidar_model/centerpoint_common.param.yaml:L27 "max_allowed_processing_time_ms: 200.0";
   the check reads the last recorded time
   (autoware_universe@0.53.2:perception/autoware_lidar_centerpoint/src/node.cpp:L332 "if (last_processing_time_ms_) {"),
   and a failed inference returns before any output or diagnostic (node.cpp L268-L269 "if (!is_success) {" "return;").
   Consequence: REC-PER-003.
6. (#73) **Centerpoint's input can queue five clouds.** cuda_blackboard's fallback subscription is
   cuda_blackboard@0.5.0:src/cuda_blackboard_subscriber.cpp:L64 "topic_name, rclcpp::SensorDataQoS(),"
   (keep-last 5), so a slow inference processes up to 500 ms of old clouds back to back.
   Consequence: REC-PER-002.
7. (#74) **Blocking waits in perception callbacks and constructors.** The traffic light map-based
   detector blocks its camera_info callback up to 200 ms for TF
   (autoware_universe@0.53.2:perception/autoware_traffic_light_map_based_detector/src/traffic_light_map_based_detector_node.cpp:L78 "rclcpp::Duration::from_seconds(0.2), &error_msg)) {"),
   and the compare-map filter's constructor loops until the map service exists, inside the
   shared `/pointcloud_container`
   (autoware_universe@0.53.2:perception/autoware_compare_map_segmentation/lib/voxel_grid_map_loader.cpp:L396 "while (!map_update_client_->wait_for_service(std::chrono::seconds(1)) && rclcpp::ok()) {").
8. (#75) **Prediction publishes nothing without the map, silently.**
   autoware_universe@0.53.2:perception/autoware_map_based_prediction/lib/map_based_prediction_node/callbacks.cpp:L118 "if (!state_.lanelet_map_ptr) return;"
   returns before any log or diagnostic; the only trace is the 1.0 s objects topic monitor.
