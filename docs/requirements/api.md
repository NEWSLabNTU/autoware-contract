# AD API requirements register (API)

Requirements behind the AD API contracts of Autoware 2.1.0 (autoware_universe 0.53.2,
autoware_core 1.10.0, autoware_launch 0.53.0): the twenty nodes of
\`autoware_default_adapi_universe/launch/default_adapi.contract.yaml\` (/adapi/node/*, one
component_container_mt) and the two RViz adaptors of
\`autoware_adapi_adaptors/launch/rviz_adaptors.contract.yaml\`. Tags follow
[docs/provenance.md](../provenance.md); citation names and versions are those of
[docs/sources.md](../sources.md). Every line number was re-read in
\`~/repos/autoware/2.1.0-ws/src\` and the documentation checkout at \`e4a457b\`.

The application (FMS, HMI, remote operation) is outside the launch tree. The contracts mark
every /api topic Autoware publishes \`external: sub\`, every /api topic it reads
\`external: pub\` and every /api service \`external: client\`; what the API promises the
application (rate, latching, response time) is written on Autoware's side.

The fail-safe and MRM behaviour behind the API is registered in
[system.md](system.md) and reused here: the DELEGATE request removes the modes (AWF-SYS-034),
the handler runs at 10 Hz (AWF-SYS-001) and decides within 140 ms of a changed availability
(GAP-SYS-007), MRM starts only under AUTONOMOUS control (AWF-SYS-009), and
/api/operation_mode/state is read volatile by mrm_handler (AWF-SYS-036, REC-SYS-004). The
per-hop delivery bound is the deployment's, per hop class (GAP-PLT-004; the sample writes an unsourced 10 ms for each class).

## Class 1 — documented by Autoware

### AWF-API-001 — AD API communication methods and their QoS
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — every pub on an /api topic (qos, aperiodic); rviz_adaptors.contract.yaml — routing_adaptor_node.sub.route_state.qos
- **Statement:** A notification is a reliable, transient_local topic (depth 1) published when the data changes; a reliable stream is reliable and volatile; a realtime stream is best_effort and volatile; a function call is a service. The AD API spec headers give each /api topic its method's QoS, depth 1.
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/index.md:L77-L78 "Notification is used to process data that changes with some event, typically a callback. Streams handle continuously changing data.", L83 "| Notification         | Topic (reliable, transient_local) | MQTT (QoS=2, retain)    |", L84 "| Reliable Stream      | Topic (reliable, volatile)        | MQTT (QoS=2)            |", L85 "| Realtime Stream      | Topic (best_effort, volatile)     | MQTT (QoS=0)            |"; specs: autoware_core@1.10.0:api/autoware_adapi_specs/include/autoware/adapi_specs/operation_mode.hpp:L66-L68, fail_safe.hpp:L38-L40, L53-L55, routing.hpp:L63-L65, L72-L74, localization.hpp:L36-L38, motion.hpp:L36-L38, planning.hpp:L30-L32, L39-L41, perception.hpp:L29-L31, vehicle.hpp:L35-L37 "static constexpr auto reliability = RMW_QOS_POLICY_RELIABILITY_BEST_EFFORT;", L44-L46, L53-L55, L80-L82, control.hpp:L33-L34
- **Status:** adopted

### AWF-API-002 — Autoware's heartbeat: 10 Hz, best effort, depth 10
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.heartbeat.pub.heartbeat.{qos,min_rate}, paths.on_timer.trigger
- **Statement:** /adapi/node/heartbeat publishes /api/system/heartbeat from a 10 Hz timer with a stamp and a sequence number wrapping at 65535; the topic is best_effort, volatile, depth 10.
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/list/api/system/heartbeat.md:L16 "The heartbeat frequency is 10 Hz."; autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/heartbeat.md:L11 "Autoware publishes the heartbeat at 10 Hz. The sequence number wraps at 65535."; autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/heartbeat.cpp:L36 "const auto period = rclcpp::Rate(10.0).period();"; autoware_core@1.10.0:api/autoware_adapi_specs/include/autoware/adapi_specs/system.hpp:L29 "static constexpr size_t depth = 10;", L30 "static constexpr auto reliability = RMW_QOS_POLICY_RELIABILITY_BEST_EFFORT;"
- **Status:** adopted

### AWF-API-003 — notifications are published on change only
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — pub.*.aperiodic of operation_mode.api_state, motion.api_state, vehicle_door.api_status (and the relays of AWF-API-008, AWF-API-014)
- **Statement:** The operation mode, motion and door status nodes compare the new state with the last one published (stamp ignored) and publish only on a difference. A timer that re-evaluates them is not a publication rate: the topics are aperiodic.
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/operation_mode.cpp:L153 "if (prev_state_ != state) {"; autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/motion.cpp:L109 "if (mapping.at(state_) != mapping.at(state)) {"; autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/utils/topics.hpp:L38 "if (!prev || ignore(*prev) != ignore(curr)) {"
- **Status:** adopted

### AWF-API-004 — operation mode: 5 Hz re-evaluation, availability stored
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.operation_mode.sub.availability.{qos,sampled}, paths.on_timer.trigger
- **Statement:** /adapi/node/operation_mode subscribes /system/operation_mode/availability with QoS(1); the callback only stores the four flags. A 5 Hz timer and every /system/operation_mode/state message re-evaluate the API state (component flags AND availability) and publish it when it changed. A change request to an unavailable mode fails with ERROR_NOT_AVAILABLE without calling the component.
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/operation_mode.cpp:L43 "const auto qos = rclcpp::QoS(1);", L44-L49, L52-L53 "this, get_clock(), rclcpp::Rate(5.0).period(), std::bind(&OperationModeNode::on_timer, this));", L68-L76, L148-L151; autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/operation_mode.md:L41 "A change request to a mode that is not available fails with \`ERROR_NOT_AVAILABLE\`.", L43
- **Status:** adopted

### AWF-API-005 — the API relays its function calls with blocking calls and no timeout
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.{operation_mode,routing,localization,vehicle_door}.cli.*.call
- **Statement:** The operation mode, routing, localization and door services forward each request to the component's service and wait in the service callback for the response, with no timeout: Client::call without a timeout returns future.get(); the routing and localization conversions call future.get() directly; relay_service defaults its timeout to std::nullopt. Only an unready server is answered at once (SERVICE_UNREADY, or an empty response in routing and localization).
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/operation_mode.cpp:L79 "autoware::component_interface_utils::status::copy(cli_mode_->call(req), res);  // NOLINT", L120, L129; autoware_core@1.10.0:common/autoware_component_interface_utils/include/autoware/component_interface_utils/rclcpp/service_client.hpp:L114 "if (timeout) {", L120 "return future.get();"; autoware_core@1.10.0:api/autoware_default_adapi/src/utils/route_conversion.hpp:L63 "return convert_response(future.get()->status);"; autoware_core@1.10.0:api/autoware_default_adapi/src/utils/localization_conversion.hpp:L40 "return convert_response(future.get()->status);"; autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/vehicle_door.cpp:L101 "autoware::component_interface_utils::status::copy(cli_command_->call(req), res);"; autoware_core@1.10.0:common/autoware_component_interface_utils/include/autoware/component_interface_utils/rclcpp.hpp:L137 "interface_, [cli, timeout](auto req, auto res) { *res = *cli->call(req, timeout); }, group);"
- **Status:** adopted

### AWF-API-006 — component inputs use the component interface specs
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — sub.*.qos of the component inputs (operation mode state, MRM state, route, route state, initialization state, kinematic state, gate pause flags, objects, trajectory, vehicle status, control and actuation commands, door status, battery)
- **Statement:** The API nodes subscribe the component topics with the QoS of autoware_component_interface_specs (core) and its universe extension: depth 1, reliable, transient_local for states and routes, volatile for streams.
- **Citation:** autoware_core@1.10.0:common/autoware_component_interface_specs/include/autoware/component_interface_specs/system.hpp:L47-L49 "static constexpr auto durability = RMW_QOS_POLICY_DURABILITY_TRANSIENT_LOCAL;", L56-L58 "static constexpr auto durability = RMW_QOS_POLICY_DURABILITY_VOLATILE;"; planning.hpp:L55-L57, L64-L66, L73-L75; localization.hpp:L41-L43, L50-L52; control.hpp:L37-L39; perception.hpp:L34-L36; vehicle.hpp:L39-L41; map.hpp:L36-L38; autoware_universe@0.53.2:common/autoware_component_interface_specs_universe/include/autoware/component_interface_specs_universe/control.hpp:L49-L51, L64-L66, L73-L75; vehicle.hpp:L47-L49, L68-L70
- **Status:** adopted

### AWF-API-007 — MRM request: DELEGATE is a diagnostic error in every mode
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.mrm_request (pub.request_list, pub.diagnostics, paths.on_request)
- **Statement:** /adapi/node/mrm_request keeps one request per sender; while any sender requests DELEGATE its "delegate" diagnostic is ERROR. A request updates the diagnostic at once (force_update) and publishes the request list (transient_local). The diagnostic graph of autoware_launch links /adapi/mrm_request/delegate into the autonomous, local, remote and stop modes, so the request reaches the MRM handler through the aggregator and the availability (AWF-SYS-034).
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/mrm_request.cpp:L38-L44 "stat.summary(requested ? DiagnosticStatus::ERROR : DiagnosticStatus::OK, \"\");", L74-L76 "diagnostics_.force_update();"; autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/autoware-main.yaml:L72-L75 "- path: /adapi/mrm_request/delegate"; autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/fail-safe.md:L79-L80
- **Status:** adopted

### AWF-API-008 — fail-safe: MRM state relayed on change, descriptions from parameters
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.fail_safe
- **Statement:** /adapi/node/fail_safe relays /system/fail_safe/mrm_state to /api/fail_safe/mrm_state (transient_local) only when a field other than the stamp changed; the MRM descriptions are read from the mrm_descriptions parameters at start.
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/fail_safe.cpp:L64-L67 "if (prev_state_ != *msg) {"; autoware_universe@0.53.2:system/autoware_default_adapi_universe/config/default_adapi.param.yaml:L41-L49
- **Status:** adopted

### AWF-API-009 — motion: 10 Hz, asynchronous pause, accept-start off
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.motion (sub.kinematic_state.sampled, cli.set_pause, paths.on_timer.trigger)
- **Statement:** /adapi/node/motion evaluates the motion state on a 10 Hz timer and on each gate pause flag; it asks the gate to pause or resume with an asynchronous call guarded by an in-flight flag that only the response clears. require_accept_start is false, so STOPPED goes to MOVING without the accept_start API.
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/motion.cpp:L45 "rclcpp::Rate rate(10);", L131-L136 "cli_set_pause_->async_send_request(req, [this](auto) { is_calling_set_pause_ = false; });"; autoware_universe@0.53.2:system/autoware_default_adapi_universe/config/default_adapi.param.yaml:L13 "require_accept_start: false"; autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/motion.md:L21
- **Status:** adopted

### AWF-API-010 — legacy AutowareState at update_rate 10 Hz
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.autoware_state
- **Statement:** /adapi/node/autoware_state publishes /autoware/state (depth 1) on every tick of its update_rate = 10 Hz timer, from the component launch states (transient_local, stored by callbacks) and the localization, routing and operation mode API states (polling subscriptions read on the tick). /autoware/shutdown only sets the state to FINALIZING.
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/config/default_adapi.param.yaml:L9 "update_rate: 10.0"; autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/compatibility/autoware_state.cpp:L33 "const auto qos = rclcpp::QoS(1).transient_local();", L40 "pub_autoware_state_ = create_publisher<AutowareState>(\"/autoware/state\", 1);", L46-L52, L62-L68, L109-L111, L155-L158
- **Status:** adopted

### AWF-API-011 — vehicle status: 10 Hz polling, best-effort streams
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.vehicle_status
- **Statement:** /adapi/node/vehicle_status reads eight polling subscriptions on a 10 Hz timer and publishes /api/vehicle/kinematics and /api/vehicle/status once each input has arrived at least once; the status message is stamped with now(), the kinematics keep the localization header.
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/vehicle_status.cpp:L73-L80, L82 "const auto rate = rclcpp::Rate(10);", L99, L132-L138 "vehicle_status.stamp = now();", L150-L157
- **Status:** adopted

### AWF-API-012 — vehicle metrics every 10 s
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.vehicle_metrics
- **Statement:** /adapi/node/vehicle_metrics publishes /api/vehicle/metrics on every tick of its update_rate = 0.1 Hz timer; the battery callback only stores the message.
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/config/default_adapi.param.yaml:L22 "update_rate: 0.1"; autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/list/api/vehicle/metrics.md:L17 "The default implementation publishes this topic at the rate of its \`update_rate\` parameter, which is 0.1 Hz (once in 10 seconds) by default."; autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/vehicle_metrics.cpp:L29-L34, L44
- **Status:** adopted

### AWF-API-013 — planning factors: 29 inputs merged at 5 Hz
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.planning
- **Statement:** /adapi/node/planning subscribes 29 /planning/planning_factors/<module> topics with QoS(1), stores the last message of each, and on a 5 Hz timer merges them into /api/planning/velocity_factors and /api/planning/steering_factors (reliable streams), publishing both on every tick.
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/planning.cpp:L73-L80 "node->template create_subscription<T>(topics[index], rclcpp::QoS(1), callback(index)));", L215-L244, L254 "const auto rate = rclcpp::Rate(5);", L306-L307
- **Status:** adopted

### AWF-API-014 — event-driven relays and converters
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — paths relay/convert of fail_safe, routing, localization, perception, vehicle_command, diagnostics
- **Statement:** These nodes publish from the input callback, one output per input: routing (route state, route), localization (initialization state), perception (objects to DynamicObjectArray), vehicle_command (control and actuation commands to the four /api/control/command streams), diagnostics (graph struct and status).
- **Citation:** autoware_core@1.10.0:api/autoware_default_adapi/src/routing.cpp:L170-L171 "pub_state_->publish(conversion::convert_state(*msg));", L186; autoware_core@1.10.0:api/autoware_default_adapi/src/localization.cpp:L59-L62; autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/perception.cpp:L90 "pub_object_recognized_->publish(objects);"; vehicle_command.cpp:L32-L57; diagnostics.cpp:L82, L117
- **Status:** adopted

### AWF-API-015 — diagnostics reset waits at most 1 s
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.diagnostics.cli.graph_reset.timeout
- **Statement:** /api/system/diagnostics/reset is refused unless the MRM state is NORMAL or MRM_SUCCEEDED; it forwards to /diagnostics_graph/reset and waits at most 1 s (SERVICE_TIMEOUT).
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/diagnostics.cpp:L125-L131, L142 "if (future.wait_for(std::chrono::seconds(1)) != std::future_status::ready) {"
- **Status:** adopted

### AWF-API-016 — diagnostics and manual control QoS; manual commands created on select
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.diagnostics.{sub,pub}.*.qos, nodes.diagnostics.paths.on_reset.reads, nodes.{local,remote}.{sub,pub}
- **Statement:** The diagnostics node uses transient_local for the graph struct and best_effort for the status, in and out. Each manual control node publishes the /external/<mode>/* commands with QoS(1) and its mode status transient_local; its command subscriptions (best_effort streams, transient_local gear, turn indicators, hazard lights) are created only when a select request enables the pedals mode, and its operator heartbeat diagnostic warns after 1.0 s and errors after 2.0 s.
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/diagnostics.cpp:L29 "const auto qos_struct = rclcpp::QoS(1).transient_local();", L30 "const auto qos_status = rclcpp::QoS(1).best_effort();", L46-L48; autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/manual_control.cpp:L59-L70, L77-L81, L127-L133, L161-L224; autoware_universe@0.53.2:system/autoware_default_adapi_universe/config/default_adapi.param.yaml:L32 "diag_timeout_warn_duration: 1.0", L33 "diag_timeout_error_duration: 2.0"; autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/manual-control.md:L40
- **Status:** adopted

### AWF-API-017 — vehicle doors
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.vehicle_door
- **Statement:** /adapi/node/vehicle_door relays the door status on change and forwards commands and the layout to the vehicle; it refuses every command while Autoware control is disabled (check_autoware_control: true) and an opening command outside the stop mode. Its "state" diagnostic is ERROR while a door is open or the status unknown.
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/vehicle_door.cpp:L42-L63, L65-L73, L79-L100; autoware_universe@0.53.2:system/autoware_default_adapi_universe/config/default_adapi.param.yaml:L27 "check_autoware_control: true"; autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/vehicle-doors.md:L40-L41
- **Status:** adopted

### AWF-API-018 — routing: stop on arrival, clear refused in use, route diagnostic
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.routing
- **Statement:** /adapi/node/routing asks for the STOP mode (asynchronously, response not read) when the route arrives in autonomous mode; refuses clear_route while the vehicle moves in autonomous mode under Autoware control (stop checked over stop_check_duration = 1.0 s from /localization/kinematic_state); its "state" diagnostic is ERROR unless the route is SET, REROUTING or ARRIVED, and is the /autoware/planning/routing/state unit of the autonomous mode.
- **Citation:** autoware_core@1.10.0:api/autoware_default_adapi/src/routing.cpp:L61-L62, L117-L138, L140-L153 "cli_operation_mode_->async_send_request(req);", L156-L160, L174-L176, L195-L202; autoware_core@1.10.0:api/autoware_default_adapi/config/default_adapi.param.yaml:L9 "stop_check_duration: 1.0"; autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/planning.yaml:L28-L31; autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/routing.md:L31-L33
- **Status:** adopted

### AWF-API-019 — services answered from memory
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — srv vehicle_info.dimensions, interface.version, fail_safe.list_mrm_description, {local,remote}.list_mode
- **Statement:** These services answer from values fixed at start, with no call and no I/O.
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/vehicle_info.cpp:L39-L42; autoware_core@1.10.0:api/autoware_default_adapi/src/interface.cpp:L22-L28; autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/fail_safe.cpp:L71-L76; autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/manual_control.cpp:L97-L104
- **Status:** adopted

### AWF-API-020 — one multi-threaded container; callback groups
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — header, nodes.{localization,vehicle_door}.concurrency
- **Statement:** The twenty API nodes are composed into one component_container_mt. Each node's default callback group is mutually exclusive; the relay clients are in a second group (group_cli_) so a service callback can block on them; localization puts its initialize service, and vehicle_door its layout relay, in group_cli_.
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/launch/default_adapi.launch.py:L169 "executable=\"component_container_mt\","; autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/operation_mode.cpp:L30 "group_cli_ = create_callback_group(rclcpp::CallbackGroupType::MutuallyExclusive);", L39-L40; autoware_core@1.10.0:api/autoware_default_adapi/src/localization.cpp:L33-L34; autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/vehicle_door.cpp:L29-L31
- **Status:** adopted

### AWF-API-021 — RViz routing adaptor: goals merged over 0.4 s at 5 Hz
- **Class:** 1 (AWF)
- **Applies to:** rviz_adaptors.contract.yaml — nodes.routing_adaptor_node
- **Statement:** The routing adaptor stores RViz goals and checkpoints and, on a 5 Hz timer, sends one SetRoutePoints (after a ClearRoute if a route is set) once 0.4 s passed since the last input; calls are asynchronous and no new call is made while one is in flight. A reroute goal is sent at once with change_route_points.
- **Citation:** autoware_core@1.10.0:api/autoware_adapi_adaptors/src/routing_adaptor.cpp:L30-L37, L43-L44, L46 "const auto rate = rclcpp::Rate(5.0);", L54-L77, L105; autoware_core@1.10.0:api/autoware_adapi_adaptors/src/request_state_machine.hpp:L23-L26 "constexpr int g_waiting_count_from_last_request = 3;", L67-L69
- **Status:** adopted

### AWF-API-022 — RViz initial pose adaptor
- **Class:** 1 (AWF)
- **Applies to:** rviz_adaptors.contract.yaml — nodes.initial_pose_adaptor_node
- **Statement:** The initial pose adaptor fits the RViz pose's height to the map and sends /api/localization/initialize asynchronously without reading the response. With partial loading on (autoware_launch's map loader sets enable_partial_load: true), the height fitter requests the partial point cloud map in the subscription callback and waits for the response in a loop of 1 s waits with no bound.
- **Citation:** autoware_core@1.10.0:api/autoware_adapi_adaptors/src/initial_pose_adaptor.cpp:L38-L40, L47-L56 "cli_initialize_->async_send_request(req);"; autoware_core@1.10.0:map/autoware_map_height_fitter/src/map_height_fitter.cpp:L89-L92, L146-L154 "while (status != std::future_status::ready) {"; autoware_launch@0.53.0:autoware_universe_launch/autoware_map_config/config/pointcloud_map_loader.param.yaml:L18 "enable_partial_load: true"
- **Status:** adopted

### AWF-API-023 — diagnostic updater period 1.0 s
- **Class:** 1 (AWF)
- **Applies to:** default_adapi.contract.yaml — paths.diag_update.trigger of mrm_request, routing, localization, vehicle_door, local, remote
- **Statement:** The API nodes with a diagnostic updater publish /diagnostics every diagnostic_updater.period = 1.0 s (and mrm_request also on each request, AWF-API-007).
- **Citation:** autoware_universe@0.53.2:system/autoware_default_adapi_universe/config/default_adapi.param.yaml:L3-L4 "period: 1.0"; autoware_core@1.10.0:api/autoware_default_adapi/config/default_adapi.param.yaml:L4 "period: 1.0", L11 "period: 1.0"
- **Status:** adopted

### AWF-API-024 — legacy /api/autoware/get outputs are read outside the launch tree
- **Class:** 1 (AWF)
- **Applies to:** autoware_default_adapi_universe/launch/default_adapi.contract.yaml — topics./api/autoware/get/{emergency,map/info/hash}.external
- **Statement:** Two tier4_external_api topics under /api/autoware/get are published by nodes outside the AD API and read only outside the launch tree: the gate's external emergency state (/api/autoware/get/emergency), shown by RViz's AutowareStatePanel, and the map hash, which identifies the loaded map for applications outside Autoware (AWF-MAP-008). The only in-tree reader of the map hash, elevation_map_loader, runs only with perception/enable_elevation_map in the planning simulator (AWF-MAP-010).
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_launch/launch/command_gate/command_gate.launch.xml:L86 "<remap from=\"output/external_emergency\" to=\"/api/autoware/get/emergency\"/>"
  - autoware_universe@0.53.2:visualization/tier4_state_rviz_plugin/src/autoware_state_panel.cpp:L175-L176 "sub_emergency_ = raw_node_->create_subscription<tier4_external_api_msgs::msg::Emergency>(" "\"/api/autoware/get/emergency\", 10, std::bind(&AutowareStatePanel::onEmergencyStatus, this, _1));"
  - autoware_universe@0.53.2:perception/autoware_elevation_map_loader/src/elevation_map_loader_node.cpp:L98-L99 "sub_map_hash_ = create_subscription<tier4_external_api_msgs::msg::MapHash>(" "\"/api/autoware/get/map/info/hash\", durable_qos,"
- **Status:** adopted

## Class 2 — missing from AWF, added by us

### GAP-API-001 — operation mode change answered within 150 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.operation_mode.srv.{change_to_stop,change_to_autonomous,change_to_local,change_to_remote,enable_autoware_control,disable_autoware_control}.max_response
- **Statement:** Each of the six operation mode services answers within 150 ms of the request: accepted (the transition started), refused (ERROR_NOT_AVAILABLE, ERROR_IN_TRANSITION, NO_EFFECT) or SERVICE_TIMEOUT.
- **Reason:** The AD API defines these as function calls, "used for processing that requires immediate results" (autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/index.md:L76), but states no bound. An operator who engages or stops the vehicle, or an FMS that disengages it, acts on the answer; with none, the caller cannot tell a refused stop from a lost one. The API handler blocks on the transition manager with no timeout (AWF-API-005), and its group also runs the state relay and the 5 Hz timer (AWF-API-004), so a stalled call silently freezes /api/operation_mode/state as well. Derivation: request hop (the same_host class bound, GAP-PLT-004: 10 ms in the sample, unsourced) + the transition manager's one-thread wait behind its 10 Hz update path (100 ms deadline, GAP-CTL-020) + its handler (it starts the transition and answers at once, autoware_universe@0.53.2:control/autoware_operation_mode_transition_manager/src/node.cpp:L90-L100) + response hop (the same, 10 ms) + 2 ms API work = 124 ms, rounded up to 150 ms.
- **Inputs:** AWF-API-004, AWF-API-005, GAP-CTL-020, GAP-PLT-004
- **Status:** proposed
- **Autoware 2.1.0 meets it:** partly — met while the transition manager runs (it answers in its callback); with the manager stalled the call never returns (Client::call without a timeout, operation_mode.cpp L79/L120/L129); needs a timeout ≤ 130 ms answered with SERVICE_TIMEOUT (REC-API-001)

### GAP-API-002 — MRM request answered within 20 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.mrm_request.srv.send.max_response
- **Statement:** /api/fail_safe/mrm_request/send answers within 20 ms.
- **Reason:** An application that detects an abnormality and requests the MRM must know the request was taken, or retry or fall back to its own stop (for example the vehicle's emergency button). The handler is local bookkeeping (a map update, a forced diagnostic and a list publish, AWF-API-007); 20 ms covers the work, a wait behind the node's 1 s diagnostic timer and the hops.
- **Inputs:** AWF-API-007, GAP-PLT-004
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (no blocking call in the handler)

### GAP-API-003 — a DELEGATE request starts the MRM within 300 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/autoware.contract.yaml — event_chains.mrm_request_to_mrm_state.max_latency (at the root: its output, /system/fail_safe/mrm_state, is published by the system's MRM handler, outside the API scope)
- **Statement:** From a DELEGATE request on /api/fail_safe/mrm_request/send to /system/fail_safe/mrm_state reporting the MRM (MRM_OPERATING, with the OperateMrm request sent): at most 300 ms, while the vehicle is under AUTONOMOUS control (AWF-SYS-009).
- **Reason:** The request is how an application stops the vehicle; nothing bounds how long it takes. It reaches the handler only through the diagnostic graph: the forced /diagnostics message (AWF-API-007), the aggregator's 10 Hz tick (100 ms sampling, AWF-SYS-018), the converter (AWF-SYS-020) and the handler's 10 Hz tick and decision (140 ms, GAP-SYS-007): 10 + 100 + 5 + 10 + 140 = 265 ms, rounded up to 300 ms.
- **Inputs:** AWF-API-007, AWF-SYS-018, AWF-SYS-020, GAP-SYS-007, AWF-SYS-009
- **Checker (play_launch 6b8ca280, rlm v0.3.59):** the chain starts at the server's take of the request (an event chain's input may name a service, #121) and is judged in every tree: /adapi/node/mrm_request/on_request -> /system/aggregator_node/on_timer (+100 ms sampling) -> /system/converter_node/convert -> /system/mrm_handler/publish (+100 ms sampling), 224 ms, within 300 ms. The handler's publish half of onTimer is charged its own 10 ms; the decision it runs first in the same callback (40 ms, GAP-SYS-007) is on no path to mrm_state in the contract, so the 265 ms sum above stays the reference. Before rlm v0.3.59 the chain was `chain-unrouted` (play_launch 2b268667: "no contract node of its scope reads its input /api/fail_safe/mrm_request/send").
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (about 265 ms by parameter sum, 224 ms on the checker's route)

### GAP-API-004 — the application sends the operator heartbeat at 10 Hz
- **Class:** 2 (missing from AWF)
- **Applies to:** default_adapi.contract.yaml — topics./api/manual/{local,remote}/operator/heartbeat.rate
- **Statement:** While a manual control mode is selected, the application publishes /api/manual/<mode>/operator/heartbeat at least at 10 Hz.
- **Reason:** The AD API states no rate for the operator heartbeat (autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/list/api/manual/remote/operator/heartbeat.md states only the fields), yet the selector and converter judge the operator by its silence (the converter's 3.0 s heartbeat and 1.0 s pedals timeouts, AWF-CTL-041) and the manual node's own diagnostic warns at 1.0 s (AWF-API-016). Without a sending rate those timeouts cannot be dimensioned: a 1 Hz client trips the 1.0 s warning on every jitter. 10 Hz gives ten samples per 1.0 s timeout.
- **Inputs:** AWF-API-016, AWF-CTL-041, GAP-CTL-014
- **Status:** proposed (the operator client must be held to it)
- **Autoware 2.1.0 meets it:** n/a (application side; Autoware states no rate)

### GAP-API-005 — per-callback work budgets of the API nodes
- **Class:** 2 (missing from AWF)
- **Applies to:** default_adapi.contract.yaml — nodes.*.paths.*.max_latency
- **Statement:** Every API callback finishes within its budget: 1 ms for relays and timers that copy a small message, 2 ms for state evaluation and request handling (excluding the server's time on a blocking call), 5 ms for the route, object, diagnostic graph and planning factor conversions.
- **Reason:** The twenty nodes share one container's thread pool; without budgets the chain bounds below (GAP-API-001, GAP-API-006, GAP-API-007, GAP-API-008) have no terms and a slow converter (perception objects, the full diagnostic graph status) can delay the operation mode or MRM paths. The values are the sizes of the work in the code, to be confirmed by play_launch measure (#24).
- **Inputs:** AWF-API-020
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure

### GAP-API-006 — state notifications reach the application within 20 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** default_adapi.contract.yaml — event_chains.{mrm_state_to_api,operation_mode_state_to_api,route_state_to_api,localization_state_to_api}.max_latency
- **Statement:** A change of the MRM state, operation mode state, route state or localization initialization state appears on its /api topic within 20 ms.
- **Reason:** The application reacts to these notifications: an HMI announces the MRM to passengers, a remote operator takes over on MRM_OPERATING, an FMS dispatches on ARRIVED. The relays are event-driven (AWF-API-008, AWF-API-014), so one relay (2 ms, GAP-API-005) and one hop at the same_host class bound (GAP-PLT-004; 10 ms in the sample, unsourced) suffice; 20 ms leaves room for the container's other callbacks.
- **Inputs:** AWF-API-008, AWF-API-014, GAP-API-005, GAP-PLT-004
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (event-driven in the code)

### GAP-API-007 — a lost mode is shown within 250 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** default_adapi.contract.yaml — event_chains.availability_to_api.max_latency
- **Statement:** A change of /system/operation_mode/availability appears in the availability flags of /api/operation_mode/state within 250 ms.
- **Reason:** The flags tell the operator whether the vehicle can be engaged or is about to start an MRM; the availability callback only stores the flags and the 5 Hz timer publishes them (AWF-API-004): 200 ms sampling + 2 ms + one hop at the same_host class bound (GAP-PLT-004; 10 ms in the sample, unsourced), rounded up to 250 ms.
- **Inputs:** AWF-API-004, GAP-API-005, GAP-PLT-004
- **Status:** proposed
- **Autoware 2.1.0 meets it:** yes — by the 5 Hz timer (about 212 ms by parameter sum), not measured

### GAP-API-008 — an operator command through the API reaches the gate input within 5 ms plus its linked hop
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/autoware.contract.yaml — event_chains.operator_pedals_to_gate.max_latency = 5 ms + hop_same_host (15 ms in the sample)
- **Statement:** A pedals command on /api/manual/<mode>/command/pedals reaches /external/selected/control_cmd within 5 ms + the same_host hop into the converter (15 ms at the sample deployment).
- **Reason:** Remote and local manual driving close the loop through the operator; the external command unit has 4 ms of compute (GAP-CTL-019) from /external/<mode>/pedals_cmd. The API relay (1 ms) is added in front, and of the hops the chain crosses those that name a link come from the deployment (GAP-PLT-004, #131): only the same_host hop into the converter; the hop into the selector names none, as in GAP-CTL-019. The 10 ms first written held 1 ms per hop and rounding, with no source. A slower API path adds dead time the operator feels as lag. No tree judges this chain today (no diagnostic in any of the four checks).
- **Inputs:** GAP-CTL-019, GAP-API-005
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (event-driven relays)

## Class 3 — recommended

### REC-API-001 — bound every relay call and answer SERVICE_TIMEOUT
- **Class:** 3 (recommended)
- **Applies to:** default_adapi.contract.yaml — nodes.{operation_mode,routing,localization,vehicle_door}.cli
- **Statement:** Give every blocking relay call a timeout below the service's response bound (operation mode ≤ 130 ms, routing ≤ 900 ms) and answer SERVICE_TIMEOUT when it passes, as the diagnostics reset already does (AWF-API-015). Answer SERVICE_UNREADY, not an empty response, when the component's server is not ready.
- **Reason:** Client::call supports a timeout (service_client.hpp L114) that no API node passes (AWF-API-005); a stalled component then blocks the API callback forever, and the routing and localization handlers return an unset status when the server is not ready (routing.cpp L204-L207, L219-L222, L234-L237, L249-L252, L264-L267; localization.cpp L69-L72).
- **Inputs:** AWF-API-005, AWF-API-015
- **Status:** proposed (upstream change)
- **Autoware 2.1.0 meets it:** no — no relay call passes a timeout

### REC-API-002 — keep the state relay out of the service handlers' group
- **Class:** 3 (recommended)
- **Applies to:** default_adapi.contract.yaml — nodes.operation_mode.paths
- **Statement:** Put the six operation mode services in their own callback group, apart from on_state and on_timer.
- **Reason:** All of them share the node's default mutually exclusive group (operation_mode.cpp L31-L38, L50-L53); one blocked change request stops /api/operation_mode/state, which the MRM handler, the collision detector and the lane departure checker read (AWF-SYS-036).
- **Inputs:** AWF-API-004, AWF-API-005
- **Status:** proposed (upstream change)
- **Autoware 2.1.0 meets it:** no — the services and the state paths share the default group

### REC-API-003 — make the heartbeat mean "Autoware is alive"
- **Class:** 3 (recommended)
- **Applies to:** default_adapi.contract.yaml — nodes.heartbeat
- **Statement:** Publish the heartbeat only while the diagnostic graph and the MRM state are fresh (for example, stop it when /system/fail_safe/mrm_state or /diagnostics_graph/status is older than 0.5 s), or carry their age in the message.
- **Reason:** The doc says the heartbeat checks "whether applications and Autoware are communicating properly" (autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/heartbeat.md:L9), but it is a bare timer with no input (heartbeat.cpp L26-L37): it keeps beating with the planning, control and MRM processes dead, as long as the API container runs.
- **Inputs:** AWF-API-002, AWF-SYS-033
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — the heartbeat has no input

### REC-API-004 — do not republish stale inputs as fresh
- **Class:** 3 (recommended)
- **Applies to:** default_adapi.contract.yaml — nodes.{vehicle_status,planning}
- **Statement:** Drop a polled vehicle status input, and a module's planning factors, when they are older than a few periods (for example 3 × 100 ms), and stamp /api/vehicle/status with the source time.
- **Reason:** vehicle_status keeps the last message of each input forever and publishes /api/vehicle/status stamped now() (vehicle_status.cpp L132-L138, L150-L157); planning keeps each module's last factor array forever (planning.cpp L73-L74, L179-L185), so a module that stops publishing leaves its STOP factor on the API.
- **Inputs:** AWF-API-011, AWF-API-013
- **Status:** proposed (upstream change)
- **Autoware 2.1.0 meets it:** no — no input is aged

### REC-API-005 — routing requests answered within 1 s
- **Class:** 3 (recommended)
- **Applies to:** default_adapi.contract.yaml — nodes.routing.srv.*.max_response
- **Statement:** The five routing services answer within 1 s.
- **Reason:** A function call requires immediate results (interfaces/index.md L76); route planning on the sample map takes well under a second, and an FMS that dispatches many vehicles cannot wait unboundedly on one (the call blocks with no timeout, AWF-API-005). A deployment with a large map sets its own bound.
- **Inputs:** AWF-API-005
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (no timeout in the relay)

### REC-API-006 — expire the in-flight flags
- **Class:** 3 (recommended)
- **Applies to:** default_adapi.contract.yaml — nodes.motion.cli.set_pause; rviz_adaptors.contract.yaml — nodes.routing_adaptor_node.cli
- **Statement:** Clear the motion node's is_calling_set_pause_ and the routing adaptor's calling_service_ after a timeout, not only on a response.
- **Reason:** A lost response leaves the flag set forever: the motion node then never asks the gate to pause or resume again (motion.cpp L131-L136), and the routing adaptor sends no further route (routing_adaptor.cpp L65-L67, L71-L73; request_state_machine.hpp L67-L69).
- **Inputs:** AWF-API-009, AWF-API-021
- **Status:** proposed (upstream change)
- **Autoware 2.1.0 meets it:** no — the flags are cleared only in the response callbacks

## Findings

Autoware 2.1.0 defects found while writing these contracts. Each has its evidence lines.

1. **No AD API relay call has a timeout.** The operation mode, routing, localization and door
   services block their callback on the component's service with no bound:
   autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/operation_mode.cpp:L79 "autoware::component_interface_utils::status::copy(cli_mode_->call(req), res);  // NOLINT" (also L120, L129);
   autoware_core@1.10.0:api/autoware_default_adapi/src/utils/route_conversion.hpp:L63 "return convert_response(future.get()->status);";
   autoware_core@1.10.0:api/autoware_default_adapi/src/utils/localization_conversion.hpp:L40;
   autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/vehicle_door.cpp:L101 and its layout relay (autoware_core@1.10.0:common/autoware_component_interface_utils/include/autoware/component_interface_utils/rclcpp.hpp:L131, \`timeout = std::nullopt\`).
   A stalled component leaves the application's function call unanswered (GAP-API-001, REC-API-001).
2. **A stalled operation mode request freezes /api/operation_mode/state.** The six handlers,
   on_state, the availability callback and the 5 Hz timer share the node's default mutually
   exclusive group (operation_mode.cpp:L33-L38, L50-L53); while one handler waits (Finding 1),
   the state that mrm_handler, the collision detector and the lane departure checker read is
   not updated (REC-API-002).
3. **Routing and localization return an unset status when the component is not ready.**
   autoware_core@1.10.0:api/autoware_default_adapi/src/routing.cpp:L204-L207 "RCLCPP_ERROR(get_logger(), \"Clear route service is not ready\");" then \`return;\` (also L219-L222,
   L234-L237, L249-L252, L264-L267) and localization.cpp:L69-L72: the response keeps its default
   status (success false, code 0, empty message) instead of SERVICE_UNREADY, which the
   operation mode node does send (service_client.hpp:L109-L110).
4. **The heartbeat does not show that Autoware is alive.** It is a bare 10 Hz timer with no
   input (heartbeat.cpp:L26-L37) while the documentation says it checks "whether applications
   and Autoware are communicating properly" (autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/heartbeat.md:L9).
   It keeps beating with planning, control and the MRM handler dead (REC-API-003).
5. **The AD API states no operator heartbeat rate**
   (autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/manual-control.md:L36 "The application needs to determine whether the operator is able to drive and send that information via the operator heartbeat API"),
   while Autoware times it out at 1.0 s (warning, L40) and 3.0 s (converter) (GAP-API-004).
6. **The manual control node's own operator heartbeat diagnostic reaches no mode.**
   manual_control.cpp:L49-L56 registers the "heartbeat" TimeoutDiag (warn 1.0 s, error 2.0 s),
   but no unit of autoware-main.yaml or its files uses /adapi/node/manual/*: the local and remote
   modes link only the selector's heartbeat and the converter's status
   (autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/control.yaml:L18-L28). The
   documented "Autoware will perform MRM" on a lost operator (manual-control.md:L37) therefore
   rests on the selector and converter timeouts, not on the 1.0/2.0 s it documents (L40).
7. **/api/vehicle/status republishes stale data as fresh.** Polled inputs are kept forever
   (vehicle_status.cpp:L150-L157) and the message is stamped now()
   (autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/vehicle_status.cpp:L138 "vehicle_status.stamp = now();"):
   a dead vehicle interface shows as a live 10 Hz stream (REC-API-004).
8. **Planning factors never expire.** Each module's last array is kept
   (planning.cpp:L73-L74) and merged on every tick (L179-L185); a module that stops publishing
   leaves its last STOP or SLOW_DOWN factor on /api/planning/velocity_factors (REC-API-004).
9. **In-flight flags are cleared only by a response.** motion.cpp:L131-L136
   (\`is_calling_set_pause_\`) and the RViz routing adaptor
   (autoware_core@1.10.0:api/autoware_adapi_adaptors/src/routing_adaptor.cpp:L65-L67, L71-L73);
   one lost response stops all later pause requests or routes (REC-API-006).
10. **The initial pose adaptor can block forever in its subscription callback.** The map height
    fitter loops on 1 s waits for the partial map with no bound
    (autoware_core@1.10.0:map/autoware_map_height_fitter/src/map_height_fitter.cpp:L148 "while (status != std::future_status::ready) {");
    a stalled map loader silently swallows every later RViz initial pose.
11. **The stop request on arrival is fire-and-forget.** routing.cpp:L150-L152 sends
    ChangeOperationMode(STOP) asynchronously and never reads the response; if the transition
    manager refuses it (for example ERROR_IN_TRANSITION, autoware_universe@0.53.2:control/autoware_operation_mode_transition_manager/src/node.cpp:L137-L139)
    nothing retries, and the vehicle stays in AUTONOMOUS with an ARRIVED route.
12. **Planning factor outputs (resolved by #116).** The API subscribes 29
    /planning/planning_factors/* topics (planning.cpp:L215-L244). The planning contracts now
    declare the 21 the default preset publishes (AWF-PLN-034, -035, -037); three names have no
    producer in 2.1.0 and are marked external (AWF-PLN-038); five belong to modules the default
    preset does not load and stay dangling (AWF-PLN-036).

## Tool issues

Found while writing these contracts (play_launch at rlm v0.3.48):

- **The reaction walk is exponential and wanders into the API (cause of #78; new here for the
  planning simulator).** \`walk_reaction_at\`
  (play_launch src/ros-launch-resolve/resolve/src/ros/manifest_loader.rs) enumerates every
  simple route from a hazard's guard to a sink to keep the longest, with no memoisation. The AD
  API adds publishers that the control loop samples (/api/operation_mode/state, read by
  mrm_handler, the control validator, the collision detector and the lane departure checker;
  /autoware/state, read by AEB and the gate) and request relays the walk can enter from a
  sampled timer (the RViz routing adaptor's 5 Hz timer to /api/routing/*, the motion node's
  set_pause). With them the planning-simulator check no longer finishes: baseline 85 s; each API
  node group alone 84 to 122 s; operation_mode alone 373 s; autoware_state alone over 400 s;
  every node but those two publishers wired, without the event chains, 513 s (exactly the four
  baseline errors, same fault-reaction times); the full set not finished in 40 min. The event
  chains add their own route searches (with the chains, the same subset ran past 20 min).
  Minimal repro: a guard, a ladder of K two-node diamonds (two relays per stage, both reading
  stage i and publishing stage i+1) and an emergency-stop sink, 2K + 3 nodes: K = 16 takes 2.9 s,
  18 5.7 s, 20 21 s, 22 67 s, 24 over 300 s (`play_launch check bringup.launch.xml` on a
  generated launch file and contract). The wandering also yields false call-unbounded-mrc and
  call-deadlock warnings: the emergency-stop route of fault_diagnosed and mrm_supervision_lost is
  charged through the routing API's blocking relays (default_adapi.contract.yaml routing.cli.*)
  and the RViz adaptor's calls, which no reaction triggers.
- **No spelling for a cached input read by a request handler.** `sampled: true` means "read by
  a timer path"; an input the code only stores for a service handler (routing, vehicle_door,
  diagnostics, manual control) is otherwise `state-consistency` (neither sampled nor a
  trigger), so it is written `sampled`, and the walk then also routes through the node's
  diagnostic timer.
