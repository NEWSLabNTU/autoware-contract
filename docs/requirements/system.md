# System subsystem requirements register (SYS)

Requirements behind the SYSTEM contracts of Autoware 2.1.0 (autoware_universe 0.53.2,
autoware_launch 0.53.0): the diagnostic graph aggregator and its availability converter,
the MRM handler and its two operators, the topic-liveness monitors, the supervisory checkers,
and the safety layer (capabilities, modes, hazards) in `tier4_system_launch/launch/system.contract.yaml`. Tags follow
[docs/provenance.md](../provenance.md); citation names and versions are those of
[docs/sources.md](../sources.md). Every line number was re-read in
`~/repos/autoware/2.1.0-ws/src` and the documentation checkout at `e4a457b`.

Autoware has no HARA, so every FTTI, integrity level and time budget below is class 2 and
proposed. The FTTIs and stop settles are not written as numbers: the contracts read the
deployment's planning and MRM parameters and the checker derives them (docs/odd.md). Numbers
quoted below are Autoware's sample configuration (planning `max_vel` 4.17 m/s, AWF-SYS-037).

## Class 1 — documented by Autoware

### AWF-SYS-001 — mrm_handler evaluates at 10 Hz
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — nodes.mrm_handler.paths.{decide,publish}.trigger, nodes.mrm_handler.sub.operation_mode_availability.sampled
- **Statement:** The MRM handler runs its decision and publishes its outputs on a timer of update_rate = 10 Hz.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/mrm_handler/mrm_handler.param.yaml:L18 "update_rate: 10"; autoware_universe@0.53.2:system/autoware_mrm_handler/schema/mrm_handler.schema.json:L11 "Timer callback period."; the availability callback only stores the message for the timer: autoware_universe@0.53.2:system/autoware_mrm_handler/src/mrm_handler/mrm_handler_core.cpp:L92-L93 "stamp_operation_mode_availability_ = this->now(); operation_mode_availability_ = msg;"
- **Status:** adopted

### AWF-SYS-002 — availability silent for 0.5 s gives an emergency stop
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — nodes.mrm_handler.sub.operation_mode_availability.max_outage
- **Statement:** If /system/operation_mode/availability is not received for more than timeout_operation_mode_availability (0.5 s), the handler selects EMERGENCY_STOP.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/mrm_handler/mrm_handler.param.yaml:L19 "timeout_operation_mode_availability: 0.5"; autoware_universe@0.53.2:system/autoware_mrm_handler/schema/mrm_handler.schema.json:L16 "cannot be received for more than `timeout_operation_mode_availability`, vehicle will make an emergency stop."; code autoware_universe@0.53.2:system/autoware_mrm_handler/src/mrm_handler/mrm_handler_core.cpp:L349-L361, L474-L475
- **Status:** adopted

### AWF-SYS-003 — OperateMrm waits at most 10 ms, then falls back to emergency stop
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — nodes.mrm_handler.cli.*.timeout, on_timeout
- **Statement:** Every OperateMrm call and cancel waits at most 0.01 s (future.wait_for in the timer callback); a failed or timed-out request makes the handler call EMERGENCY_STOP.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/mrm_handler/mrm_handler.param.yaml:L20 "timeout_call_mrm_behavior: 0.01", L21 "timeout_cancel_mrm_behavior: 0.01"; autoware_universe@0.53.2:system/autoware_mrm_handler/src/mrm_handler/mrm_handler_core.cpp:L295 "if (future.wait_for(duration) == std::future_status::ready) {", L229 "if (requestMrmBehavior(MrmState::EMERGENCY_STOP, CALL)) {"
- **Status:** adopted

### AWF-SYS-004 — comfortable stop on, pull over off
- **Class:** 1 (AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — modes.autonomous.fallback
- **Statement:** autoware_launch enables the comfortable stop and disables the pull over; the ladder is comfortable stop then emergency stop.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/mrm_handler/mrm_handler.param.yaml:L26 "use_comfortable_stop: true # {OVERRIDE}", L25 "use_pull_over: false"; autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/fail-safe.md:L57 "It uses only the comfortable stop and the emergency stop."
- **Status:** adopted

### AWF-SYS-005 — escalation is one way
- **Class:** 1 (AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — modes.autonomous.fallback
- **Statement:** MRM behaviours escalate from comfortable stop to emergency stop and never back.
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/fail-safe.md:L52 "it switches from a comfortable stop to an emergency stop, but not the other way around."; code autoware_universe@0.53.2:system/autoware_mrm_handler/src/mrm_handler/mrm_handler_core.cpp:L530-L543
- **Status:** adopted

### AWF-SYS-006 — meaning of the two levels
- **Class:** 1 (AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — modes.comfortable_stop, modes.emergency_stop
- **Statement:** Emergency stop stops immediately with as much deceleration as possible; comfortable stop stops quickly with a comfortable deceleration.
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/fail-safe.md:L62 "The vehicle will stop immediately with as much deceleration as possible.", L63 "The vehicle will stop quickly with a comfortable deceleration."
- **Status:** adopted

### AWF-SYS-007 — emergency stop profile: 30 Hz, -2.5 m/s^2, -1.5 m/s^3
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_emergency_stop_operator/launch/mrm_emergency_stop_operator.contract.yaml — nodes.mrm_emergency_stop_operator.paths.on_timer
- **Statement:** The emergency-stop operator publishes at 30 Hz a command ramping the acceleration to -2.5 m/s^2 with jerk -1.5 m/s^3.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/mrm_emergency_stop_operator/mrm_emergency_stop_operator.param.yaml:L16 "update_rate: 30", L17 "target_acceleration: -2.5", L18 "target_jerk: -1.5"; ramp autoware_universe@0.53.2:system/autoware_mrm_emergency_stop_operator/src/mrm_emergency_stop_operator_core.cpp:L220-L224
- **Status:** adopted

### AWF-SYS-008 — comfortable stop profile: 10 Hz status, -1.0 m/s^2, +/-0.3 m/s^3, max_velocity 0
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_comfortable_stop_operator/launch/mrm_comfortable_stop_operator.contract.yaml — nodes.mrm_comfortable_stop_operator.paths
- **Statement:** The comfortable-stop operator hands planning a velocity limit of 0 with min_acceleration -1.0 m/s^2 and jerk +/-0.3 m/s^3; its status timer runs at 10 Hz.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/mrm_comfortable_stop_operator/mrm_comfortable_stop_operator.param.yaml:L16 "update_rate: 10", L17 "min_acceleration: -1.0", L18 "max_jerk: 0.3", L19 "min_jerk: -0.3"; autoware_universe@0.53.2:system/autoware_mrm_comfortable_stop_operator/src/mrm_comfortable_stop_operator_core.cpp:L176 "velocity_limit->max_velocity = 0;"
- **Status:** adopted

### AWF-SYS-009 — MRM only under AUTONOMOUS control; success = standstill
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — header
- **Statement:** NORMAL goes to MRM_OPERATING only while the vehicle reports AUTONOMOUS control mode; MRM_OPERATING goes to MRM_SUCCEEDED when |odometry v| < 0.001 m/s.
- **Citation:** autoware_universe@0.53.2:system/autoware_mrm_handler/src/mrm_handler/mrm_handler_core.cpp:L435-L436 "if (is_control_mode_autonomous) { transitionTo(MrmState::MRM_OPERATING);", L552 "constexpr auto th_stopped_velocity = 0.001;"; autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/fail-safe.md:L41-L46
- **Status:** adopted

### AWF-SYS-010 — the gate is the switch point of the MRM
- **Class:** 1 (AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — modes.emergency_stop.commands
- **Statement:** The fail-safe module selects the MRM behaviour and switches the gate output to that command; /control/command/control_cmd is the final element.
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/fail-safe.md:L18 "The fail-safe module selects the behavior of MRM according to the abnormality and switches the gate output to that command."
- **Status:** adopted

### AWF-SYS-011 — availability subscription QoS depth 1
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — nodes.mrm_handler.sub.operation_mode_availability.qos
- **Statement:** mrm_handler subscribes the availability with rclcpp::QoS{1} (reliable, volatile).
- **Citation:** autoware_universe@0.53.2:system/autoware_mrm_handler/src/mrm_handler/mrm_handler_core.cpp:L48 "\"~/input/operation_mode_availability\", rclcpp::QoS{1},"
- **Status:** adopted

### AWF-SYS-012 — mrm_handler reads its other inputs by polling
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — nodes.mrm_handler.sub.* sampled
- **Statement:** Odometry, control mode, operator statuses, operation mode and gear are polling subscribers read in the timer; this was chosen to reduce callbacks.
- **Citation:** autoware_universe@0.53.2:system/autoware_mrm_handler/include/autoware/mrm_handler/mrm_handler_core.hpp:L86 "// Subscribers without callback"; https://github.com/autowarefoundation/autoware_universe/pull/7297 "change `emergency_handler` and `mrm_handler` to read topic by polling"
- **Status:** adopted

### AWF-SYS-013 — mrm_handler publishes every tick
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — nodes.mrm_handler.paths.publish
- **Statement:** mrm_state, turn indicators, hazard lights, gear and emergency holding are published on every timer tick once the inputs are ready.
- **Citation:** autoware_universe@0.53.2:system/autoware_mrm_handler/src/mrm_handler/mrm_handler_core.cpp:L379 "publishMrmState();" (L363-L384)
- **Status:** adopted

### AWF-SYS-014 — MultiThreadedExecutor with one callback group per OperateMrm client
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — nodes.mrm_handler.concurrency
- **Statement:** mrm_handler runs a MultiThreadedExecutor and gives each OperateMrm client its own MutuallyExclusive group, so the blocking wait in the timer can take the response; the decision and the publishing are one timer callback (written as the timer paths decide and publish, serialised).
- **Citation:** autoware_universe@0.53.2:system/autoware_mrm_handler/CMakeLists.txt:L14 "ROS2_EXECUTOR MultiThreadedExecutor"; autoware_universe@0.53.2:system/autoware_mrm_handler/src/mrm_handler/mrm_handler_core.cpp:L72-L75, L84-L86
- **Status:** adopted

### AWF-SYS-015 — emergency operator acts on its timer, not in the service
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_emergency_stop_operator/launch/mrm_emergency_stop_operator.contract.yaml — header
- **Statement:** The OperateMrm callback only sets OPERATING; the braking command is published by the 30 Hz timer.
- **Citation:** autoware_universe@0.53.2:system/autoware_mrm_emergency_stop_operator/src/mrm_emergency_stop_operator_core.cpp:L97-L99 "if (request->operate == true) { status_.state = MrmBehaviorStatus::OPERATING;", L185-L190
- **Status:** adopted

### AWF-SYS-016 — emergency operator caches the nominal command
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_emergency_stop_operator/launch/mrm_emergency_stop_operator.contract.yaml — nodes.mrm_emergency_stop_operator.sub.nominal_control_cmd
- **Statement:** While not OPERATING the operator stores every /control/command/control_cmd (depth 1) and re-publishes the last one on its timer; the ramp starts from it.
- **Citation:** autoware_universe@0.53.2:system/autoware_mrm_emergency_stop_operator/src/mrm_emergency_stop_operator_core.cpp:L35 "\"~/input/control/control_cmd\", 1,", L87-L89, L192 "publishControlCommand(prev_control_cmd_);"
- **Status:** adopted

### AWF-SYS-017 — comfortable operator publishes the limit in the service, transient_local
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_comfortable_stop_operator/launch/mrm_comfortable_stop_operator.contract.yaml — nodes.mrm_comfortable_stop_operator.pub.velocity_limit*, paths.operate
- **Statement:** The OperateMrm callback publishes the velocity limit (or its clear command) at once; both publishers are depth 1, transient_local.
- **Citation:** autoware_universe@0.53.2:system/autoware_mrm_comfortable_stop_operator/src/mrm_comfortable_stop_operator_core.cpp:L43 "\"~/output/velocity_limit\", rclcpp::QoS{1}.transient_local());", L46, L75-L76
- **Status:** adopted

### AWF-SYS-018 — aggregator: 10 Hz timer, input depth 1000
- **Class:** 1 (AWF)
- **Applies to:** autoware_diagnostic_graph_aggregator/launch/aggregator.contract.yaml — nodes.aggregator_node
- **Statement:** The aggregator stores every /diagnostics array (depth 1000) and evaluates the graph and publishes on a 10 Hz timer.
- **Citation:** autoware_universe@0.53.2:system/autoware_diagnostic_graph_aggregator/config/default.param.yaml:L5 "rate: 10.0", L6 "input_qos_depth: 1000"; autoware_universe@0.53.2:system/autoware_diagnostic_graph_aggregator/src/node/aggregator.cpp:L85-L87, L126-L128
- **Status:** adopted

### AWF-SYS-019 — aggregator output QoS
- **Class:** 1 (AWF)
- **Applies to:** autoware_diagnostic_graph_aggregator/launch/aggregator.contract.yaml — nodes.aggregator_node.pub.*.qos
- **Statement:** struct is published once, depth 1 transient_local; status, unknowns and command-mode availability are depth 1.
- **Citation:** autoware_universe@0.53.2:system/autoware_diagnostic_graph_aggregator/src/node/aggregator.cpp:L65-L67; config/default.param.yaml:L7 "graph_qos_depth: 1"; src/node/command_mode_mapping.cpp:L50
- **Status:** adopted

### AWF-SYS-020 — the converter publishes per input
- **Class:** 1 (AWF)
- **Applies to:** autoware_diagnostic_graph_aggregator/launch/aggregator.contract.yaml — nodes.converter_node
- **Statement:** The converter maps command-mode availability to OperationModeAvailability in its subscription callback (depth 1) and publishes at once, copying the aggregator stamp.
- **Citation:** autoware_universe@0.53.2:system/autoware_diagnostic_graph_aggregator/src/node/converter.cpp:L35, L38, L53 "out_.stamp = in.stamp;", L62-L64
- **Status:** adopted

### AWF-SYS-021 — a mode is available only while its unit is OK
- **Class:** 1 (AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — capabilities
- **Statement:** Each availability flag is true only when the mode unit level is OK; WARN, ERROR and STALE remove the mode.
- **Citation:** autoware_universe@0.53.2:system/autoware_diagnostic_graph_aggregator/src/node/command_mode_mapping.cpp:L60 "item.available = unit->level() == DiagnosticStatus::OK;"; autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/operation_mode.md:L44 "the autonomous mode is available only when the map, localization, planning (including the route), perception, control, vehicle, and system diagnostics are OK."
- **Status:** adopted

### AWF-SYS-022 — graph modes and their dependencies
- **Class:** 1 (AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — modes.*.requires
- **Statement:** autonomous = map, localization, planning, perception, control, vehicle, system and the DELEGATE request; comfortable_stop = the same without the request; emergency_stop = vehicle and system. The graph file is autoware-main.yaml.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/autoware-main.yaml:L32-L42, L55-L64, L66-L70; selected by autoware_launch@0.53.0:autoware_launch/launch/autoware.launch.xml:L41 "config/system/diagnostics/autoware-main.yaml"
- **Status:** adopted

### AWF-SYS-023 — a silent diag unit goes STALE after 1.0 s and counts as ERROR
- **Class:** 1 (AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — hazards.fault_diagnosed.fdti; autoware_diagnostic_graph_aggregator/launch/aggregator.contract.yaml header
- **Statement:** A diag unit without a status for its timeout (default 1.0 s when the YAML omits it, which every unit of autoware-main.yaml does) is STALE, mapped to ERROR.
- **Citation:** autoware_universe@0.53.2:system/autoware_diagnostic_graph_aggregator/src/common/graph/levels.cpp:L109 "timeout_duration_ = yaml.optional(\"timeout\").float64(1.0);"; src/common/logics/diag.cpp:L38 "// STALE to ERROR"
- **Status:** adopted

### AWF-SYS-024 — topic-liveness thresholds
- **Class:** 1 (AWF)
- **Applies to:** autoware_topic_state_monitor/launch/load_topic_state_monitor(_tf).contract.yaml — nodes.topic_state_monitor_$(var node_name_suffix).{params.update_rate, sub.*.min_rate = $(var error_rate) Hz, paths.diag_update}
- **Statement:** Each topic monitor judges at update_rate 10 Hz (code default) with window 10; topics.yaml sets warn 5 Hz, error 1 Hz, timeout 1.0 s for the streamed topics and 0/0/0 for the latched map and route.
- **Citation:** autoware_universe@0.53.2:system/autoware_topic_state_monitor/src/topic_state_monitor_core.cpp:L45 "node_param_.update_rate = declare_parameter(\"update_rate\", 10.0);", L102 "updater_.setPeriod(1.0 / node_param_.update_rate);"; autoware_launch@0.53.0:autoware_launch/config/system/component_state_monitor/topics.yaml:L36-L38 "warn_rate: 5.0", "error_rate: 1.0", "timeout: 1.0"
- **Status:** adopted

### AWF-SYS-025 — topic monitor subscription
- **Class:** 1 (AWF)
- **Applies to:** autoware_topic_state_monitor/launch/load_topic_state_monitor(_tf).contract.yaml — nodes.topic_state_monitor_$(var node_name_suffix).sub.{monitored, monitored_latched, monitored_best_effort} (one per include, chosen by its transient_local and best_effort arguments)
- **Statement:** A generic depth-1 subscription (transient_local or best_effort per topics.yaml) whose callback only records the arrival time.
- **Citation:** autoware_universe@0.53.2:system/autoware_topic_state_monitor/src/topic_state_monitor_core.cpp:L72 "rclcpp::QoS qos = rclcpp::QoS{1};", L73-L78, L94-L95
- **Status:** adopted

### AWF-SYS-026 — diagnostic-graph subscribers
- **Class:** 1 (AWF)
- **Applies to:** autoware_hazard_status_converter/launch/hazard_status_converter.contract.yaml, autoware_diagnostic_graph_utils/launch/logging.contract.yaml — sub.graph_*; hazard_status_converter paths.convert.reads
- **Statement:** DiagGraphSubscription takes the struct transient_local depth 1 and the status at the given depth; hazard_status_converter publishes HazardStatusStamped depth 1 on every status.
- **Citation:** autoware_universe@0.53.2:system/autoware_diagnostic_graph_utils/src/lib/subscription.cpp:L35 "const auto qos_struct = rclcpp::QoS(1).transient_local();"; autoware_universe@0.53.2:system/autoware_hazard_status_converter/src/converter.cpp:L40, L42-L43
- **Status:** adopted

### AWF-SYS-027 — component state monitor
- **Class:** 1 (AWF)
- **Applies to:** autoware_component_state_monitor/launch/component_state_monitor.contract.yaml — nodes.component
- **Statement:** Subscribes /diagnostics at depth 100, evaluates at 10 Hz and publishes ModeChangeAvailable transient_local, on change only.
- **Citation:** autoware_universe@0.53.2:system/autoware_component_state_monitor/src/main.cpp:L78 "const auto qos = rclcpp::QoS(1).transient_local();", L86-L87, L89 "const auto rate = rclcpp::Rate(10.0);", L96-L101
- **Status:** adopted

### AWF-SYS-028 — duplicated-node check at 10 Hz, part of every mode
- **Class:** 1 (AWF)
- **Applies to:** autoware_duplicated_node_checker/launch/duplicated_node_checker.contract.yaml — paths.on_timer
- **Statement:** The checker reports ERROR on a duplicated node name at 10 Hz; the graph unit /autoware/system requires it.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/duplicated_node_checker/duplicated_node_checker.param.yaml:L16 "update_rate: 10.0"; autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/system.yaml:L5, L15-L18
- **Status:** adopted

### AWF-SYS-029 — processing-time checker
- **Class:** 1 (AWF)
- **Applies to:** autoware_processing_time_checker/launch/processing_time_checker.contract.yaml — nodes.processing_time_checker
- **Statement:** Collects processing_time_ms from the listed topics (depth 1) and publishes metrics at 10 Hz; it has no thresholds and no diagnostics.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/processing_time_checker/processing_time_checker.param.yaml:L16 "update_rate: 10.0"; autoware_universe@0.53.2:system/autoware_processing_time_checker/src/processing_time_checker.cpp:L88, L97
- **Status:** adopted

### AWF-SYS-030 — pipeline latency monitor: 10 Hz, 1000 ms threshold
- **Class:** 1 (AWF)
- **Applies to:** autoware_pipeline_latency_monitor/launch/pipeline_latency_monitor.contract.yaml — nodes.pipeline_latency_monitor
- **Statement:** Sums tracker, prediction, planning and control latencies plus offsets and reports ERROR above 1000 ms, at 10 Hz; its inputs are depth-1 generic subscriptions.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/pipeline_latency_monitor/pipeline_latency_monitor.param.yaml:L16 "update_rate: 10.0", L17 "latency_threshold_ms: 1000.0"; autoware_universe@0.53.2:system/autoware_pipeline_latency_monitor/src/pipeline_latency_monitor_node.cpp:L117, L122-L123
- **Status:** adopted

### AWF-SYS-031 — host monitors sample every 1 s
- **Class:** 1 (AWF)
- **Applies to:** autoware_system_monitor/launch/system_monitor.contract.yaml — nodes.*.paths.collect
- **Statement:** The CPU, network, NTP, process, disk and GPU monitors collect on 1 s timers.
- **Citation:** autoware_universe@0.53.2:system/autoware_system_monitor/src/cpu_monitor/cpu_monitor_base.cpp:L120 "this, get_clock(), 1s, std::bind(&CPUMonitorBase::onTimer, this), timer_callback_group_);"; net_monitor/net_monitor.cpp:L90; ntp_monitor/ntp_monitor.cpp:L58-L59; process_monitor/process_monitor.cpp:L496-L497; hdd_monitor/hdd_monitor.cpp:L415; gpu_monitor/gpu_monitor_base.cpp:L55
- **Status:** adopted

### AWF-SYS-032 — error-graph logging at 10 Hz
- **Class:** 1 (AWF)
- **Applies to:** autoware_diagnostic_graph_utils/launch/logging.contract.yaml — nodes.logging_diag_graph
- **Statement:** logging_diag_graph prints the error tree under /autoware/modes/autonomous at show_rate 10 Hz.
- **Citation:** autoware_launch@0.53.0:autoware_launch/launch/components/tier4_system_component.launch.xml:L53 "<arg name=\"show_rate\" value=\"10.0\"/>"; autoware_universe@0.53.2:system/autoware_diagnostic_graph_utils/src/node/logging.cpp:L38, L41, L43-L45
- **Status:** adopted

### AWF-SYS-033 — the gate stops on its own when mrm_state is silent for 0.5 s
- **Class:** 1 (AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — hazards.mrm_state_lost
- **Statement:** vehicle_cmd_gate treats /system/fail_safe/mrm_state as a heartbeat; older than 0.5 s, its 10 Hz timer publishes its own stop at -2.4 m/s^2.
- **Citation:** autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/vehicle_cmd_gate/vehicle_cmd_gate.param.yaml:L17 "system_emergency_heartbeat_timeout: 0.5", L25 "emergency_acceleration: -2.4"; autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L459-L466, L824
- **Status:** adopted

### AWF-SYS-034 — a DELEGATE MRM request removes the modes
- **Class:** 1 (AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — modes.autonomous
- **Statement:** While any application requests DELEGATE, /adapi/node/mrm_request reports a diagnostic error and the autonomous, local, remote and stop modes become unavailable; with no other fault this selects the comfortable stop.
- **Citation:** autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/ad-api/features/fail-safe.md:L79-L80 "the autonomous, local, remote, and stop modes become unavailable, and Autoware starts the MRM."
- **Status:** adopted

### AWF-SYS-035 — mrm_state QoS
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — nodes.mrm_handler.pub.mrm_state.qos
- **Statement:** /system/fail_safe/mrm_state is depth 1, reliable, volatile.
- **Citation:** autoware_universe@0.53.2:system/autoware_mrm_handler/src/mrm_handler/mrm_handler_core.cpp:L59; autoware_core@1.10.0:common/autoware_component_interface_specs/include/autoware/component_interface_specs/system.hpp:L56-L58 "static constexpr auto durability = RMW_QOS_POLICY_DURABILITY_VOLATILE;"
- **Status:** adopted

### AWF-SYS-036 — polling subscribers default to QoS{1}
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — nodes.mrm_handler.sub.operation_mode_state.qos
- **Statement:** create_polling_subscriber defaults to rclcpp::QoS{1} (volatile), also for /api/operation_mode/state, whose publisher is transient_local and publishes on change only.
- **Citation:** autoware_core@1.10.0:common/autoware_agnocast_wrapper/include/autoware/agnocast_wrapper/polling_subscriber.hpp:L260 "const rclcpp::QoS & qos = rclcpp::QoS{1})"; autoware_core@1.10.0:api/autoware_adapi_specs/include/autoware/adapi_specs/operation_mode.hpp:L68 "RMW_QOS_POLICY_DURABILITY_TRANSIENT_LOCAL"; autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/operation_mode.cpp:L153 "if (prev_state_ != state) {"
- **Status:** adopted

### AWF-SYS-037 — Autoware's configured ODD speed and nominal deceleration
- **Class:** 1 (AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — hazards.*.ftti (input)
- **Statement:** Planning limits the speed to 4.17 m/s and stops nominally with -1.0 m/s^2 and -1.0 m/s^3.
- **Citation:** autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/common/common.param.yaml:L16 "max_vel: 4.17           # max velocity limit [m/s]", L20 "min_acc: -1.0", L22 "min_jerk: -1.0"
- **Status:** adopted

### AWF-SYS-038 — obstacle stop margin 5.0 m
- **Class:** 1 (AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — hazards.*.ftti (input)
- **Statement:** The obstacle-stop module stops 5.0 m before an obstacle.
- **Citation:** autoware_launch@0.53.0:autoware_universe_launch/autoware_planning_config/config/scenario_planning/lane_driving/motion_planning/motion_velocity_planner/obstacle_stop.param.yaml:L9 "stop_margin : 5.0 # longitudinal margin to obstacle [m]"
- **Status:** adopted

### AWF-SYS-039 — Autoware's own latency offsets: planning 100, control 30, vehicle interface 200 ms
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_emergency_stop_operator/launch/mrm_emergency_stop_operator.contract.yaml, autoware_mrm_comfortable_stop_operator/launch/mrm_comfortable_stop_operator.contract.yaml — safe_state.settle.response
- **Statement:** The pipeline latency monitor adds 100 ms for planning, 30 ms for control and 200 ms for the vehicle interface.
- **Citation:** autoware_launch@0.53.0:autoware_launch/config/system/pipeline_latency_monitor/pipeline_latency_monitor.param.yaml:L60 "- 100.0 # planning", L61 "- 30.0 # control", L62 "- 200.0 # vehicle interface"
- **Status:** adopted (used as the actuation response; to be replaced by a vehicle measurement)

### AWF-SYS-042 — dormant driving-mode interface of the operators
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_emergency_stop_operator/launch/mrm_emergency_stop_operator.contract.yaml, autoware_mrm_comfortable_stop_operator/launch/mrm_comfortable_stop_operator.contract.yaml — sub.driving_mode_*
- **Statement:** Both operators subscribe /system/driving_mode/request (depth 1) and /system/driving_mode/info (depth 1, transient_local); nothing publishes them at default args, so the interface stays dormant.
- **Citation:** autoware_universe@0.53.2:system/autoware_mrm_emergency_stop_operator/src/mrm_emergency_stop_operator_core.cpp:L65, L68 "\"~/input/driving_mode_info\", rclcpp::QoS(1).transient_local(),"; autoware_universe@0.53.2:system/autoware_mrm_comfortable_stop_operator/src/mrm_comfortable_stop_operator_core.cpp:L64, L67
- **Status:** adopted

### AWF-SYS-043 — the component state monitor's autonomous/* flags have no subscriber
- **Class:** 1 (AWF)
- **Applies to:** autoware_component_state_monitor/launch/component_state_monitor.contract.yaml — deviations (topics component_state_monitor/component/autonomous/*)
- **Statement:** component_state_monitor publishes a launch/* and an autonomous/* ModeChangeAvailable per module. Only the AD API's autoware_state node subscribes, and only launch/*; no node of Autoware 2.1.0 subscribes autonomous/* (the autonomous mode is decided by the diagnostic graph). The eight flags are dead outputs.
- **Citation:**
  - autoware_universe@0.53.2:system/autoware_component_state_monitor/src/main.cpp:L82 "pubs_[type][module] = create_publisher<ModeChangeAvailable>(name, qos);", L100 "pubs_[type][module]->publish(std::move(msg));"
  - autoware_universe@0.53.2:system/autoware_default_adapi_universe/src/compatibility/autoware_state.cpp:L32 "const auto name = \"/system/component_state_monitor/component/launch/\" + module_names[i];"
  - autoware_launch@0.53.0:autoware_launch/config/system/component_state_monitor/topics.yaml:L29 "type: autonomous" (the rows that feed the flags)
- **Status:** adopted (kept as a deviation: a dead output, not a contract gap)

### AWF-SYS-044 — emergency holding is disabled at both ends
- **Class:** 1 (AWF)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — deviations (topics./system/emergency_holding)
- **Statement:** mrm_handler publishes /system/emergency_holding every tick. Its only consumer, hazard_status_converter, creates the subscription only when use_external_emergency_holding is true; the launch file loads the package's own parameter file, where it is false, and autoware_launch does not override it. mrm_handler's own use_emergency_holding is false, so is_holding never becomes true. The topic has no subscriber in the deployed tree.
- **Citation:**
  - autoware_universe@0.53.2:system/autoware_mrm_handler/src/mrm_handler/mrm_handler_core.cpp:L60-L61 "pub_emergency_holding_ = create_publisher<tier4_system_msgs::msg::EmergencyHoldingState>(" "\"~/output/emergency_holding\", rclcpp::QoS{1});", L178-L179
  - autoware_launch@0.53.0:autoware_launch/config/system/mrm_handler/mrm_handler.param.yaml:L22 "use_emergency_holding: false"
  - autoware_universe@0.53.2:system/autoware_hazard_status_converter/src/converter.cpp:L33-L36 "if (declare_parameter<bool>(\"use_external_emergency_holding\")) {"
  - autoware_universe@0.53.2:system/autoware_hazard_status_converter/config/hazard_status_converter.param.yaml:L4 "use_external_emergency_holding: false"
  - autoware_universe@0.53.2:system/autoware_hazard_status_converter/launch/hazard_status_converter.launch.xml:L6 "<param from=\"$(find-pkg-share autoware_hazard_status_converter)/config/hazard_status_converter.param.yaml\"/>"
- **Status:** adopted (kept as a deviation; the converter's conditional subscription is not contracted because no launch argument controls it)

### AWF-SYS-045 — the control component latency comes from the vehicle interface
- **Class:** 1 (AWF)
- **Applies to:** autoware_pipeline_latency_monitor/launch/pipeline_latency_monitor.contract.yaml — topics./control/control_component_latency.external
- **Statement:** /control/control_component_latency, the control step of the pipeline latency monitor, is published by raw_vehicle_cmd_converter, which belongs to the vehicle interface. sample_vehicle_launch's vehicle interface starts no node, and the planning simulator starts the converter only for an actuation-command simulator model, so in both sample launches the publisher is outside the tree: it comes with the deployment's vehicle package (docs/deployment.md). While it is missing the monitor reports OK ("Some latency inputs not yet received") and never judges the total.
- **Citation:**
  - autoware_universe@0.53.2:vehicle/autoware_raw_vehicle_cmd_converter/src/node.cpp:L120-L121 "create_publisher<Float64Stamped>(\"~/output/control_component_latency\", 1);"
  - autoware_universe@0.53.2:vehicle/autoware_raw_vehicle_cmd_converter/launch/raw_vehicle_converter.launch.xml:L12 "<arg name=\"output_control_component_latency\" default=\"/control/control_component_latency\"/>"
  - autoware_launch@0.53.0:vehicle/sample_vehicle_launch/sample_vehicle_launch/launch/vehicle_interface.launch.xml:L2-L4 (one arg, no node)
  - autoware_launch@0.53.0:tier4_universe_launch/tier4_simulator_launch/launch/simulator.launch.xml:L137-L138 "<group if=\"$(var use_actuation_command)\">"
  - autoware_launch@0.53.0:autoware_launch/config/system/pipeline_latency_monitor/pipeline_latency_monitor.param.yaml:L51 "/control/control_component_latency"
  - autoware_universe@0.53.2:system/autoware_pipeline_latency_monitor/src/pipeline_latency_monitor_node.cpp:L270-L273 "stat.summary(" "diagnostic_msgs::msg::DiagnosticStatus::OK," "\"Some latency inputs not yet received: \" + uninitialized_inputs);"
- **Status:** adopted

## Class 2 — missing from AWF

### GAP-SYS-001 — FTTI of the system hazards, derived from the operating domain
- **Class:** 2 (missing from AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — let, hazards.*.{odd_speed,stop_margin,nominal_decel,nominal_jerk} (derived by rlm/vehicle.stop_ftti.rlx)
- **Statement:** Every system hazard has FTTI = (d_nominal_stop(v) + stop_margin) / v, where v is the operating domain's top speed, d_nominal_stop the distance of the nominal jerk-limited stop from v, and stop_margin the gap the nominal planner keeps to an obstacle. All four inputs are read from the deployment's own planning parameters (motion_velocity_planner: max_vel, normal.min_acc, normal.min_jerk, obstacle_stop.stop_planning.stop_margin), so the requirement follows the deployment. Autoware's sample configuration gives 3.774 s.
- **Reason:** Autoware states no FTTI anywhere (the island proposal https://github.com/orgs/autowarefoundation/discussions/7288 defers it). Worst case: the fault strikes just as planning starts a nominal stop for a static obstacle, so the vehicle has the nominal stopping distance plus the stop margin before it hits it. Nominal stop from 4.17 m/s at -1.0 m/s^2, -1.0 m/s^3: 1 s jerk ramp (4.00 m, to 3.67 m/s) + 3.67 s at -1.0 (6.73 m) = 10.74 m. Without a reaction it reaches the obstacle after (10.74 + 5.0) / 4.17 = 3.774 s. The formula is the extension rlm/vehicle.stop_ftti.rlx; the checker evaluates it per launch tree and prints the trace (`ftti-derived`). Why read the planner's parameters and not a separate ODD value: the planner is what limits the speed on the road, so a deployment that raises max_vel without re-deriving the FTTI is impossible by construction; a deployment whose ODD speed is below its planner limit lowers max_vel. Detection + route + settle (time to standstill) <= FTTI is sufficient: a vehicle at standstill at T has travelled less than v x T. At 50 km/h the same formula gives 7.8 s.
- **Inputs:** AWF-SYS-037, AWF-SYS-038
- **Status:** proposed (needs the HARA and the ODD of the deployment)
- **Autoware 2.1.0 meets it:** partly — at the sample configuration the parameter sums (play_launch 2b268667) fit 3.774 s for availability loss (3.38 s) and heartbeat loss (2.54 s) but not for a diagnosed fault (4.08 s, 1.0 s topic timeouts; #2); nothing in 2.1.0 states an FTTI

### GAP-SYS-002 — integrity ASIL B
- **Class:** 2 (missing from AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — hazards.*.integrity
- **Statement:** The system hazards are ASIL B.
- **Reason:** No HARA exists. ISO 26262-3 table 4: collision with a vulnerable road user at <= 15 km/h is S2, urban driving is E4, with a safety operator on board C2, giving ASIL B; driverless (C3) gives ASIL C. Without a level the checker cannot derive which nodes the MRM chain makes critical.
- **Inputs:** AWF-SYS-037
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — 2.1.0 has no HARA, no ISO 26262 work products and no ASIL claim; the level needs a deployment safety case

### GAP-SYS-003 — hazard: loss of the availability stream
- **Class:** 2 (missing from AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — hazards.mrm_supervision_lost
- **Statement:** If /system/operation_mode/availability stops, the system reaches the emergency stop within the FTTI.
- **Reason:** The aggregator and converter are single processes without redundancy; their loss blinds every diagnosed fault. AWF-SYS-002 is the detector; nothing states how fast the stop must follow. The comfortable stop is skipped because its own capability is lost with the stream, as in the code (mrm_handler_core.cpp:L474-L475).
- **Inputs:** AWF-SYS-002, GAP-SYS-001
- **Status:** proposed
- **Autoware 2.1.0 meets it:** yes — onTimer: checkOperationModeAvailabilityTimeout (0.5 s) -> getCurrentMrmBehavior returns EMERGENCY_STOP (mrm_handler_core.cpp L474-L475); 3.38 s < 3.774 s at the sample configuration (check: 500 + 180.33 + 2701.33 ms), by parameter sum, not measured

### GAP-SYS-004 — hazard: a diagnosed fault
- **Class:** 2 (missing from AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — hazards.fault_diagnosed
- **Statement:** When the graph reports comfortable_stop unavailable (a subsystem unit not OK), the system reaches the emergency stop within the FTTI.
- **Reason:** Every diagnostic fault under map/localization/planning/perception/control/vehicle/system removes both autonomous and comfortable stop (AWF-SYS-022), so it goes straight to EMERGENCY_STOP (mrm_handler_core.cpp:L482-L490). Autoware states no deadline for this.
- **Inputs:** AWF-SYS-021, AWF-SYS-022, GAP-SYS-006
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — the route exists (getCurrentMrmBehavior falls back to EMERGENCY_STOP), but with the 1.0 s topic timeouts it sums to 4.08 s > 3.774 s at the sample configuration (check: 1202 + 190.33 + 2701.33 = 4093.67 ms > 3774.05 ms, the only error of the run, the route including the 10 ms same_host link into the handler, GAP-PLT-004; ruling #2); shorten the timeouts (REC-SYS-002)

### GAP-SYS-005 — hazard: loss of the MRM state heartbeat
- **Class:** 2 (missing from AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — hazards.mrm_state_lost
- **Statement:** If mrm_handler stops publishing /system/fail_safe/mrm_state, the gate stops the vehicle on its own within the FTTI.
- **Reason:** A dead handler can start no MRM; the gate heartbeat (AWF-SYS-033) is the only fallback and no deadline bounds it.
- **Inputs:** AWF-SYS-033, GAP-SYS-001
- **Status:** adopted (derived; the check reproduces the sum)
- **Autoware 2.1.0 meets it:** yes — vehicle_cmd_gate onTimer isHeartbeatTimeout (0.5 s, 10 Hz) -> publishEmergencyStopControlCommands at -2.4 m/s^2; 0.5 s detection + 0.2 s reaction hop (one 100 ms tick + the 100 ms timer-path deadline, GAP-CTL-011) + 1.84 s settle (GAP-CTL-012) = 2.54 s < 3.774 s by parameter sum (check: 2537.5 ms), not measured

### GAP-SYS-006 — FDTI of diagnosed faults derived from the deployed monitor timeouts
- **Class:** 2 (missing from AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — hazards.fault_diagnosed (objects_timeout … monitor_period, derived fdti); rlm/autoware.monitor_fdti.rlx
- **Statement:** A fault diagnosed by the graph is detected within the slowest topic-monitor timeout of the autonomous streams + one monitor diagnostic period, each read from the deployment's launch tree (1.0 + 0.1 = 1.1 s with the stock topics.yaml), before the converter's report.
- **Reason:** The worst documented route inside the graph is a monitored stream going silent: the topic monitor flags it after its timeout and reports on its next 100 ms diagnostic tick; the aggregator turns that into a unit level on its next tick, and the converter publishes on each aggregator output (AWF-SYS-020), so the checker's converter report period (100 ms + 2 ms) is that tick and is not stated again. Faults reported directly by a node are faster. Autoware states no FDTI, and the timeouts are deployment configuration (component_state_monitor topics.yaml), so the interval is derived from the deployed values, as the FTTI is (GAP-SYS-001). With the stock 1.0 s timeouts the hazard row is 1202 + 180 + 2701 = 4084 ms > 3774 ms: stock Autoware 2.1.0 does not meet the derived FTTI for stream loss, and the check fails until the deployment shortens the timeouts (REC-SYS-002); at 0.5 s the row is 3584 ms. Only the seven autonomous streams launched in every mode are read; pose_twist_fusion_filter_pose and traffic_light_recognition_traffic_signals (online only) are not, and a deployment that raises their timeouts above the others must add them. A timeout of 0 disables a monitor and is refused by the extension's domain.
- **Inputs:** AWF-SYS-023, AWF-SYS-024, AWF-SYS-018, AWF-SYS-020, GAP-SYS-001
- **Status:** adopted (decision on #2)
- **Autoware 2.1.0 meets it:** no with the stock configuration — fault_diagnosed is about 310 ms over the derived FTTI; faults a node reports itself have no bound

### GAP-SYS-007 — mrm_handler decision within 40 ms of its tick, reaction hop 140 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — paths.decide.max_latency, sub.operation_mode_availability.fault_reaction.within
- **Statement:** The timer path decide finishes its OperateMrm requests within 40 ms of its release; from the detection of an availability timeout (or a changed availability) to the OperateMrm request: at most 140 ms.
- **Reason:** The availability callback only stores the message (AWF-SYS-001); the timeout check, the decision and the blocking OperateMrm calls run in the 10 Hz timer callback. Within one callback: up to three 10 ms OperateMrm waits (cancel, call, fallback call; AWF-SYS-003) plus about 10 ms of work (GAP-SYS-014): 30 + 10 = 40 ms = decide.max_latency. The watchdog is a polled reaction (rlm v0.3.44, K34): a violation detected between ticks waits for the next release, one period (100 ms) plus the timer's release jitter (0 until play_launch measure states it), so the reaction hop is 100 + 0 + 40 = 140 ms = within. The number is unchanged from the earlier modelling, where the 100 ms tick was folded by hand into the max_latency of an input-triggered path; the tick is now charged by the tool. A measured jitter must be added to within.
- **Inputs:** AWF-SYS-001, AWF-SYS-003, GAP-SYS-014
- **Status:** proposed (measure with play_launch measure)
- **Autoware 2.1.0 meets it:** unknown — measure (by design at most the 100 ms tick + 3 x 10 ms OperateMrm waits + work)

### GAP-SYS-008 — emergency-stop settle derived from the operator profile
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_mrm_emergency_stop_operator/launch/mrm_emergency_stop_operator.contract.yaml — paths.on_timer.safe_state.settle
- **Statement:** From the first braking command to standstill takes at most the jerk-limited stop from the hazard's entry_speed (the ODD speed, GAP-SYS-001) at the operator's own target_acceleration and target_jerk, starting from a commanded acceleration <= 0 (GAP-SYS-010), plus a 200 ms actuation response; derived by vehicle.braking. At the sample configuration (4.17 m/s, -2.5 m/s^2, -1.5 m/s^3): 2.701 s.
- **Reason:** Ramp to -2.5 m/s^2 at -1.5 m/s^3 takes 1.667 s and loses 2.083 m/s (5.79 m); the remaining 2.087 m/s at -2.5 m/s^2 takes 0.835 s (0.87 m): 2.501 s, 6.66 m from a0 = 0. The actuation response 200 ms is the pipeline_latency_monitor's vehicle-interface offset (AWF-SYS-039), used until the vehicle is measured (#25). Without a settle the FTTI check has no plant term. Ideal flat road; a positive a0 lengthens it, which the clamp of GAP-SYS-010 removes.
- **Inputs:** AWF-SYS-007, AWF-SYS-037, AWF-SYS-039
- **Status:** proposed (vehicle measurement)
- **Autoware 2.1.0 meets it:** unknown — measure (on the vehicle; the operator is configured -2.5 m/s^2, -1.5 m/s^3 at 30 Hz)

### GAP-SYS-009 — comfortable-stop settle derived from the operator profile
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_mrm_comfortable_stop_operator/launch/mrm_comfortable_stop_operator.contract.yaml — paths.operate.safe_state.settle
- **Statement:** From the velocity limit to standstill takes at most the jerk-limited stop from the ODD speed at the operator's own min_acceleration and min_jerk, plus a 330 ms response; derived by vehicle.braking. At the sample configuration (4.17 m/s, -1.0 m/s^2, -0.3 m/s^3): 6.167 s.
- **Reason:** Ramp to -1.0 m/s^2 at -0.3 m/s^3 takes 3.333 s and loses 1.667 m/s (12.05 m); the remaining 2.503 m/s at -1.0 m/s^2 takes 2.503 s (3.13 m): 5.837 s, 15.2 m. The limit passes through planning, control and the vehicle interface (100 + 30 + 200 ms offsets). At 50 km/h it is 15.6 s and 119 m, which no FTTI of a diagnosed fault covers; the comfortable stop fits DELEGATE requests only.
- **Inputs:** AWF-SYS-008, AWF-SYS-037, AWF-SYS-039
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (on the vehicle; autoware_launch sets use_comfortable_stop: true, so the path is live)

### GAP-SYS-010 — the MRC never accelerates
- **Class:** 2 (missing from AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — modes.emergency_stop.commands
- **Statement:** While the emergency stop is active every /control/command/control_cmd has longitudinal.acceleration <= 0. Remedy: the emergency operator starts its ramp at min(a_prev, 0), not at the last nominal acceleration.
- **Reason:** An emergency stop that may command a positive acceleration is not a minimal risk condition. The operator ramps from the last nominal acceleration (mrm_emergency_stop_operator_core.cpp:L222-L224), so entering MRM while accelerating at +1.0 m/s^2 commands positive acceleration for 0.67 s (a_prev / 1.5 m/s^3, the operator's target_jerk, AWF-SYS-007): Autoware 2.1.0 can violate this at run time. Clamping the ramp's start to zero is the remedy; it was REC-SYS-003, folded in here because the remedy is mandatory while this entry is class 2 (#129).
- **Inputs:** AWF-SYS-007, AWF-SYS-010
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — calcTargetAcceleration ramps from prev_control_cmd.longitudinal.acceleration (mrm_emergency_stop_operator_core.cpp L222-L224); clamp the start to <= 0

### GAP-SYS-011 — comfortable stop holds a zero limit
- **Class:** 2 (missing from AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — modes.comfortable_stop.commands
- **Statement:** While the comfortable stop is active the selected velocity limit /planning/scenario_planning/max_velocity is 0.
- **Reason:** The operator writes a candidate; the external_velocity_limit_selector picks the limit planning obeys, so the selector output is the final element. Without the predicate nothing checks that another candidate (or the API) cannot lift the stop.
- **Inputs:** AWF-SYS-008
- **Status:** proposed
- **Autoware 2.1.0 meets it:** yes — external_velocity_limit_selector keeps the lowest max_velocity of all senders and only the operator's own sender clears it; the operator publishes max_velocity 0 (transient_local)

### GAP-SYS-012 — the MRC requires nothing losable
- **Class:** 2 (missing from AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — modes.emergency_stop.requires
- **Statement:** The emergency stop is modelled as always available.
- **Reason:** The graph unit requires vehicle and system (autoware-main.yaml:L66-L70), but mrm_handler selects EMERGENCY_STOP even when it is unavailable (mrm_handler_core.cpp:L487-L490). A literal translation would be an MRC that a fault removes (rlm fallback-without-mrc). The emergency route itself is supervised by GAP-SYS-005 and GAP-SYS-015.
- **Inputs:** AWF-SYS-022
- **Status:** adopted
- **Autoware 2.1.0 meets it:** yes — getCurrentMrmBehavior returns EMERGENCY_STOP even when availability.emergency_stop is false; it only logs a warning (mrm_handler_core.cpp L487-L490)

### GAP-SYS-013 — nominal level routes within 200 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_launch/launch/autoware.contract.yaml — event_chains.system.*.max_latency (stated at the root since rlm K48/K49, #144)
- **Statement:** Availability to gate output within 200 ms; availability to selected velocity limit within 200 ms + hop_same_host (the deployment's same_host hop into the selector, GAP-PLT-004; 210 ms in the sample); gate heartbeat stop within 200 ms of the timeout.
- **Reason:** 100 ms handler tick + 40 ms decide (GAP-SYS-007) + 33.3 ms operator tick + 5 ms operator + 2 ms gate = 180 ms, rounded up to 200 ms. The gate's own stop waits one 100 ms tick and is then published by the onTimer path within its 100 ms deadline (GAP-CTL-011, GAP-CTL-020): 200 ms. The earlier 110 ms charged the tick only and assumed the stop is published at the tick instant; with the heartbeat check modelled as the timer path it is (rlm K34), the path's own deadline is charged too. These terms are AWF parameters but their sum is stated nowhere, so a parameter change moves it unseen. The velocity-limit route (handler tick 100 ms + decide 40 ms + comfortable-stop operator 5 ms + selector callback 55 ms, GAP-PLN-015, = 200 ms) crosses one same_host hop, into the selector, which the sum left out; since #131 a chain budget adds the hops of its route that name a link, so its bound is 200 ms + hop_same_host. Found when play_launch's route search crossed the operate call (rlm K51, play_launch #191): the route then ran 210 ms in the sample against 200 ms.
- **Inputs:** GAP-SYS-007, AWF-SYS-007, AWF-SYS-033, GAP-CTL-011, GAP-PLN-015, GAP-PLT-004
- **Ruling (2026-12-24, #144):** the bound is the first command that reflects the MRM (`route: earliest`). In gate mode EXTERNAL the gate also re-sends the emergency command on the next operator command (vehicle_cmd_gate.cpp L594-L598, up to the external command's 990 ms outage), and the operation-mode change reaches the velocity limit through planning's caches; those later reflections are not this requirement.
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (the terms are parameters: handler 10 Hz, operator 30 Hz, gate forwards in its callback, gate timer 10 Hz). The velocity-limit route is decide (100 ms tick + 40 ms) + operate 5 ms + selector 55 ms (GAP-PLN-015) = 200 ms. The selector used to carry GAP-PLN-002's 100 ms, which put this route at 245 ms (`chain-latency` on system.comfortable_stop); the code shows the selector is event-driven with a small callback and not on the 10 Hz path, so GAP-PLN-002 was the misapplied one and GAP-PLN-015 replaces it there (2026-12-20).

### GAP-SYS-014 — per-callback work budgets of the system nodes
- **Class:** 2 (missing from AWF)
- **Applies to:** all system contracts — paths.*.max_latency of timer and callback paths
- **Statement:** Each system callback finishes within its stated budget (2-20 ms; 500 ms for host monitors running external commands).
- **Reason:** Without a work bound no route and no executor utilisation can be computed (path-exclusion, period ranges). Autoware publishes processing times but no budget.
- **Status:** proposed (replace with play_launch measure results)
- **Autoware 2.1.0 meets it:** unknown — measure (Autoware publishes processing times but sets no budget)

### GAP-SYS-015 — no fallback when the emergency operator fails
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — cli.emergency_stop_operate (deviation call-unbounded-mrc)
- **Statement:** When the EMERGENCY_STOP request fails or the emergency operator's command stops arriving while the MRM behavior is EMERGENCY_STOP, the gate shall replace it with its own emergency stop (AWF-CTL-020) once the emergency command is older than 2 operator periods (67 ms at the sample 30 Hz), within one gate forward (2 ms, GAP-CTL-002).
- **Reason:** The handler enters MRM_FAILED and keeps publishing behavior EMERGENCY_STOP (L225-L235), and while is_system_emergency_ the gate substitutes its cached emergency_commands_.control for every arriving auto command (vehicle_cmd_gate.cpp L595-L599), so it keeps re-publishing the last operator command, which may be the relayed nominal command (AWF-SYS-016, #39); the gate heartbeat does not fire because mrm_state still arrives. Only the vehicle-side command timeout is left (GAP-SYS-017 and the vehicle register).
- **Inputs:** AWF-SYS-003, AWF-SYS-016
- **Status:** proposed (needs a code change: gate refuses an emergency command older than 2 operator periods)
- **Autoware 2.1.0 meets it:** no — handleFailedRequest enters MRM_FAILED with behavior EMERGENCY_STOP and the gate forwards emergency commands without an age check; the gate must reject an emergency command older than about 2 operator periods

### GAP-SYS-016 — age limits on the handler's polled inputs
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — nodes.mrm_handler.sub.{odometry,emergency_stop_status}.{max_latency = 100 ms, max_outage = 1 / update_rate + take_jitter (the deployment's allowance, GAP-PLT-009; 110 ms in the sample; #161)}, sub.comfortable_stop_status.max_outage = 300 ms − hop_same_host, and max_publish_age = 11 ms + hop_same_host, 5 ms, 5 ms (hop_same_host the deployment's `$(var hop_same_host)`, GAP-PLT-004; 290 and 21 ms in the sample)
- **Statement:** Odometry was published at most 100 ms earlier, the operator statuses at most 3 of their periods (300 ms, 100 ms) earlier, when read (max_latency + max_outage); their publish ages are 21 ms (the kinematic state: GAP-LOC-001 10 ms tick + one same_host hop + GAP-LOC-011 1 ms) and 5 ms (each operator stamps on its timer and publishes within its 5 ms callback budget, GAP-SYS-014).
- **Reason:** Polling returns the cached message forever (AWF-SYS-012) and no stamp is checked (mrm_handler_core.cpp:L548-L589): a dead operator reads AVAILABLE, and frozen odometry blocks or fakes MRM_SUCCEEDED.
- **Ruling (2026-12-24, #161):** odometry and the emergency-stop status are polled once per decide tick, so their 100 ms is the age at the take (`max_latency`), and the outage is one polling period, 1 / update_rate. Stated before as `max_outage` 100 ms − hop, below the polling period (run M6: about ten outages a second). Amended (2026-12-24, #161): one period plus the deployment's take jitter, `take_jitter` (the latest a take may start after its nominal instant) (GAP-PLT-009); with one period alone, every late poll was an outage (run M8: about 3 400 on each input in 12 min).
- **Inputs:** AWF-SYS-012, GAP-SYS-014, GAP-LOC-001, GAP-LOC-011, GAP-PLT-004, GAP-PLT-009
- **Status:** proposed (not evaluated by the code today)
- **Autoware 2.1.0 meets it:** no — isStopped / isComfortableStopStatusAvailable / isEmergencyStopStatusAvailable read polling take_data() and never check the stamp; add the age checks

### GAP-SYS-017 — the MRM chain is independent of nominal control
- **Class:** 2 (missing from AWF)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — independence
- **Statement:** mrm_handler, the emergency operator and the trajectory follower share no process and no container.
- **Reason:** A monitor must not share a failure mode with what it monitors: ISO 26262-9:2018 clause 7 (analysis of dependent failures: a shared process is a common cause of failure of the monitor and the monitored element) and ISO 26262-6:2018 Annex D (freedom from interference between software elements). Autoware's Safety Island discussion states the same rule (https://github.com/orgs/autowarefoundation/discussions/7288, rule R3); it is context, not a specification. The control monitors carry the same requirement (GAP-CTL-022). Today they are separate processes; the requirement keeps a future composition from merging them. The relay of the nominal command by the idle operator (AWF-SYS-016) is a data coupling this key cannot express.
- **Inputs:** AWF-SYS-016
- **Status:** adopted
- **Autoware 2.1.0 meets it:** yes — mrm_handler (mrm_handler.launch.xml) and the emergency operator run as their own processes; the trajectory follower is in /control/control_container

### GAP-SYS-018 — host and latency diagnostics reach no mode
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_processing_time_checker/launch/processing_time_checker.contract.yaml, autoware_pipeline_latency_monitor/launch/pipeline_latency_monitor.contract.yaml, autoware_system_monitor/launch/system_monitor.contract.yaml — headers
- **Statement:** End-to-end latency (pipeline_latency_monitor), host health (system_monitor) and processing time must either feed a graph unit that removes autonomous, or be excluded with a stated reason.
- **Reason:** A 1000 ms end-to-end budget is configured (AWF-SYS-030) yet nothing reacts to its violation; hardware.yaml is not included by autoware-main.yaml (L1-L8). At 4.17 m/s one extra second is 4.2 m, most of the 5.0 m obstacle stop margin (docs/odd.md).
- **Inputs:** AWF-SYS-029, AWF-SYS-030, AWF-SYS-031
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — autoware-main.yaml includes neither hardware.yaml nor any processing-time, pipeline-latency or system_monitor diagnostic; add the units or state the exclusion

### GAP-SYS-019 — topic monitors share one thread
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_component_state_monitor/launch/component_state_monitor.contract.yaml — header
- **Statement:** The 14 topic monitors must not delay each other beyond their 100 ms diagnostic period.
- **Reason:** All 14 are composable nodes of one single-threaded component_container (component_state_monitor.launch.py:L111-L117); a slow generic deserialisation (a PointCloud2 subscription) delays every monitor's diagnostic and so the detection of every stream.
- **Inputs:** AWF-SYS-024
- **Status:** proposed (multi-threaded container, or measure)
- **Autoware 2.1.0 meets it:** no — component_state_monitor.launch.py loads all monitors into one single-threaded component_container (without agnocast); needs a multi-threaded container or separate processes

### GAP-SYS-020 — component_state_monitor and the AD API autoware_state node are safety-relevant
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_component_state_monitor/launch/component_state_monitor.contract.yaml — nodes.component (criticality derived); autoware_default_adapi_universe/launch/default_adapi.contract.yaml — nodes.autoware_state
- **Statement:** /system/component_state_monitor/component and /adapi/node/autoware_state are scheduled and isolated at the criticality derived from fault_diagnosed (ASIL_B), not as informational nodes.
- **Reason:** autonomous_emergency_braking polls the legacy /autoware/state (AWF-CTL-031) that autoware_state builds from component_state_monitor's launch states, and AEB's /diagnostics feed the diagnostic graph that sets /system/operation_mode/availability. A stale or wrong legacy state can therefore change whether autonomous mode is available. The checker derives the criticality along this path (#117); Autoware documents neither node as safety-relevant, and both share processes with unrated nodes (component_state_monitor's single container of 14 monitors, /adapi/container).
- **Inputs:** AWF-CTL-031, AWF-API-010, AWF-SYS-021
- **Status:** adopted (decision on #117)
- **Autoware 2.1.0 meets it:** no — both nodes run in containers with unrated nodes and no priority above them

## Class 3 — recommended

### REC-SYS-001 — informational nodes run below the MRM chain
- **Class:** 3 (recommended)
- **Applies to:** autoware_hazard_status_converter/launch/hazard_status_converter.contract.yaml, autoware_diagnostic_graph_utils/launch/logging.contract.yaml, autoware_processing_time_checker/launch/processing_time_checker.contract.yaml — nodes.*.criticality (low)
- **Statement:** Nodes no hazard reaches are scheduled low.
- **Reason:** They feed no mode; a low criticality keeps them from competing with the MRM chain. Written only where the checker confirms no hazard reaches the node (it derives criticality for every /diagnostics publisher, so system_monitor and pipeline_latency_monitor stay unwritten). component_state_monitor is not covered: its launch states reach fault_diagnosed through the legacy /autoware/state that autonomous_emergency_braking polls (AWF-CTL-031), so its criticality is derived. That derivation is the AEB -> /autoware/state path of #117; the ruling on it is GAP-SYS-020 (both nodes safety-relevant), with REC-SYS-008 (AEB should read the operation mode or MRM state instead).
- **Status:** adopted
- **Autoware 2.1.0 meets it:** n/a (deployment choice)

### REC-SYS-002 — shorten the stream timeout
- **Class:** 3 (recommended)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — hazards.fault_diagnosed.fdti
- **Statement:** Set the topic-monitor timeout of autonomous-critical streams to <= 0.5 s (5 periods of a 10 Hz stream).
- **Reason:** With 1.0 s the diagnosed-fault row misses the derived FTTI (3.774 s at the sample configuration) by about 0.31 s (4.084 s, GAP-SYS-006); 0.5 s brings it to about 3.58 s, inside with about 190 ms of slack. The contract reads the deployed timeouts (autoware.monitor_fdti), so applying this recommendation in the deployment's topics.yaml is what makes the check pass; an input-triggered handler (REC-SYS-006) adds margin.
- **Inputs:** GAP-SYS-006
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — autoware_launch config/system/component_state_monitor/topics.yaml still sets timeout: 1.0 on 11 streams

### REC-SYS-003 — start the emergency ramp at min(a_prev, 0)
- **Class:** 3 (recommended)
- **Applies to:** tier4_system_launch/launch/system.contract.yaml — modes.emergency_stop.commands
- **Statement:** The emergency operator should clamp the starting acceleration to zero.
- **Reason:** Ramping from a positive nominal acceleration keeps accelerating for up to a_prev / 1.5 m/s^3 (GAP-SYS-010) and lengthens the settle.
- **Inputs:** GAP-SYS-010
- **Status:** withdrawn — folded into GAP-SYS-010 as its named remedy: the clamp is mandatory while GAP-SYS-010 is class 2, so a recommendation tag misled (#129)
- **Autoware 2.1.0 meets it:** no — calcTargetAcceleration has no min(a_prev, 0) clamp; it ramps from prev_control_cmd

### REC-SYS-004 — subscribe /api/operation_mode/state transient_local
- **Class:** 3 (recommended)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — sub.operation_mode_state.qos
- **Statement:** mrm_handler should take the operation-mode state with transient_local durability.
- **Reason:** The publisher is transient_local and publishes on change only (AWF-SYS-036); a handler that starts after the last change reads UNKNOWN, which counts as unavailable and turns the hazard lamps on (cf. https://github.com/autowarefoundation/autoware_universe/issues/7792).
- **Inputs:** AWF-SYS-036
- **Status:** proposed (one-line upstream fix)
- **Autoware 2.1.0 meets it:** no — sub_operation_mode_state_ is a polling subscriber with the default volatile rclcpp::QoS{1} (mrm_handler.hpp)

### REC-SYS-005 — one emergency deceleration
- **Class:** 3 (recommended)
- **Applies to:** autoware_launch/launch/autoware.contract.yaml — event_chains.system.gate_heartbeat_stop
- **Statement:** Align the gate fallback (-2.4 m/s^2, step) with the operator (-2.5 m/s^2, -1.5 m/s^3 ramp).
- **Reason:** Two profiles for one MRC need two settles and two stopping distances in the safety case.
- **Inputs:** AWF-SYS-007, AWF-SYS-033
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — the gate's emergency_acceleration -2.4 is a step (vehicle_cmd_gate.param.yaml); the operator ramps to -2.5 at -1.5 m/s^3

### REC-SYS-006 — decide on the availability callback
- **Class:** 3 (recommended)
- **Applies to:** autoware_mrm_handler/launch/mrm_handler.contract.yaml — paths.decide
- **Statement:** Evaluate the MRM decision when availability arrives and keep the timer as a watchdog.
- **Reason:** Removes the polled-reaction wait (one 100 ms tick, charged by the tool on the decide hop) from every reaction row; the upstream design file already declares this trigger (autoware_universe@0.53.2:system/autoware_mrm_handler/design/MrmHandler.node.yaml:L81-L86).
- **Inputs:** GAP-SYS-007
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — onOperationModeAvailability only stores the message (and returns early while use_emergency_holding is false, the default); the decision runs only in onTimer

### REC-SYS-007 — fix the driving-mode mapping
- **Class:** 3 (recommended)
- **Applies to:** autoware_diagnostic_graph_aggregator/launch/aggregator.contract.yaml — topics /system/driving_mode/*
- **Statement:** Remove use_operation_mode_availability from default.param.yaml and map 1002 to /autoware/modes/autonomous.
- **Reason:** default.param.yaml:L23 names /autoware/modes/autonomous/available, which autoware-main.yaml lacks, so the aggregator logs "Mode path not found" at start (driving_mode_mapping.cpp:L48); the 2.2 driving_mode_manager will read these flags.
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — default.param.yaml still has use_operation_mode_availability: true and maps 1002 to /autoware/modes/autonomous/available ("Mode path not found", driving_mode_mapping.cpp L48)

## Upstream tool issues

Found while writing these contracts; tracked as GitHub issues (label C-upstream):

- #29 (rlm, closed in v0.3.61): one contract could not describe a launch file
  included N times; the topic_state_monitor includes are now contracted once
  beside load_topic_state_monitor(_tf).launch.xml, the node key reading
  `$(var node_name_suffix)`.
- #32 (play_launch, closed): the reaction walk follows every output of the
  reaction path. mrm_handler's split into `decide` + `publish` is kept: merged,
  the walk follows mrm_state into the gate's forward_external sampling and
  under-reports nothing it should, but loses the fault_diagnosed finding
  (probe on play_launch 36e05ada); the split states the node as it is (two
  outputs of one timer callback, serialised, AWF-SYS-007).
- #33 (play_launch, closed in 36e05ada): `system.gate_heartbeat_stop` is the
  gate's reaction and is now charged its heartbeat timer's tick and path
  deadline: 200 ms against the 200 ms bound.
- #31 (rlm, play_launch): a timer path is assumed to read every sampled input of
  its node (the gate's heartbeat timer and `odometry_to_command`).
- #78 (play_launch, closed): reaction-walk route enumeration exploded with the
  planning contracts.

Resolved before the GitHub tracker existed (history in the frozen
[../upstream.md](../upstream.md)): timer-path fault reactions (rlm v0.3.44),
`/diagnostics` counted as data flow (intended, play_launch #0120), ancestor modes
in `cli.on_timeout.enters` and `$(param)` on dropped nodes (both fixed).

## Upstream defects found

1. Emergency path relays the nominal command: the idle emergency operator republishes the last
   /control/command/control_cmd (autoware_universe@0.53.2:system/autoware_mrm_emergency_stop_operator/src/mrm_emergency_stop_operator_core.cpp:L192), and
   MRM_FAILED keeps behavior EMERGENCY_STOP (mrm_handler_core.cpp:L225-L235), so a dead operator can
   leave the gate on a stale command (GAP-SYS-015).
2. Emergency ramp starts from the nominal acceleration (L222-L224): positive acceleration during MRC (GAP-SYS-010).
3. Polled inputs are never aged (mrm_handler_core.cpp:L548-L589) (GAP-SYS-016).
4. /api/operation_mode/state read volatile from a transient_local on-change publisher (REC-SYS-004).
5. Stale aggregator parameter use_operation_mode_availability and a mapping to a non-existent unit
   /autoware/modes/autonomous/available (autoware_universe@0.53.2:system/autoware_diagnostic_graph_aggregator/config/default.param.yaml:L3, L23) (REC-SYS-007).
6. The unit doc declares diag `timeout` and `hysteresis` required (autoware_universe@0.53.2:system/autoware_diagnostic_graph_aggregator/doc/format/unit/diag.md:L12-L13) while the code defaults timeout to 1.0 s (AWF-SYS-023) and no unit of autoware-main.yaml sets them.
7. tier4_system_component.launch.xml:L6-L15 defaults the graph path to config/system/tier4_diagnostics/,
   which does not exist; it is shadowed by autoware.launch.xml:L41.
8. The schema gives boolean defaults as strings ("false") for use_parking_after_stopped, use_pull_over,
   use_comfortable_stop (autoware_universe@0.53.2:system/autoware_mrm_handler/schema/mrm_handler.schema.json:L42, L47, L52).
9. hazard_status_converter remaps ~/diagnostics_graph, but subscribes the absolute /diagnostics_graph/* (autoware_universe@0.53.2:system/autoware_diagnostic_graph_utils/src/lib/subscription.cpp:L38-L43): the remap is dead.
10. pipeline_latency_monitor, processing_time_checker, system_monitor and the traffic-light topic monitor
    feed no unit of autoware-main.yaml (GAP-SYS-018).
11. pipeline_latency_monitor reports OK while an input has never arrived
    (pipeline_latency_monitor_node.cpp:L270-L273); with a vehicle interface that has no
    raw_vehicle_cmd_converter (sample_vehicle, the planning simulator's default model) the control
    step never arrives and the end-to-end budget is never judged (AWF-SYS-045).
12. component_state_monitor's eight autonomous/* flags have no subscriber (AWF-SYS-043).
13. Emergency holding is configured off at both ends, so /system/emergency_holding is published
    and read by nobody (AWF-SYS-044).

### REC-SYS-008 — AEB should not read the legacy AutowareState
- **Class:** 3 (recommended)
- **Applies to:** autoware_control_launch/launch/control_checker.contract.yaml — nodes.autonomous_emergency_braking.sub.autoware_state
- **Statement:** autonomous_emergency_braking should gate on the operation mode state (/api/operation_mode/state) or the MRM state (/system/fail_safe/mrm_state) instead of the legacy /autoware/state.
- **Reason:** The legacy state comes from a compatibility node of the AD API fed by component_state_monitor, which puts both on the autonomous-mode availability chain (GAP-SYS-020). Reading the state the operation mode and MRM chain already own would take the compatibility API off the safety path and let both nodes run as informational again (REC-SYS-001).
- **Inputs:** GAP-SYS-020, AWF-CTL-031
- **Status:** proposed (upstream change)
- **Autoware 2.1.0 meets it:** no — node.hpp:L355-L356 subscribes /autoware/state
