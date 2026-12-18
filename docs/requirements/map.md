# Map requirements register (MAP)

This register holds the requirements of the 2.1.0 map component that
`autoware.launch.xml` starts through `component_map.launch.xml` (namespace `/map`):
the Lanelet2 map loader and its visualization, the point cloud map loader with its
partial and differential services, the map projection loader, the viewer TF generator and
the map hash generator. The map files themselves are the deployment's
(`map_path:=`, [../deployment.md](../deployment.md)); the nodes that serve them are
Autoware's, and these requirements are on them. The consumers' side of each map topic and
service is in [localization.md](localization.md), [perception.md](perception.md) and
[planning.md](planning.md). Citations use the names and versions of
[../sources.md](../sources.md); tagging rules are in [../provenance.md](../provenance.md).
Class-2 and class-3 numbers are ours with their arithmetic; `proposed` means a HARA or a
measurement (`play_launch measure`) on the target must confirm them. Speeds are never
requirement values here ([../odd.md](../odd.md)); a bound that depends on speed reads the
deployment's `max_vel` (AWF-SYS-037), and the examples use Autoware's sample 4.17 m/s.

| node (resolved FQN) | contract | executor | trigger |
|---|---|---|---|
| /map/map_projection_loader (`autoware_map_projection_loader_node`) | autoware_map_projection_loader/launch/map_projection_loader.contract.yaml | single-threaded | once, at start |
| /map/lanelet2_map_loader | autoware_map_launch/launch/lanelet2_map_loader.contract.yaml | single-threaded | projector info arrival |
| /map/lanelet2_map_visualization | autoware_map_launch/launch/lanelet2_map_loader.contract.yaml | single-threaded | vector map arrival |
| /map/pointcloud_map_loader | autoware_map_launch/launch/pointcloud_map_loader.contract.yaml | single-threaded | once, at start; each service request |
| /map/vector_map_tf_generator | autoware_map_launch/launch/vector_map_tf_generator.contract.yaml | single-threaded | vector map arrival |
| /map/map_hash_generator (Python) | autoware_map_launch/launch/map_hash_generator.contract.yaml | rclpy spin | once, at start; each service request |

No map node is on a periodic run-time path. Every topic is a one-shot latched message;
the run-time load on the component is the dynamic point cloud loading that NDT and the
compare-map filter request as the vehicle moves (AWF-MAP-006).

## Class 1 — documented by Autoware

### AWF-MAP-001 — the map component: six nodes in /map, files in, latched maps and map services out
- **Class:** 1 (AWF)
- **Applies to:** autoware_map_launch/launch/{lanelet2_map_loader,pointcloud_map_loader,vector_map_tf_generator,map_hash_generator}.contract.yaml, autoware_map_projection_loader/launch/map_projection_loader.contract.yaml — headers, topics, services
- **Statement:** The map component runs the projection loader, the Lanelet2 map loader, the point cloud map loader, the Lanelet2 visualization, the viewer TF generator and the map hash generator in `/map`. It reads files only and subscribes to no topic of another component; it publishes the projector info, the vector map, the point cloud map and its metadata, and serves the partial, differential (and, off by default, selected) point cloud services.
- **Citation:**
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/map/index.md:L26 "The map component runs these nodes in the `/map` namespace:"
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/map.md:L11 "The Map component reads files. It does not subscribe to topics from other components."
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_map_launch/launch/map_loader/pointcloud_map_loader.launch.xml:L20-L21 "<remap from=\"service/get_partial_pcd_map\" to=\"/map/get_partial_pointcloud_map\"/>"
- **Status:** adopted

### AWF-MAP-002 — map outputs are latched: reliable, transient_local, depth 1
- **Class:** 1 (AWF)
- **Applies to:** every map contract — pub.*.qos, sub.*.qos of the in-component consumers
- **Statement:** The projector info and the vector map are specified reliable, transient_local, depth 1; the loaders, the visualization and the hash generator create their publishers and subscribers that way.
- **Citation:**
  - autoware_core@1.10.0:common/autoware_component_interface_specs/include/autoware/component_interface_specs/map.hpp:L35-L38 "static constexpr char name[] = \"/map/map_projector_info\";" ... "static constexpr auto durability = RMW_QOS_POLICY_DURABILITY_TRANSIENT_LOCAL;", L54-L57 (VectorMap, the same)
  - autoware_core@1.10.0:map/autoware_map_loader/src/lanelet2_map_loader/lanelet2_map_loader_node.cpp:L117 "create_publisher<VectorMap::Message>(VectorMap::name, rclcpp::QoS{1}.transient_local());"
  - autoware_core@1.10.0:map/autoware_map_loader/src/pointcloud_map_loader/pointcloud_map_loader_node.cpp:L51-L52 "rclcpp::QoS durable_qos{1};" "durable_qos.transient_local();", L96-L99 (the metadata, the same)
  - autoware_core@1.10.0:map/autoware_lanelet2_map_visualizer/src/lanelet2_map_visualization_node.cpp:L60 "\"input/lanelet2_map\", rclcpp::QoS{1}.transient_local(),", L64 "\"output/lanelet2_map_marker\", rclcpp::QoS{1}.transient_local());"
  - autoware_universe@0.53.2:map/autoware_map_tf_generator/src/vector_map_tf_generator_node.cpp:L41 "\"vector_map\", rclcpp::QoS{1}.transient_local(),"
  - autoware_core@1.10.0:map/autoware_map_loader/script/map_hash_generator:L39 "qos_profile = QoSProfile(depth=1, durability=QoSDurabilityPolicy.TRANSIENT_LOCAL)"
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/map.md:L52 "The whole Lanelet2 map. The QoS durability is `transient_local`."
- **Status:** adopted

### AWF-MAP-003 — each map output is published once
- **Class:** 1 (AWF)
- **Applies to:** every map contract — paths.*.trigger (`once`, or the one projector-info message)
- **Statement:** The projection loader, the point cloud loader and the hash generator publish in their constructors; the Lanelet2 loader publishes from the callback of the (one, latched) projector info. Nothing is republished; a late subscriber gets the map only through transient_local.
- **Citation:**
  - autoware_core@1.10.0:map/autoware_map_projection_loader/src/map_projection_loader_node.cpp:L46 "publisher_->publish(std::move(output));" (in the constructor, L26-L47)
  - autoware_core@1.10.0:map/autoware_map_loader/src/pointcloud_map_loader/pointcloud_map_loader_node.cpp:L61 "pub_pointcloud_map_->publish(loaded_pcd);", L100 "pub_metadata_->publish(create_metadata(pcd_metadata_dict));"
  - autoware_core@1.10.0:map/autoware_map_loader/src/lanelet2_map_loader/lanelet2_map_loader_node.cpp:L118 "pub_map_bin_->publish(result.map_bin_msg);" (in on_map_projector_info, L70)
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/map.md:L90 "It calculates the SHA-256 hash of the Lanelet2 map file and of the point cloud map files once, when it starts."
- **Status:** adopted

### AWF-MAP-004 — the vector map waits for the projector info; a recoverable load error only logs
- **Class:** 1 (AWF)
- **Applies to:** autoware_map_launch/launch/lanelet2_map_loader.contract.yaml — nodes.lanelet2_map_loader.paths.load, header
- **Statement:** The Lanelet2 loader loads and publishes the map in the callback of `/map/map_projector_info`. A `MapLoadException` is logged as ERROR and the callback returns "to wait for valid input"; an invalid argument kills the node.
- **Citation:** autoware_core@1.10.0:map/autoware_map_loader/src/lanelet2_map_loader/lanelet2_map_loader_node.cpp:L52-L56 "sub_map_projector_info_ = this->create_subscription<MapProjectorInfo::Message>(", L85-L88 "// Here recoverable, so I log and wait for valid input", L89-L92 "// Here UNrecoverable, so I kill this node for users to fix their inputs"
- **Status:** adopted

### AWF-MAP-005 — the point cloud services read the cells from disk in the callback, on one thread
- **Class:** 1 (AWF)
- **Applies to:** autoware_map_launch/launch/pointcloud_map_loader.contract.yaml — nodes.pointcloud_map_loader.srv, header
- **Statement:** The partial service (on in autoware_launch) and the differential service (always on) load each requested PCD cell from disk inside the service callback; the selected service is off. All of them, and the constructor's whole-map load, run in the default callback group of a single-threaded executor, so requests are served one at a time.
- **Citation:**
  - autoware_core@1.10.0:map/autoware_map_loader/src/pointcloud_map_loader/partial_map_loader.cpp:L69-L70 "res->new_pointcloud_with_ids.push_back(" "load_point_cloud_map_cell_with_id(path, map_id, metadata, on_error_));"
  - autoware_core@1.10.0:map/autoware_map_loader/src/pointcloud_map_loader/differential_map_loader.cpp:L100-L101 (the same)
  - autoware_core@1.10.0:map/autoware_map_loader/src/pointcloud_map_loader/utils.cpp:L123 "if (pcl::io::loadPCDFile(path, pcd) == -1 && on_error) {"
  - autoware_core@1.10.0:map/autoware_map_loader/CMakeLists.txt:L37 "ROS2_EXECUTOR SingleThreadedExecutor"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_map_config/config/pointcloud_map_loader.param.yaml:L16 "enable_whole_load: true", L18 "enable_partial_load: true", L19 "enable_selected_load: false"
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/map.md:L33 "The metadata topic and the differential loading service are always on."
- **Status:** adopted

### AWF-MAP-006 — the dynamic-loading clients and their geometry
- **Class:** 1 (AWF)
- **Applies to:** autoware_map_launch/launch/pointcloud_map_loader.contract.yaml — srv.*.max_response (inputs of GAP-MAP-001, GAP-MAP-002), header
- **Statement:** NDT asks for the differential map from a 1 s timer after moving `update_distance` 20 m, for a disc of `map_radius` 150 m, and its scans reach `lidar_radius` 100 m; it waits for the answer without bound (AWF-LOC-014). The compare-map filter asks asynchronously from a 100 ms timer after moving 10 m, for a 150 m disc. The pose initializer asks for a 50 m partial map and waits without bound, only during initialization.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_localization_config/config/ndt_scan_matcher/ndt_scan_matcher.param.yaml:L141 "update_distance: 20.0", L144 "map_radius: 150.0", L147 "lidar_radius: 100.0"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_perception_config/config/object_recognition/detection/pointcloud_filter/voxel_based_compare_map_filter.param.yaml:L19 "timer_interval_ms: 100", L20 "map_update_distance_threshold: 10.0", L21 "map_loader_radius: 150.0"
  - autoware_universe@0.53.2:perception/autoware_compare_map_segmentation/lib/voxel_grid_map_loader.cpp:L556 "map_update_client_->async_send_request(request, callback);"
  - autoware_core@1.10.0:map/autoware_map_height_fitter/src/map_height_fitter.cpp:L143 "req->area.radius = 50;", L148 "while (status != std::future_status::ready) {"
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/map/index.md:L70 "Localization: `autoware_ndt_scan_matcher` loads the map around the vehicle, and the pose initializer fits the initial pose to the ground."
- **Status:** adopted

### AWF-MAP-007 — the viewer frame and the map markers are for RViz only
- **Class:** 1 (AWF)
- **Applies to:** autoware_map_launch/launch/vector_map_tf_generator.contract.yaml, autoware_map_launch/launch/lanelet2_map_loader.contract.yaml — nodes.{vector_map_tf_generator,lanelet2_map_visualization} (input of REC-MAP-003)
- **Statement:** `vector_map_tf_generator` broadcasts a static `map` → `viewer` transform at the mean of the map points, and `lanelet2_map_visualization` turns the map into markers; only RViz uses either.
- **Citation:**
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/map/index.md:L34 "Broadcasts the `viewer` frame at the center of the vector map. Only RViz uses this frame."
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/map.md:L78 "turns `/map/vector_map` into markers for RViz."
  - autoware_universe@0.53.2:map/autoware_map_tf_generator/src/vector_map_tf_generator_node.cpp:L94 "static_broadcaster_->sendTransform(static_transform_stamped);"
- **Status:** adopted

### AWF-MAP-008 — the map hash: for applications outside Autoware, computed once
- **Class:** 1 (AWF)
- **Applies to:** autoware_map_launch/launch/map_hash_generator.contract.yaml — nodes.map_hash_generator; autoware_default_adapi_universe/launch/default_adapi.contract.yaml — topics./api/autoware/get/map/info/hash.external
- **Statement:** `map_hash_generator` hashes the map files once at start, latches `/api/autoware/get/map/info/hash` and serves the Lanelet2 XML on `/api/autoware/get/map/lanelet/xml`.
- **Citation:**
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/map.md:L90 "The `map_hash_generator` node of the `autoware_map_loader` package identifies the loaded map for applications outside Autoware."
  - autoware_core@1.10.0:map/autoware_map_loader/script/map_hash_generator:L43 "self.pub = self.create_publisher(MapHash, \"/api/autoware/get/map/info/hash\", qos_profile)", L46-L47 "self.srv = self.create_service(" "GetTextFile, \"/api/autoware/get/map/lanelet/xml\", self.on_get_lanelet_xml"
- **Status:** adopted

### AWF-MAP-009 — the only map monitors check that each map arrived once
- **Class:** 1 (AWF)
- **Applies to:** autoware_map_launch/launch/lanelet2_map_loader.contract.yaml, autoware_map_launch/launch/pointcloud_map_loader.contract.yaml — headers (input of GAP-MAP-004)
- **Statement:** `component_state_monitor` runs a transient_local topic monitor on `/map/vector_map` and (not in the planning simulator) on `/map/pointcloud_map` with no rate and no timeout: it reports whether the latched message was received.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/component_state_monitor/topics.yaml:L6 "topic: /map/vector_map", L9 "transient_local: true", L12 "timeout: 0.0", L15 "mode: [online, logging_simulation]", L19 "topic: /map/pointcloud_map"
- **Status:** adopted

### AWF-MAP-010 — the point cloud cell metadata has no subscriber in the launch tree
- **Class:** 1 (AWF)
- **Applies to:** autoware_map_launch/launch/pointcloud_map_loader.contract.yaml — deviations (topics./map/pointcloud_map_metadata)
- **Statement:** pointcloud_map_loader always latches /map/pointcloud_map_metadata. Its only subscriber in Autoware 2.1.0 is elevation_map_loader, which subscribes input/pointcloud_map_metadata only with use_sequential_load. The planning simulator starts elevation_map_loader only with perception/enable_elevation_map (false), and then neither sets use_sequential_load nor remaps that input to /map; autoware.launch.xml does not start it. The topic is read by nobody; the code comment calls it a liveness signal "for the map module to monitor", but the topic monitors watch /map/pointcloud_map, not the metadata (AWF-MAP-009).
- **Citation:**
  - autoware_core@1.10.0:map/autoware_map_loader/src/pointcloud_map_loader/pointcloud_map_loader_node.cpp:L96-L100 "pub_metadata_ = create_publisher<autoware_map_msgs::msg::PointCloudMapMetaData>(" "\"output/pointcloud_map_metadata\", durable_qos);"
  - autoware_universe@0.53.2:perception/autoware_elevation_map_loader/src/elevation_map_loader_node.cpp:L103-L108 "if (use_sequential_load) {" "\"input/pointcloud_map_metadata\", durable_qos,"
  - autoware_launch@0.53.0:autoware_launch/launch/planning_simulator/perception_simulation.launch.xml:L14 "<arg name=\"perception/enable_elevation_map\" default=\"false\" description=\"enable elevation map loader\"/>", L135-L147
- **Status:** adopted (kept as a deviation: a dead output)

### AWF-MAP-011 — the whole point cloud map is read by RViz and, outside the planning simulator, by its topic monitor
- **Class:** 1 (AWF)
- **Applies to:** autoware_map_launch/launch/pointcloud_map_loader.contract.yaml — topics./map/pointcloud_map (external: sub)
- **Statement:** The latched `/map/pointcloud_map` is displayed by RViz (autoware.rviz subscribes it reliable, transient_local) in both trees; the only node subscriber, the component_state_monitor topic monitor, runs in online and logging_simulation only (AWF-MAP-009). In the planning simulator RViz, which has no contract, is its only reader, so the subscriber side is marked external; in the vehicle tree the monitor's declared subscription takes precedence over the mark.
- **Citation:**
  - autoware_launch@0.53.0:autoware_launch/rviz/autoware.rviz:L321-L324 "Durability Policy: Transient Local" ... "Value: /map/pointcloud_map"
  - autoware_launch@0.53.0:autoware_launch/config/system/component_state_monitor/topics.yaml:L19 "topic: /map/pointcloud_map"
- **Status:** adopted

## Class 2 — missing from AWF

### GAP-MAP-001 — a differential map request is answered within half the map margin at the ODD speed
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_map_launch/launch/pointcloud_map_loader.contract.yaml — nodes.pointcloud_map_loader.srv.get_differential_pcd_map.max_response
- **Statement:** The point cloud map loader answers a differential request within `map_margin × 0.5 / odd_speed`, with `map_margin` = NDT `map_radius` − `lidar_radius` − `update_distance` = 150 − 100 − 20 = 30 m and `odd_speed` the deployment's `max_vel`: 3.6 s at Autoware's sample 4.17 m/s, 0.9 s at 16.7 m/s (60 km/h).
- **Reason:** NDT asks for a new disc once it has moved `update_distance` from the last one (AWF-MAP-006); from then on its scans, `lidar_radius` long, stay inside the disc it already holds for another `map_radius` − `lidar_radius` − `update_distance` = 30 m. A response later than 30 m / `odd_speed` lets NDT match against a map with missing cells at its scan edge (fewer matched points, a lower score, in the end a lost pose); nothing reports it, because NDT waits without bound (AWF-LOC-014). Half the margin is the server's: the other half covers the client's 1 s timer phase (4.2 m at 4.17 m/s), a partial request queued ahead on the single thread (GAP-MAP-002, AWF-MAP-005) and the transfer. The compare-map filter (10 m threshold, 150 m disc, AWF-MAP-006) leaves a wider margin and does not bind. Read from `odd_speed`, the bound tightens by the deployment's parameters alone. It is the server's share of GAP-LOC-008's 30 m / `odd_speed` − 1 s.
- **Inputs:** AWF-MAP-005, AWF-MAP-006, AWF-SYS-037, GAP-LOC-008
- **Status:** proposed (confirm with `play_launch measure` on the deployment's divided map and storage)
- **Autoware 2.1.0 meets it:** unknown — measure (each request reads its cells from disk in the callback with no deadline; the time depends on cell size, the number of new cells and the storage, and a queued partial request adds its own)

### GAP-MAP-002 — a partial map request is answered within 1 s
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_map_launch/launch/pointcloud_map_loader.contract.yaml — nodes.pointcloud_map_loader.srv.get_partial_pcd_map.max_response
- **Statement:** The point cloud map loader answers a partial request within 1 s.
- **Reason:** The only partial client is the pose initializer, off the run-time path (GAP-LOC-012), and it blocks without a timeout (AWF-LOC-026). But the partial and differential services share one thread (AWF-MAP-005): a re-initialization while driving (the AD API allows it) puts a 50 m partial load (AWF-MAP-006) ahead of NDT's differential request, and its whole service time is added to GAP-MAP-001's. 1 s keeps that addition within the 1.8 s half of the margin GAP-MAP-001 leaves to everything but the server, at the sample ODD.
- **Inputs:** AWF-MAP-005, AWF-MAP-006, GAP-MAP-001
- **Status:** proposed (confirm with `play_launch measure`)
- **Autoware 2.1.0 meets it:** unknown — measure (a 50 m disc on 20 m cells is about 25 cells read from disk in the callback; no deadline)

### GAP-MAP-003 — the vector map and the projector info stay latched for every subscriber
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_map_launch/launch/lanelet2_map_loader.contract.yaml — topics./map/vector_map.qos; autoware_map_projection_loader/launch/map_projection_loader.contract.yaml — topics./map/map_projector_info.qos
- **Statement:** `/map/vector_map` and `/map/map_projector_info` are reliable, transient_local, depth 1 at the publisher, and every subscriber requests reliable and transient_local.
- **Reason:** Each is published once (AWF-MAP-003). A volatile subscriber, or one that starts or restarts after the publication, never receives it and waits forever without a diagnostic: the lanelet filter then removes no object (AWF-PER-007), map_based_prediction publishes nothing (AWF-PER-012), the Lanelet2 loader never loads the vector map (AWF-MAP-004). AWF documents the durability of the vector map (AWF-MAP-002) but states no rule for its subscribers.
- **Inputs:** AWF-MAP-002, AWF-MAP-003
- **Status:** adopted
- **Autoware 2.1.0 meets it:** yes — every 2.1.0 subscriber of either topic found in the sources requests `transient_local` (the perception, planning, control and simulator nodes in autoware.launch.xml and planning_simulator.launch.xml); `play_launch check` re-checks it on each contract change

### GAP-MAP-004 — a map that does not load is a fault before engagement
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_map_launch/launch/lanelet2_map_loader.contract.yaml — header (for the system contract's modes); autoware_map_launch/launch/pointcloud_map_loader.contract.yaml — header
- **Statement:** AUTONOMOUS is unavailable until `/map/vector_map` (and, where the deployment localizes on it, the point cloud map metadata) has been received, and a vector-map load error raises an ERROR diagnostic that reaches the diagnostic graph, not only a log line.
- **Reason:** The Lanelet2 loader logs a recoverable load error and waits for a projector info that is never published again (AWF-MAP-004, AWF-MAP-003), so a bad map file leaves the system without a vector map; the only detector is a received-once topic monitor (AWF-MAP-009), which says the map is missing but not why, and none on the point cloud services. Planning, prediction and traffic-light recognition all need the vector map; engaging without it must be impossible.
- **Inputs:** AWF-MAP-003, AWF-MAP-004, AWF-MAP-009
- **Status:** proposed (system contract)
- **Autoware 2.1.0 meets it:** partly — the vector-map topic monitor exists (topics.yaml L6) but the loader's own error is a log line only, and nothing checks that the point cloud services answer

### GAP-MAP-005 — a cell that fails to load is left out of the answer and reported
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_map_launch/launch/pointcloud_map_loader.contract.yaml — nodes.pointcloud_map_loader.srv (comment)
- **Statement:** When a PCD cell cannot be read, the partial and differential services leave that cell out of `new_pointcloud_with_ids` (so the client asks for it again) and raise an ERROR diagnostic.
- **Reason:** Today the cell is returned with an empty cloud and its ID, and the error is a WARN log (AWF-MAP-005, Findings 1). The client stores the ID among its cached cells, and the differential plan never sends a cached ID again: the hole in NDT's map is permanent until the vehicle drives away from the cell, and nothing reports it.
- **Inputs:** AWF-MAP-005
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — utils.cpp L123-L127 returns the empty cloud with its ID; the services return the response as complete; a code change in the loader is needed (not expressible as a contract key: no grammar for an answer's content)

## Class 3 — recommended

### REC-MAP-001 — serve dynamic loading from memory
- **Class:** 3 (recommended)
- **Applies to:** autoware_map_launch/launch/pointcloud_map_loader.contract.yaml — header
- **Statement:** Keep the divided point cloud map's cells in memory (or in a bounded cache ahead of the vehicle) so that a service answer is a copy, not a disk read.
- **Reason:** A disk read in the callback (AWF-MAP-005) makes GAP-MAP-001's response time depend on the storage, the page cache and whatever else uses the disk (a rosbag recorder); the bound can then be measured but not guaranteed. A copy of ~10 cells of 20 m is bounded by memory bandwidth.
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — every request calls pcl::io::loadPCDFile per cell (utils.cpp L123); a cache needs a code change

### REC-MAP-002 — give each point cloud service its own callback group
- **Class:** 3 (recommended)
- **Applies to:** autoware_map_launch/launch/pointcloud_map_loader.contract.yaml — nodes.pointcloud_map_loader (comment at concurrency)
- **Statement:** Run the differential service in its own callback group on a multi-threaded executor, apart from the partial and selected services.
- **Reason:** On one thread (AWF-MAP-005) an initialization request (partial) delays NDT's and the compare-map filter's run-time requests (differential) by its whole service time; GAP-MAP-002 only bounds the delay, separate groups remove it.
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — CMakeLists.txt L37 registers the node with SingleThreadedExecutor and the services use the default group

### REC-MAP-003 — the RViz and API map nodes are low criticality
- **Class:** 3 (recommended)
- **Applies to:** nodes.{lanelet2_map_visualization,vector_map_tf_generator,map_hash_generator}.criticality: low in autoware_map_launch/launch/{lanelet2_map_loader,vector_map_tf_generator,map_hash_generator}.contract.yaml
- **Statement:** Schedule the map visualization, the viewer TF generator and the map hash generator at low criticality.
- **Reason:** They feed only RViz (AWF-MAP-007) or applications outside Autoware (AWF-MAP-008); each runs once at start. The scheduler mapper takes `criticality` on a node no hazard reaches as its input, and without it these nodes compete at the default level with the run-time path at start, when the Lanelet2 loader and the planners also parse the map.
- **Status:** proposed
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

### REC-MAP-004 — dynamic-loading clients keep one request in flight and move on only when it succeeded
- **Class:** 3 (recommended)
- **Applies to:** autoware_map_launch/launch/pointcloud_map_loader.contract.yaml — header (a requirement on the clients: autoware_perception_launch/launch/pointcloud_map_filter.contract.yaml, autoware_ndt_scan_matcher/launch/ndt_scan_matcher.contract.yaml)
- **Statement:** A client sends a new differential request only when the previous one has been answered, and records the position of the last update only when the answer arrived.
- **Reason:** The compare-map filter records the position when it sends (Findings 3): after a failed or lost answer it does not ask again until it has moved another 10 m, and behind a slow server its requests queue up on the server's single thread, each carrying `cached_ids` that are already stale.
- **Status:** proposed
- **Autoware 2.1.0 meets it:** partly — NDT blocks in its timer until the answer arrives (one in flight); the compare-map filter neither guards a pending request nor waits for success (voxel_grid_map_loader.cpp L516-L517)

## Findings

Autoware 2.1.0 defects found while extracting this register, with the evidence lines, for
filing as C-finding issues.

1. **A PCD cell that fails to load is served as an empty, valid cell, and never sent again.**
   autoware_core@1.10.0:map/autoware_map_loader/src/pointcloud_map_loader/utils.cpp:L123-L127
   "if (pcl::io::loadPCDFile(path, pcd) == -1 && on_error) {" ... "pointcloud_map_cell_with_id.pointcloud = pcd;"
   (the error is a WARN, pointcloud_map_loader_node.cpp L86-L88 "RCLCPP_WARN_STREAM(get_logger(), msg);"); the differential
   plan skips every ID the client already holds,
   autoware_core@1.10.0:map/autoware_map_loader/src/pointcloud_map_loader/differential_map_loader.cpp:L66-L71
   "const auto id_in_cached_list = std::find(cached_ids.begin(), cached_ids.end(), map_id);".
   Consequence: a transient read error leaves a permanent hole in NDT's map. GAP-MAP-005.
2. **A vector map that fails to load is never retried and only logged.** The loader "waits for
   valid input" (autoware_core@1.10.0:map/autoware_map_loader/src/lanelet2_map_loader/lanelet2_map_loader_node.cpp:L85-L88
   "// Here recoverable, so I log and wait for valid input") on a topic published exactly once
   (autoware_core@1.10.0:map/autoware_map_projection_loader/src/map_projection_loader_node.cpp:L46 "publisher_->publish(std::move(output));",
   in the constructor). No diagnostic is raised; the received-once topic monitor is the only
   detector (autoware_launch@0.53.0:autoware_launch/config/system/component_state_monitor/topics.yaml:L12 "timeout: 0.0"). GAP-MAP-004.
3. **The compare-map filter forgets a failed map update.** It records the update position when it
   sends, not when the answer arrives
   (autoware_universe@0.53.2:perception/autoware_compare_map_segmentation/lib/voxel_grid_map_loader.cpp:L516-L517
   "request_update_map(current_position.value());" "last_updated_position_ = current_position;"),
   and sends asynchronously with no pending-request guard (L556 "map_update_client_->async_send_request(request, callback);");
   a failed answer is only logged in the callback. After a lost answer the map is not re-requested
   until the vehicle has moved another 10 m. REC-MAP-004.
4. **The run-time map service shares one thread and the disk with the initialization one.**
   autoware_core@1.10.0:map/autoware_map_loader/CMakeLists.txt:L37 "ROS2_EXECUTOR SingleThreadedExecutor" with every service
   in the default callback group (pointcloud_map_loader_node.cpp L106-L131), each reading its cells from
   disk in the callback (utils.cpp L123). No service has a deadline and no client but the
   compare-map filter has a timeout. GAP-MAP-001, GAP-MAP-002, REC-MAP-001, REC-MAP-002.
5. **The interface spec names a point cloud map topic nothing publishes.**
   autoware_core@1.10.0:common/autoware_component_interface_specs/include/autoware/component_interface_specs/map.hpp:L45
   "static constexpr char name[] = \"/map/point_cloud_map\";" while the launch publishes
   `/map/pointcloud_map`
   (autoware_launch@0.53.0:autoware_universe_launch/autoware_map_launch/launch/map_loader/pointcloud_map_loader.launch.xml:L18
   "<remap from=\"output/pointcloud_map\" to=\"pointcloud_map\"/>", namespace /map) and the
   interface page documents `/map/pointcloud_map`
   (autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/map.md:L37). A consumer built on
   the spec subscribes to a topic with no publisher.
6. **The viewer TF is NaN for a map without points.**
   autoware_universe@0.53.2:map/autoware_map_tf_generator/src/vector_map_tf_generator_node.cpp:L73-L74
   "const double coordinate_x =" "std::accumulate(points_x.begin(), points_x.end(), 0.0) / static_cast<double>(points_x.size());"
   divides by zero points. RViz only (AWF-MAP-007); listed for completeness.
7. **The 2.1.0 map design page names the wrong release.**
   autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/map/index.md:L68 "No node in Autoware 2.0.0 uses them."
   (the vector map parts) — a documentation defect only.
8. **The planning simulator's elevation map loader can never read the cell metadata.**
   autoware_launch@0.53.0:autoware_launch/launch/planning_simulator/perception_simulation.launch.xml:L137-L146 remaps
   input/pointcloud_map and input/vector_map but not input/pointcloud_map_metadata (the package's own launch does,
   autoware_universe@0.53.2:perception/autoware_elevation_map_loader/launch/elevation_map_loader.launch.xml:L13), and sets no
   use_sequential_load; the selected-map service it would call is off (enable_selected_load: false). With nothing else
   subscribing, /map/pointcloud_map_metadata is a dead output (AWF-MAP-010).
