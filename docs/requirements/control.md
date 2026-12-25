# Control subsystem — requirement register (Autoware 2.1.0)

This register backs every provenance tag in the control contracts:
`autoware_control_launch/launch/{control,trajectory_follower,command_gate,external_command,control_checker}.contract.yaml`,
`autoware_external_cmd_selector/launch/external_cmd_selector.contract.yaml`,
`autoware_external_cmd_converter/launch/external_cmd_converter.contract.yaml` and
`autoware_control_evaluator/launch/control_evaluator.contract.yaml`. Scope is the default
argument tree of `autoware_control_launch/launch/control.launch.xml` (preset `default`,
MPC lateral, PID longitudinal, `vehicle_cmd_gate`, `use_multithread:=true`). Class-1
entries cite Autoware 2.1.0 sources (versions in [../sources.md](../sources.md)); class-2 and
class-3 entries give the reason and the arithmetic. Hazards, modes and capabilities are the
system contract's; proposals for them are in the authoring report, not here.

## Class 1 — documented by Autoware

### AWF-CTL-001 — controller period 30 ms
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.paths.control.trigger
- **Statement:** The trajectory follower runs one control cycle per timer tick of period `ctrl_period` = 0.03 s; the controllers use this period as their time step, so it is a design constant, not a free knob.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/trajectory_follower/trajectory_follower_node.param.yaml:L20 "ctrl_period: 0.03"
  - autoware_universe@0.53.2:control/autoware_trajectory_follower_node/src/controller_node.cpp:L125-L126 "timer_control_ = rclcpp::create_timer(this, get_clock(), period_ns, std::bind(&Controller::callbackTimerControl, this));"
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/control-command-control-cmd.md:L74 "If you change `ctrl_period`, the controller behavior also changes."
- **Status:** adopted

### AWF-CTL-002 — controller inputs are polled, QoS{1}
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.sub.{reference_trajectory,current_odometry,current_steering,current_accel}
- **Statement:** Trajectory, odometry, steering and acceleration are taken with InterProcessPollingSubscriber inside the timer callback (sampled, not triggering); the helper subscribes with rclcpp::QoS{1} (reliable, volatile, depth 1) and its default policy returns the last taken message forever.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_trajectory_follower_node/include/autoware/trajectory_follower_node/controller_node.hpp:L82-L83 "autoware_utils::InterProcessPollingSubscriber<autoware_planning_msgs::msg::Trajectory> sub_ref_path_{this, "~/input/reference_trajectory"};"
  - autoware_utils@1.11.0:autoware_utils_rclcpp/include/autoware_utils_rclcpp/polling_subscriber.hpp:L206 "rclcpp::Node * node, const std::string & topic_name, const rclcpp::QoS & qos = rclcpp::QoS{1})"
  - autoware_utils@1.11.0:autoware_utils_rclcpp/include/autoware_utils_rclcpp/polling_subscriber.hpp:L256 "return data_;"
- **Status:** adopted

### AWF-CTL-003 — controller operation mode is polled, transient_local
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.sub.current_operation_mode
- **Statement:** The operation mode is polled with QoS{1}.transient_local().
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_trajectory_follower_node/include/autoware/trajectory_follower_node/controller_node.hpp:L94-L95 "autoware_utils::InterProcessPollingSubscriber<OperationModeState> sub_operation_mode_{ this, "~/input/current_operation_mode", rclcpp::QoS{1}.transient_local()};"
- **Status:** adopted

### AWF-CTL-004 — steering offset update is a cached transient_local input
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.sub.steering_offset_update
- **Statement:** The steering offset update is a callback that only stores the message for the next cycle (state, not a trigger), QoS{1} transient_local.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_trajectory_follower_node/src/controller_node.cpp:L111-L113 ""~/input/steering_offset_update", rclcpp::QoS{1}.transient_local(), [this](const autoware_internal_debug_msgs::msg::Float32Stamped::ConstSharedPtr msg) {"
- **Status:** adopted

### AWF-CTL-005 — controller command QoS
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.pub.control_cmd.qos
- **Statement:** The controller publishes its command with QoS{1}.transient_local() (reliable).
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_trajectory_follower_node/src/controller_node.cpp:L104-L105 "control_cmd_pub_ = create_publisher<autoware_control_msgs::msg::Control>( "~/output/control_cmd", rclcpp::QoS{1}.transient_local());"
- **Status:** adopted

### AWF-CTL-006 — MPC output QoS
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.pub.{predicted_trajectory,lateral_diagnostic}
- **Statement:** The MPC lateral controller publishes the predicted trajectory and its diagnostic array with depth 1 (default reliable, volatile).
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_mpc_lateral_controller/src/mpc_lateral_controller_node.cpp:L169 "m_pub_predicted_traj = node.create_publisher<Trajectory>("~/output/predicted_trajectory", 1);"
  - autoware_universe@0.53.2:control/autoware_mpc_lateral_controller/src/mpc_lateral_controller_node.cpp:L178 "node.create_publisher<Float32MultiArrayStamped>("~/output/lateral_diagnostic", 1);"
- **Status:** adopted

### AWF-CTL-007 — trajectory staleness 0.9 s
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.sub.reference_trajectory (comment: the outage is GAP-PLN-008's since rlm v0.3.55)
- **Statement:** The controller reports a diagnostic ERROR when the last trajectory is older than `cyclic_message_timeout_thr_sec` = 0.9 s. The age is measured from the DDS source timestamp (publish time), not header.stamp, and the ERROR is not linked into the 2.1.0 control diagnostic graph (only `control_state` is), so it is a requirement with no fault reaction here.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/trajectory_follower/trajectory_follower_node.param.yaml:L22 "cyclic_message_timeout_thr_sec: 0.9"
  - autoware_universe@0.53.2:control/autoware_trajectory_follower_node/src/controller_node.cpp:L162 "if (elapsed > cyclic_message_timeout_thr_sec_) {"
  - autoware_utils@1.11.0:autoware_utils_rclcpp/include/autoware_utils_rclcpp/polling_subscriber.hpp:L253 "timestamp_ = rclcpp::Time(message_info.get_rmw_message_info().source_timestamp, RCL_ROS_TIME);"
- **Status:** adopted

### AWF-CTL-008 — lane departure checker 10 Hz
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.lane_departure_checker_node.paths.check.trigger
- **Statement:** The lane departure checker runs on a timer at `update_rate` = 10 Hz.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/lane_departure_checker/lane_departure_checker.param.yaml:L22 "update_rate: 10.0"
  - autoware_universe@0.53.2:control/autoware_lane_departure_checker/src/lane_departure_checker_node/lane_departure_checker_node.cpp:L169-L170 "const auto period_ns = rclcpp::Rate(node_param_.update_rate).period(); timer_ = autoware::agnocast_wrapper::create_timer("
- **Status:** adopted

### AWF-CTL-009 — lane departure checker inputs are polled
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.lane_departure_checker_node.sub.*
- **Statement:** All seven inputs are polling subscribers (agnocast_wrapper default QoS{1}); map and route are transient_local.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_lane_departure_checker/include/autoware/lane_departure_checker/lane_departure_checker_node.hpp:L69 "this, "~/input/lanelet_map_bin", rclcpp::QoS{1}.transient_local());"
  - autoware_core@1.10.0:common/autoware_agnocast_wrapper/include/autoware/agnocast_wrapper/polling_subscriber.hpp:L240 "const rclcpp::QoS & qos = rclcpp::QoS{1})"
- **Status:** adopted

### AWF-CTL-010 — lane departure checker pose timeout 1.0 s
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.lane_departure_checker_node.sub.odometry.{max_publish_age = 11 ms + hop_same_host, max_latency = hop_same_host, max_outage = 989 ms − 2 × hop_same_host} (expressions over the deployment's `$(var hop_same_host)`, GAP-PLT-004; 21, 10 and 969 ms in the sample)
- **Statement:** The checker intends to treat odometry older than 1.0 s as timed out. The implementation computes `stamp - now` and so never fires on stale data (see Upstream defects); the contract states the intended requirement, split into spans (rlm v0.3.55): the kinematic state's publish age (GAP-LOC-001 10 ms tick + GAP-LOC-011 1 ms + one same_host hop), the hop and the rest of the 1.0 s as silence (1000 − 11 ms − 2 hops; 21, 10 and 969 ms at the sample's 10 ms hop).
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_lane_departure_checker/src/lane_departure_checker_node/lane_departure_checker_node.cpp:L220 "constexpr double th_pose_timeout = 1.0;"
- **Status:** adopted

### AWF-CTL-011 — shift decider 0.1 s, hard-coded
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.autoware_shift_decider.paths.decide.trigger
- **Statement:** The shift decider runs on a 0.1 s timer that is hard-coded (no parameter), written as a literal in the contract.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_shift_decider/src/autoware_shift_decider.cpp:L41 "initTimer(0.1);"
- **Status:** adopted

### AWF-CTL-012 — shift decider inputs are polled
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.autoware_shift_decider.sub.*
- **Statement:** control_cmd, state and current_gear are polling subscribers with the default QoS{1}; the decider publishes the gear derived from whatever it last took.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_shift_decider/include/autoware/shift_decider/autoware_shift_decider.hpp:L47-L48 "autoware_control_msgs::msg::Control>(this, "input/control_cmd");"
  - autoware_universe@0.53.2:control/autoware_shift_decider/src/autoware_shift_decider.cpp:L46 "control_cmd_ = sub_control_cmd_->take_data();"
- **Status:** adopted

### AWF-CTL-013 — shift decider gear command QoS
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.autoware_shift_decider.pub.gear_cmd
- **Statement:** The gear command is published depth 1, transient_local.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_shift_decider/src/autoware_shift_decider.cpp:L31-L32 "rclcpp::QoS durable_qos(queue_size); durable_qos.transient_local();"
- **Status:** adopted

### AWF-CTL-014 — gate forwards each command on arrival
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.sub.{auto,external,emergency}_control_cmd, paths.forward_*
- **Statement:** The gate subscribes to the three control command sources with depth 1 and publishes the selected one from inside the subscription callback, so the output rate is the source rate (about 33 Hz in AUTO).
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L118 ""input/auto/control_cmd", 1, std::bind(&VehicleCmdGate::onAutoCtrlCmd, this, _1));"
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L370-L371 "if (current_gate_mode_.data == GateMode::AUTO) { publishControlCommands(auto_commands_);"
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/control-command-control-cmd.md:L72 "publishes each command that it receives on this topic immediately, so this topic has the same rate"
- **Status:** adopted

### AWF-CTL-015 — gate cached inputs
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.sub.{mrm_state,kinematics,acceleration,steering,operation_mode,gate_mode,engage,external_emergency_stop_heartbeat}
- **Statement:** These subscriptions are depth-1 callbacks that only store the latest value (operation mode transient_local), so they are `sampled`; the kinematics subscription uses the absolute name /localization/kinematic_state. onMrmState stores the MRM state and its arrival time, which onTimer's heartbeat check reads.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L100-L102 "kinematics_sub_ = create_subscription<Odometry>( "/localization/kinematic_state", 1, [this](Odometry::SharedPtr msg) { current_kinematics_ = *msg; });"
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L111 ""input/operation_mode", rclcpp::QoS(1).transient_local(),"
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L824 "emergency_state_heartbeat_received_time_ = std::make_shared<rclcpp::Time>(this->now());"
- **Status:** adopted

### AWF-CTL-016 — gate outputs are transient_local
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.pub.*
- **Statement:** All command and status outputs of the gate use QoS{1}.transient_local() (reliable). The component interface spec of /control/command/control_cmd says volatile; AWF documents the mismatch and calls the two compatible.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L60-L61 "rclcpp::QoS durable_qos{1}; durable_qos.transient_local();"
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/control-command-control-cmd.md:L27 "Make sure that the publishers and the subscribers in your system use compatible QoS settings."
- **Status:** adopted

### AWF-CTL-017 — gate timers 10 Hz
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.paths.{command_timer,heartbeat_stop,status}.trigger
- **Statement:** Two timers at `update_rate` = 10 Hz: onTimer (gear, turn indicators, hazard lights, heartbeat checks) and publishStatus. onTimer is written as two timer paths on its one timer: command_timer (its periodic outputs) and heartbeat_stop (the branch that publishes the gate's emergency stop on an MRM heartbeat timeout); the node's exclusive group serialises them.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/vehicle_cmd_gate/vehicle_cmd_gate.param.yaml:L16 "update_rate: 10.0"
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L227 "const auto update_period = 1.0 / declare_parameter<double>("update_rate");"
- **Status:** adopted

### AWF-CTL-018 — gate polled turn/hazard/gear inputs
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.sub.*_{turn_indicators,hazard_lights,gear}_cmd
- **Statement:** The nine turn-indicator, hazard-light and gear inputs (auto, external, emergency) are polling subscribers (QoS{1}) read by onTimer.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.hpp:L162 "autoware_utils::InterProcessPollingSubscriber<TurnIndicatorsCommand> auto_turn_indicator_cmd_sub_{"
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L417 "const auto msg_auto_command_turn_indicator = auto_turn_indicator_cmd_sub_.take_data();"
- **Status:** adopted

### AWF-CTL-019 — MRM state heartbeat 0.5 s at the gate
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.sub.mrm_state.{max_outage,fault_reaction}, paths.heartbeat_stop (a timer path: the check runs in onTimer)
- **Statement:** When no MRM state has arrived for `system_emergency_heartbeat_timeout` = 0.5 s, the gate publishes its own emergency stop. The age is the arrival time of the last message (an application watchdog evaluated on the 10 Hz timer), not header.stamp.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/vehicle_cmd_gate/vehicle_cmd_gate.param.yaml:L17 "system_emergency_heartbeat_timeout: 0.5"
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L460-L461 "is_emergency_state_heartbeat_timeout_ = isHeartbeatTimeout( emergency_state_heartbeat_received_time_, system_emergency_heartbeat_timeout_);"
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L466 "publishEmergencyStopControlCommands();"
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L824 "emergency_state_heartbeat_received_time_ = std::make_shared<rclcpp::Time>(this->now());"
- **Status:** adopted

### AWF-CTL-020 — gate emergency stop command
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.paths.{heartbeat_stop,cmd_watchdog_stop}.safe_state
- **Statement:** The gate emergency stop commands velocity 0 and `emergency_acceleration` = -2.4 m/s² as a step (not passed through the limit filter), with the steering held at the previous command.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/vehicle_cmd_gate/vehicle_cmd_gate.param.yaml:L25 "emergency_acceleration: -2.4"
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L781-L782 "cmd.longitudinal.velocity = 0.0; cmd.longitudinal.acceleration = emergency_acceleration_;"
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L673 "control_cmd_pub_->publish(control_cmd);"
- **Status:** adopted

### AWF-CTL-021 — PID emergency profile
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.paths.odometry_fault_stop.safe_state
- **Statement:** The PID longitudinal controller's emergency state commands `emergency_acc` = -5.0 m/s² reached at `emergency_jerk` = -3.0 m/s³.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/trajectory_follower/longitudinal/pid.param.yaml:L73-L74 "emergency_acc: -5.0 # denotes acceleration"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/trajectory_follower/longitudinal/pid.param.yaml:L74 "emergency_jerk: -3.0"
- **Status:** adopted

### AWF-CTL-022 — transition manager 10 Hz
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.autoware_operation_mode_transition_manager.paths.update.trigger
- **Statement:** The operation mode transition manager runs on a timer at `frequency_hz` = 10 Hz.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/operation_mode_transition_manager/operation_mode_transition_manager.param.yaml:L18 "frequency_hz: 10.0"
  - autoware_universe@0.53.2:control/autoware_operation_mode_transition_manager/src/node.cpp:L42 "const auto period_ns = rclcpp::Rate(declare_parameter<double>("frequency_hz")).period();"
- **Status:** adopted

### AWF-CTL-023 — transition manager inputs are polled
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.autoware_operation_mode_transition_manager.sub.{kinematics,trajectory,trajectory_follower_control_cmd,control_cmd,gate_operation_mode,control_mode_report}
- **Statement:** Six inputs are InterProcessPollingSubscriber with the default QoS{1}.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_operation_mode_transition_manager/src/node.hpp:L58 "autoware_utils::InterProcessPollingSubscriber<Odometry> sub_kinematics_{this, "kinematics"};"
- **Status:** adopted

### AWF-CTL-024 — transition manager input timeout 3.0 s
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.autoware_operation_mode_transition_manager.sub.{kinematics,trajectory,trajectory_follower_control_cmd}.{max_publish_age, max_outage = input_timeout less publish age and hop}, sub.control_cmd.max_outage (input_timeout, hop on top)
- **Statement:** Inputs older than `input_timeout` = 3.0 s (header/command stamp) are left out of the mode-change checks; the only other effect is a WARN log, so no fault reaction is stated. Since rlm v0.3.55 the stamp age is split into three spans: publish age (kinematic state 21 ms, GAP-LOC-001 + GAP-LOC-011 + one same_host hop; trajectory max(190 ms + 3 × hop_same_process + 4 × hop_same_host, 225 ms + 3 × hop_same_host), the slower of the lane-driving route (GAP-PLN-013's stage budgets and their hops since #131) and the parking route (since #133, rlm v0.3.58 `max()`; GAP-PLN-008), 260 ms in the sample; trajectory follower command 7 ms, GAP-CTL-001), the hop (10 ms) and the silence, input_timeout less the two (written `$(param input_timeout) s - 11ms - 2 * $(var hop_same_host) ms`, `- max(190ms + 3 * $(var hop_same_process) ms + 4 * $(var hop_same_host) ms, 225ms + 3 * $(var hop_same_host) ms) - $(var hop_same_host) ms`, `- 7ms - $(var hop_same_process) ms`: 31, 270 and 17 ms at the sample's 10 ms hops). The gate's control_cmd also forwards the operators' external commands, whose publish age starts outside Autoware (the AD API's manual-control publishers, no source latency known), so it keeps input_timeout as the silence with the hop on top and states no publish age.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/operation_mode_transition_manager/operation_mode_transition_manager.param.yaml:L16 "input_timeout: 3.0"
  - autoware_universe@0.53.2:control/autoware_operation_mode_transition_manager/src/node.cpp:L258-L259 "if (input_timeout_ < (now() - kinematics_ptr->header.stamp).seconds()) { RCLCPP_WARN_THROTTLE(get_logger(), *get_clock(), 3000, "Subscribed kinematics is timed out.");"
- **Status:** adopted

### AWF-CTL-025 — operation mode state QoS
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.autoware_operation_mode_transition_manager.pub.operation_mode_state
- **Statement:** /system/operation_mode/state is depth 1, reliable, transient_local by its component interface spec.
- **Citation:**
  - autoware_core@1.10.0:common/autoware_component_interface_specs/include/autoware/component_interface_specs/system.hpp:L49 "static constexpr auto durability = RMW_QOS_POLICY_DURABILITY_TRANSIENT_LOCAL;"
- **Status:** adopted

### AWF-CTL-026 — control mode request: async, bounded by the transition timeout
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.autoware_operation_mode_transition_manager.cli.control_mode_request
- **Statement:** The vehicle control-mode request is sent with async_send_request; the response is taken in a callback. A transition that has not completed after `transition_timeout` = 10.0 s is cancelled on the next timer tick, which bounds the wait.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_operation_mode_transition_manager/src/node.cpp:L116 "cli_control_mode_->async_send_request(request, callback);"
  - autoware_universe@0.53.2:control/autoware_operation_mode_transition_manager/src/node.cpp:L176-L177 "if (transition_timeout_ < (now() - transition_->time).seconds()) { return cancelTransition();"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/operation_mode_transition_manager/operation_mode_transition_manager.param.yaml:L17 "transition_timeout: 10.0"
- **Status:** adopted

### AWF-CTL-027 — transition manager compatibility interfaces
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.autoware_operation_mode_transition_manager.{sub.compat_*,pub.{autoware_engage,gate_mode_cmd},cli.select_external_command}
- **Statement:** The compatibility layer subscribes to the gate engage/gate-mode status and the selector mode (depth 1, cached), publishes /autoware/engage and /control/gate_mode_cmd (depth 1) and calls the selector service asynchronously.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_operation_mode_transition_manager/src/compatibility.cpp:L34-L35 "pub_autoware_engage_ = node->create_publisher<AutowareEngage>("/autoware/engage", 1); pub_gate_mode_ = node->create_publisher<GateMode>("/control/gate_mode_cmd", 1);"
- **Status:** adopted

### AWF-CTL-028 — validator trigger and inputs
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/control_checker.contract.yaml — nodes.control_validator.sub.*
- **Statement:** The validator runs on each /control/command/control_cmd (depth 1 callback); the other inputs are polled with depth 1.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_control_validator/src/control_validator.cpp:L270-L271 "sub_control_cmd_ = create_subscription<Control>( "~/input/control_cmd", 1, std::bind(&ControlValidator::on_control_cmd, this, _1));"
- **Status:** adopted

### AWF-CTL-029 — command latency bound 10 ms
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/control_checker.contract.yaml — nodes.control_validator.sub.control_cmd.{max_outage,fault_reaction}
- **Statement:** The validator flags a command whose stamp is 10 ms or more older than its arrival. The gate keeps the controller stamp (the cycle start), so this bounds controller cycle start -> controller -> gate -> validator. The check runs only in AUTONOMOUS with Autoware control enabled, and its diagnostic is not linked into the 2.1.0 control diagnostic graph.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/control_validator/control_validator.param.yaml:L31 "nominal_latency: 0.01"
  - autoware_universe@0.53.2:control/autoware_control_validator/src/control_validator.cpp:L41-L42 "res.latency = (node.now() - control_cmd.stamp).seconds(); res.is_valid_latency = res.latency < params_.nominal_latency;"
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L621 "filtered_control.stamp = commands.control.stamp;"
  - autoware_universe@0.53.2:control/autoware_trajectory_follower_node/src/controller_node.cpp:L239 "const rclcpp::Time stamp = this->now();"
- **Status:** adopted

### AWF-CTL-030 — AEB 10 Hz
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/control_checker.contract.yaml — nodes.autonomous_emergency_braking.paths.check.trigger
- **Statement:** AEB evaluates on a timer at `aeb_hz` = 10 Hz; its only safety output is the diagnostic aeb_emergency_stop, linked into the control diagnostic graph.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/autoware_autonomous_emergency_braking/autonomous_emergency_braking.param.yaml:L62 "aeb_hz: 10.0"
  - autoware_universe@0.53.2:control/autoware_autonomous_emergency_braking/src/node.cpp:L211-L212 "const double aeb_hz = declare_parameter<double>("aeb_hz"); const auto period_ns = rclcpp::Rate(aeb_hz).period();"
  - autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/control.yaml:L52-L53 "node: autonomous_emergency_braking name: aeb_emergency_stop"
- **Status:** adopted

### AWF-CTL-031 — AEB inputs are polled
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/control_checker.contract.yaml — nodes.autonomous_emergency_braking.sub.*
- **Statement:** All AEB inputs are polling subscribers; the point cloud uses single_depth_sensor_qos (best effort, depth 1), the rest QoS{1}.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_autonomous_emergency_braking/include/autoware/autonomous_emergency_braking/node.hpp:L338-L339 "autoware::agnocast_wrapper::polling::create_polling_subscriber<PointCloud2>( this, "~/input/pointcloud", autoware_utils::single_depth_sensor_qos());"
  - autoware_utils@1.11.0:autoware_utils_rclcpp/include/autoware_utils_rclcpp/polling_subscriber.hpp:L34-L35 "rclcpp::SensorDataQoS qos; qos.get_rmw_qos_profile().depth = 1;"
- **Status:** adopted

### AWF-CTL-032 — collision detector 0.1 s
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/control_checker.contract.yaml — nodes.collision_detector.paths.check.trigger
- **Statement:** The collision detector evaluates in its diagnostic updater, whose period is set to 0.1 s.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_collision_detector/src/node.cpp:L181 "updater_.setPeriod(0.1);"
- **Status:** adopted

### AWF-CTL-033 — collision detector inputs are polled
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/control_checker.contract.yaml — nodes.collision_detector.sub.*
- **Statement:** Odometry, point cloud (sensor QoS), objects and operation mode (transient_local) are polling subscribers.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_collision_detector/include/autoware/collision_detector/node.hpp:L142-L143 "autoware::agnocast_wrapper::polling::create_polling_subscriber<OperationModeState>( this, "/api/operation_mode/state", rclcpp::QoS{1}.transient_local());"
- **Status:** adopted

### AWF-CTL-034 — control evaluator 100 ms, hard-coded
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_evaluator/launch/control_evaluator.contract.yaml — nodes.control_evaluator.paths.evaluate.trigger
- **Statement:** The evaluator runs on a hard-coded 100 ms timer.
- **Citation:**
  - autoware_universe@0.53.2:evaluator/autoware_control_evaluator/src/control_evaluator_node.cpp:L146-L147 "timer_ = autoware::agnocast_wrapper::create_timer( this, get_clock(), 100ms, std::bind(&ControlEvaluatorNode::onTimer, this));"
- **Status:** adopted

### AWF-CTL-035 — control evaluator inputs are polled
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_evaluator/launch/control_evaluator.contract.yaml — nodes.control_evaluator.sub.*
- **Statement:** All inputs are polling subscribers (QoS{1}; route and vector map transient_local).
- **Citation:**
  - autoware_universe@0.53.2:evaluator/autoware_control_evaluator/include/autoware/control_evaluator/control_evaluator_node.hpp:L116 "this, "~/input/route", rclcpp::QoS{1}.transient_local());"
- **Status:** adopted

### AWF-CTL-036 — external command selector: event relay + 10 Hz status
- **Class:** 1 (AWF)
- **Applies to:** autoware_external_cmd_selector/launch/external_cmd_selector.contract.yaml — nodes.external_cmd_selector.{sub.*,paths.status}
- **Statement:** Each local/remote input is a depth-1 subscription whose callback republishes it when its source is selected; a timer at `update_rate` = 10 Hz publishes the selector mode and the diagnostic. Subscriptions and timer share one MutuallyExclusive group.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_external_cmd_selector/src/autoware_external_cmd_selector/external_cmd_selector_node.cpp:L84-L86 "sub_remote_pedals_cmd_ = create_subscription<PedalsCommand>( "~/input/remote/pedals_cmd", 1, bind_on_cmd<PedalsCommand>(&ExternalCmdSelector::on_pedals_cmd, CommandSourceMode::REMOTE),"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/external_cmd_selector/external_cmd_selector.param.yaml:L16 "update_rate: 10.0"
  - autoware_universe@0.53.2:control/autoware_external_cmd_selector/src/autoware_external_cmd_selector/external_cmd_selector_node.cpp:L136-L139 "const auto period_ns = rclcpp::Rate(update_rate).period(); timer_ = autoware::agnocast_wrapper::create_timer( this, get_clock(), period_ns, std::bind(&ExternalCmdSelector::on_timer, this), callback_group_subscribers_);"
- **Status:** adopted

### AWF-CTL-037 — external command selector outputs
- **Class:** 1 (AWF)
- **Applies to:** autoware_external_cmd_selector/launch/external_cmd_selector.contract.yaml — nodes.external_cmd_selector.pub.*
- **Statement:** All outputs are published with depth 1.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_external_cmd_selector/src/autoware_external_cmd_selector/external_cmd_selector_node.cpp:L39 "pub_pedals_cmd_ = create_publisher<PedalsCommand>("~/output/pedals_cmd", 1);"
- **Status:** adopted

### AWF-CTL-038 — external command converter: pedals-triggered
- **Class:** 1 (AWF)
- **Applies to:** autoware_external_cmd_converter/launch/external_cmd_converter.contract.yaml — nodes.external_cmd_converter.{sub.{pedals_cmd,heartbeat},pub.control_cmd,paths.convert}
- **Statement:** The converter publishes one control command per pedals message (depth 1); the heartbeat callback only stamps its arrival.
- **Citation:**
  - autoware_universe@0.53.2:vehicle/autoware_external_cmd_converter/src/node.cpp:L31-L33 "cmd_pub_ = create_publisher<Control>("out/control_cmd", rclcpp::QoS{1}); pedals_cmd_sub_ = create_subscription<PedalsCommand>( "in/pedals_cmd", 1, std::bind(&ExternalCmdConverterNode::on_pedals_cmd, this, _1));"
  - autoware_universe@0.53.2:vehicle/autoware_external_cmd_converter/src/node.cpp:L80-L81 "if (msg->ready) { latest_heartbeat_received_time_ = std::make_shared<rclcpp::Time>(this->now());"
- **Status:** adopted

### AWF-CTL-039 — external command converter diagnostic 10 Hz
- **Class:** 1 (AWF)
- **Applies to:** autoware_external_cmd_converter/launch/external_cmd_converter.contract.yaml — nodes.external_cmd_converter.paths.topic_status.trigger
- **Statement:** A timer at `timer_rate` = 10 Hz forces the diagnostic update.
- **Citation:**
  - autoware_universe@0.53.2:vehicle/autoware_external_cmd_converter/launch/external_cmd_converter.launch.py:L56 "default_value="10.0","
  - autoware_universe@0.53.2:vehicle/autoware_external_cmd_converter/src/node.cpp:L41 "const double timer_rate = declare_parameter<double>("timer_rate");"
- **Status:** adopted

### AWF-CTL-040 — external command converter polled inputs
- **Class:** 1 (AWF)
- **Applies to:** autoware_external_cmd_converter/launch/external_cmd_converter.contract.yaml — nodes.external_cmd_converter.sub.{steering_cmd,odometry,gear_cmd,current_gate_mode}
- **Statement:** Four inputs are polling subscribers with the default QoS{1}.
- **Citation:**
  - autoware_universe@0.53.2:vehicle/autoware_external_cmd_converter/include/autoware_external_cmd_converter/node.hpp:L68-L69 "autoware::agnocast_wrapper::polling::create_polling_subscriber<SteeringCommand>( this, "in/steering_cmd");"
- **Status:** adopted

### AWF-CTL-041 — external command timeouts 1.0 s / 3.0 s (diagnostic)
- **Class:** 1 (AWF)
- **Applies to:** autoware_external_cmd_converter/launch/external_cmd_converter.contract.yaml — nodes.external_cmd_converter.sub.{pedals_cmd,heartbeat}.max_outage
- **Statement:** While the gate mode is EXTERNAL, the converter reports ERROR when no pedals command arrived for `control_command_timeout` = 1.0 s or no heartbeat for `emergency_stop_timeout` = 3.0 s (arrival times). This is a diagnostic only; it is linked into /autoware/control/local and /remote.
- **Citation:**
  - autoware_universe@0.53.2:vehicle/autoware_external_cmd_converter/launch/external_cmd_converter.launch.py:L66 "default_value="1.0","
  - autoware_universe@0.53.2:vehicle/autoware_external_cmd_converter/launch/external_cmd_converter.launch.py:L71 "default_value="3.0","
  - autoware_universe@0.53.2:vehicle/autoware_external_cmd_converter/src/node.cpp:L43-L44 "control_command_timeout_ = declare_parameter<double>("control_command_timeout"); emergency_stop_timeout_ = declare_parameter<double>("emergency_stop_timeout");"
- **Status:** adopted

### AWF-CTL-042 — vehicle command interface QoS
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — topics.command/control_cmd.qos
- **Statement:** /control/command/control_cmd is depth 1, reliable (volatile in the spec; see AWF-CTL-016) at a design rate of 33 Hz.
- **Citation:**
  - autoware_core@1.10.0:common/autoware_component_interface_specs/include/autoware/component_interface_specs/control.hpp:L37-L38 "static constexpr size_t depth = 1; static constexpr auto reliability = RMW_QOS_POLICY_RELIABILITY_RELIABLE;"
  - autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/control-command-control-cmd.md:L7 "rate: 33"
- **Status:** adopted

### AWF-CTL-043 — control_container concurrency
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml, autoware_control_launch/launch/command_gate.contract.yaml — nodes.{controller_node_exe,vehicle_cmd_gate}.concurrency
- **Statement:** /control/control_container is a multi-threaded component container: the controller, the gate and the transition manager run in parallel on its threads. Each of them creates its timers and subscriptions without a callback group, so each node's callbacks are in its default MutuallyExclusive group and serialize.
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_launch/launch/control.launch.xml:L55 "<arg name="use_multithread" default="true" description="use multithread"/>"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_launch/launch/control.launch.xml:L66 "<node_container pkg="$(var container_package)" exec="$(var container_executable)" name="control_container" namespace=""/>"
  - autoware_universe@0.53.2:control/autoware_trajectory_follower_node/src/controller_node.cpp:L125-L126 "timer_control_ = rclcpp::create_timer( this, get_clock(), period_ns, std::bind(&Controller::callbackTimerControl, this));"
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L230-L231 "timer_ = rclcpp::create_timer(this, get_clock(), period_ns, std::bind(&VehicleCmdGate::onTimer, this));"
- **Status:** adopted

### AWF-CTL-044 — gate pause/stop status QoS
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.pub.{is_paused,is_start_requested,is_stopped}
- **Statement:** The pause and moderate-stop status topics are depth 1, reliable, transient_local by their component interface specs.
- **Citation:**
  - autoware_universe@0.53.2:common/autoware_component_interface_specs_universe/include/autoware/component_interface_specs_universe/control.hpp:L64-L66 "static constexpr size_t depth = 1; static constexpr auto reliability = RMW_QOS_POLICY_RELIABILITY_RELIABLE; static constexpr auto durability = RMW_QOS_POLICY_DURABILITY_TRANSIENT_LOCAL;"
- **Status:** adopted

### AWF-CTL-045 — PID longitudinal delay compensation 100 ms
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.paths.odometry_fault_stop.safe_state.settle.response; autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.paths.{cmd_watchdog_stop,heartbeat_stop}.safe_state.settle.response; docs/odd.md (the 100 ms actuation response)
- **Statement:** The PID longitudinal controller models a 0.1 s delay from its command to the vehicle's longitudinal response (`delay_compensation_time`). It is the only actuation delay Autoware states for the control stop paths, so the contracts use it as their settle response until a deployment measures its own (#25).
- **Citation:**
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/trajectory_follower/longitudinal/pid.param.yaml:L16 "delay_compensation_time: 0.1 # {OVERRIDE}"
- **Status:** adopted

### AWF-CTL-046 — is_stopped is read only by the predicted path checker, off by default
- **Class:** 1 (AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — deviations (topics./control/vehicle_cmd_gate/is_stopped)
- **Statement:** The gate's moderate-stop interface publishes /control/vehicle_cmd_gate/is_stopped. Its only subscriber in Autoware 2.1.0 is predicted_path_checker, which control_checker.launch.xml starts only with launch_predicted_path_checker (false by default and in the default control preset). The topic has no subscriber in the default deployment.
- **Citation:**
  - autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/moderate_stop_interface.cpp:L24 "adaptor.init_pub(pub_is_stopped_);", L39 "pub_is_stopped_->publish(stop_state_);"
  - autoware_universe@0.53.2:control/autoware_predicted_path_checker/src/predicted_path_checker_node/predicted_path_checker_node.cpp:L41 "adaptor.init_sub(sub_stop_state_, this, &PredictedPathCheckerNode::onIsStopped);"
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_launch/launch/control_checker/control_checker.launch.xml:L7 "<arg name=\"launch_predicted_path_checker\" default=\"false\"/>", L91
  - autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/preset/default_preset.yaml:L35-L36 "name: launch_predicted_path_checker" "default: \"false\""
- **Status:** adopted (kept as a deviation; becomes a no-match warning if a deployment enables the checker and its contract is written)

## Class 2 — missing from AWF

### GAP-CTL-001 — controller path budget 7 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.paths.control.max_latency
- **Statement:** One control cycle (take of the polled inputs to publish of control_cmd) completes within 7 ms.
- **Reason:** AWF bounds the whole interval "controller cycle start -> gate -> validator" at 10 ms (AWF-CTL-029) but places no budget on any node, and its check is a diagnostic outside the diag graph. A budget on the node path is what a realizer can supervise and a scheduler can allocate. Arithmetic: 10 ms = controller 7 ms + gate 2 ms (GAP-CTL-002) + two intra-host DDS hops at 0.5 ms each. The controller's own 0.5 s overrun guard (timeout_thr_sec, trajectory_follower_node.param.yaml L21) is 16 control periods and cannot serve as the deadline.
- **Inputs:** AWF-CTL-029, AWF-CTL-001
- **Status:** proposed (split of the 10 ms needs a measurement on the target: play_launch measure)
- **Autoware 2.1.0 meets it:** unknown — measure (no per-cycle budget or guard; the only overrun check is isTimeOut with timeout_thr_sec 0.5 s, controller_node.cpp L199-L215)

### GAP-CTL-002 — gate forwarding budget 2 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.paths.forward_{auto,external,emergency}.max_latency
- **Statement:** The gate forwards (filters and publishes) a command within 2 ms of taking it.
- **Reason:** The gate is on every command and every MRM stop (AWF-CTL-014); without a budget its share of AWF's 10 ms (AWF-CTL-029) is unallocated and the MT container may delay it behind status timers. 2 ms is the remainder of GAP-CTL-001's split.
- **Inputs:** AWF-CTL-029, GAP-CTL-001
- **Status:** proposed (measurement)
- **Autoware 2.1.0 meets it:** unknown — measure (onAutoCtrlCmd forwards inline through publishControlCommands, vehicle_cmd_gate.cpp L365-L371; never timed)

### GAP-CTL-003 — at most one skipped control cycle in a row
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.paths.control.miss
- **Statement:** The control path may miss (skip or overrun) at most one cycle in a row.
- **Reason:** The PID controller integrates with dt clamped to [0.5, 2.0] x ctrl_period: autoware_universe@0.53.2:control/autoware_pid_longitudinal_controller/src/pid_longitudinal_controller.cpp:L681 "const double max_dt = config.longitudinal_ctrl_period * 2.0;". One skipped cycle gives dt = 2 x 30 ms and is still integrated correctly; two in a row give dt = 90 ms clamped to 60 ms, so the integrator, the jerk filter and the MPC steering-rate step (which also assumes one ctrl_period per step) silently mis-integrate. The controller skips a cycle whenever an input is missing or MPC/PID fails (controller_node.cpp L244-L276).
- **Inputs:** AWF-CTL-001
- **Status:** adopted (derived)
- **Autoware 2.1.0 meets it:** unknown — measure (callbackTimerControl returns without publishing on a missing input, solver failure or isTimeOut, controller_node.cpp L244-L276; nothing bounds consecutive skips)

### GAP-CTL-004 — controller odometry age 100 ms with a reaction
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.sub.current_odometry.{max_publish_age = 11 ms + hop_same_host, max_latency = hop_same_host, max_outage = 100 ms − hop_same_host, fault_reaction} (hop_same_host the deployment's `$(var hop_same_host)`, GAP-PLT-004; 21, 10 and 90 ms in the sample)
- **Statement:** The controller shall not use odometry that was published more than 100 ms earlier (max_latency + max_outage: the hop and the silence since the last on-time take), and the kinematic state is published at most 21 ms after its header.stamp (max_publish_age), so the odometry used is at most 121 ms old by its stamp; on omission or late odometry it shall command its emergency stop (path odometry_fault_stop) in the next control cycle: one 30 ms period plus the path's 7 ms (37 ms).
- **Reason:** The controller never checks odometry age and the polling cache returns the last pose forever (AWF-CTL-002), so a dead localizer leaves MPC/PID tracking a frozen pose. Arithmetic, by span (rlm v0.3.55: the data age at the take is at most max_publish_age + max_latency + max_outage, three disjoint spans): silence and hop, 100 ms: the EKF publishes at 50 Hz (autoware_launch@0.53.0:autoware_universe_launch/autoware_localization_config/config/ekf_localizer.param.yaml:L19 "predict_frequency: 50.0"); allow 3 EKF periods (60 ms: two lost outputs) + one control period of waiting in the cache (30 ms) + 10 ms for the hop, the bound of the same_host link (GAP-PLT-004; 10 ms in the sample, unsourced). These periods count no publish age; the earlier "100 ms by header.stamp" wording left it out. Publish age, 21 ms: the EKF stamps each output with its tick (AWF-LOC-007) and publishes within its 10 ms tick budget (GAP-LOC-001), then one same_host hop (10 ms in the sample) and stop_filter's 1 ms (GAP-LOC-011). At the ODD speed (docs/odd.md) the 121 ms are 0.121 s x odd_speed of unobserved motion (0.50 m at the sample 4.17 m/s; 0.42 m without the publish age).
- **Inputs:** AWF-CTL-001, AWF-CTL-002, AWF-LOC-007, GAP-LOC-001, GAP-LOC-011, GAP-PLT-004
- **Status:** proposed (HARA for the tolerable unobserved distance; needs a code change: an age check in Controller::processData)
- **Autoware 2.1.0 meets it:** no — Controller::processData (controller_node.cpp L171-L196) only checks that take_data() returned a message; add a 100 ms header.stamp age check and the stop reaction

### GAP-CTL-005 — controller emergency stop on stale odometry
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.paths.odometry_fault_stop
- **Statement:** The reaction of GAP-CTL-004 runs in the control cycle budget (7 ms) and commands the PID emergency profile; its settle is the jerk-limited stop from the ODD speed (docs/odd.md) at the node's own emergency_acc and emergency_jerk (derived by vehicle.braking), plus 0.1 s actuation delay. Sample configuration: 1.67 s.
- **Reason:** Without a defined reaction the age check of GAP-CTL-004 detects nothing. Settle arithmetic with the PID emergency profile (AWF-CTL-021: a = 5.0 m/s^2 at j = 3.0 m/s^3) from the ODD speed v0 = 4.17 m/s (docs/odd.md): the jerk ramp alone sheds a^2/(2j) = 4.17 m/s, so the vehicle stops inside it at t = sqrt(2 v0 / j) = sqrt(2 x 4.17 / 3.0) = 1.67 s -> 1.7 s. (At the gate's filter limit of 25 m/s it would be 5.83 s.) Response: the 0.1 s longitudinal delay the PID models (AWF-CTL-045).
- **Inputs:** AWF-CTL-021, AWF-CTL-045, GAP-CTL-004, GAP-CTL-001
- **Status:** adopted (derived; the path needs the code change of GAP-CTL-004)
- **Autoware 2.1.0 meets it:** no — a stale input only makes callbackTimerControl return; a path that commands the PID emergency profile must be added (with GAP-CTL-004)

### GAP-CTL-006 — steering report age 130 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.sub.current_steering.max_outage; autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.sub.steering.max_outage
- **Statement:** Controller and gate shall not use a steering report published more than 130 ms earlier (max_latency, the same_host hop `$(var hop_same_host) ms`, + max_outage, 130 ms less the hop; 10 + 120 ms in the sample). The report's own age at publication (capture to publish, the vehicle interface's) adds to it and is not bounded here: no AWF document or register entry gives the vehicle's source latency, so no max_publish_age is written.
- **Reason:** Unchanged arithmetic, now read as the span after publication (rlm v0.3.55 splits the data age into max_publish_age + max_latency + max_outage): AWF documents that both read the latest steering angle and do not check its age: autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/vehicle-status-steering-status.md:L23 "read the latest steering angle and do not check its age". MPC uses the measured steer as its initial state and the gate's steer-difference filter and stop command use it, so a frozen report biases both. Arithmetic on the 30 Hz floor of GAP-VEH-002 (which rejects the 10 Hz design value, same file L7 "rate: 10 (design value)"): 3 periods of 33 ms = 100 ms (the bound of GAP-VEH-003) + one 30 ms control period the report can wait in the cache before the controller polls it or the gate forwards the next command (AWF-CTL-001) = 130 ms; the contracts write 120 ms of outage plus the bound of the same_host link (GAP-PLT-004; 10 ms in the sample, unsourced). The publish age would be the external status topic's `external.source_latency`, a fact of the vehicle; rlm v0.3.55 takes it only as a literal on the topic, so a deployment cannot pass it as a launch argument, and a guessed number is not written.
- **Inputs:** GAP-VEH-002, GAP-VEH-003, AWF-CTL-001
- **Status:** proposed (multiplier 3 is a choice; rests on the 30 Hz floor of GAP-VEH-002, itself proposed)
- **Autoware 2.1.0 meets it:** no — processData has no steering age check and the gate's steering subscription only stores steering_tire_angle (vehicle_cmd_gate.cpp L107-L109); both need the 130 ms age check

### GAP-CTL-007 — gate detects a silent controller (90 ms)
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.sub.auto_control_cmd.{qos.deadline,qos.liveliness,qos.lease_duration,fault_reaction}
- **Statement:** The gate requests a QoS deadline and a manual-by-topic liveliness lease of 90 ms on the controller command and, while the gate mode is AUTO and the gate is engaged (operation mode AUTONOMOUS), reacts to a miss with its emergency stop (path cmd_watchdog_stop) within 100 ms.
- **Reason:** The gate is purely event-driven on this input (AWF-CTL-014): when the controller skips cycles, the gate publishes nothing and the vehicle holds the last command. Today only topic_state_monitor (timeout 1.0 s, autoware_launch@0.53.0:autoware_launch/config/system/component_state_monitor/topics.yaml:L116 "timeout: 1.0") -> diag graph -> MRM notices, i.e. more than 1 s open loop (odd_speed x 1 s of open loop; 4.2 m at the sample 4.17 m/s). Arithmetic: with one allowed miss (GAP-CTL-003) the longest normal gap is 2 x 30 ms + 7 ms path jitter = 67 ms; the deadline is the next whole period, 3 x 30 ms = 90 ms. The reaction is limited to AUTONOMOUS and engaged because the controller also skips cycles while it has no trajectory (before a route; controller_node.cpp L244-L249) with the gate still in AUTO, and publishEmergencyStopControlCommands turns the hazard lights on (vehicle_cmd_gate.cpp L661-L664): an unconditional stop in AUTO would flash the hazards of a parked, unrouted vehicle. Once disengaged, the gate already outputs a stop command (L602-L604).
- **Inputs:** GAP-CTL-003, GAP-CTL-001
- **Status:** adopted (derived; needs a code change: QoS deadline/liveliness on the subscription and an event callback)
- **Autoware 2.1.0 meets it:** no — no deadline or liveliness QoS anywhere under control/; the gate is purely event-driven on auto_control_cmd (vehicle_cmd_gate.cpp L365-L371); needs the requested deadline/lease and a stop while in AUTO, engaged and AUTONOMOUS

### GAP-CTL-008 — controller offers deadline and lease 70 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/trajectory_follower.contract.yaml — nodes.controller_node_exe.pub.control_cmd.qos.{deadline,liveliness,lease_duration}
- **Statement:** The controller offers a QoS deadline and a manual-by-topic lease of 70 ms on its command.
- **Reason:** DDS reports a requested deadline only when the offer is at most the request (play_launch qos-match): 67 ms (GAP-CTL-007 arithmetic) rounded up to 70 ms <= 90 ms requested.
- **Inputs:** GAP-CTL-007
- **Status:** adopted (derived)
- **Autoware 2.1.0 meets it:** no — control_cmd is published with QoS{1}.transient_local() only (controller_node.cpp L104-L105); the node must offer the 70 ms deadline and a manual-by-topic lease

### GAP-CTL-009 — gate watchdog stop path
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.paths.cmd_watchdog_stop
- **Statement:** On a missed QoS deadline of the auto command (GAP-CTL-007) or of the external command (GAP-CTL-010), in the modes where those entries apply, the gate publishes its emergency stop (AWF-CTL-020) and hazard lights from the deadline event's callback within 2 ms, and repeats it on every further event until commands resume. The stop is released by the event, never by a take of either input (contract: `trigger: { event: { deadline_missed: [auto_control_cmd, external_control_cmd] } }`, ros-contract K54, #162).
- **Reason:** An event-callback reaction avoids the up-to-100 ms wait for the gate timer that the existing MRM heartbeat path pays (GAP-CTL-011). Same 2 ms budget as forwarding (GAP-CTL-002). Today the gate stop is a single publish per call; without the repeat, the vehicle-side 100 ms watchdog (GAP-VEH-001) sees silence after one stop command.
- **Inputs:** GAP-CTL-002, GAP-CTL-007, GAP-CTL-010, AWF-CTL-020
- **Status:** adopted (design; needs a code change)
- **Autoware 2.1.0 meets it:** no — the gate has no watchdog-event callback; publishEmergencyStopControlCommands is only called from onTimer on the MRM heartbeat timeout (vehicle_cmd_gate.cpp L458-L467), one publish per call; the callback must repeat it on every event until commands resume

### GAP-CTL-010 — gate rejects stale external commands (1 s)
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.sub.external_control_cmd.{max_outage,qos.deadline,fault_reaction}; autoware_launch/launch/*.system.posix.yaml — realization.nodes./control/vehicle_cmd_gate.fault_reaction.external_control_cmd (mechanism qos)
- **Statement:** While in EXTERNAL, the gate shall stop (cmd_watchdog_stop) when the external control command is older than 1 s, starting the stop within 100 ms of detection. The gate detects the silence with a requested QoS deadline of 1000 ms − hop_same_host (mechanism `qos`), so the deadline event starts the stop.
- **Reason:** The converter's 1.0 s pedals timeout and 3.0 s heartbeat timeout are diagnostics only (AWF-CTL-041) and the gate's own external heartbeat check is disabled by default (autoware_launch@0.53.0:autoware_universe_launch/autoware_control_launch/launch/control.launch.xml:L14 "<arg name="check_external_emergency_heartbeat" default="false"/>"). A lost operator link leaves the vehicle executing the last command. 1 s re-uses AWF's own pedals timeout as the bound so the gate acts where the converter only reports. The fault reaction covers omission only (`on: [omission]`): the entry asks for a stop on a silent link, not on one late command, which still arrives and is forwarded. A deadline-triggered stop cannot serve `late` (a command that arrives resets the deadline), so stating it would charge the 990 ms deadline against the 100 ms bound for a reaction the requirement never asked for (#162).
- **Inputs:** AWF-CTL-041
- **Status:** proposed (a teleoperation HARA will likely ask for less, e.g. 200 ms)
- **Autoware 2.1.0 meets it:** no — onRemoteCtrlCmd forwards with no age check (vehicle_cmd_gate.cpp L374-L380); the external heartbeat check is off by default and the converter timeout is a diagnostic only. Autoware's own bound does not hold it either: the converter tolerates 1000 ms of silence on its pedals input (control_command_timeout, AWF-CTL-041, measured by arrival at the converter, autoware_universe@0.53.2:vehicle/autoware_external_cmd_converter/src/node.cpp:L90 "latest_cmd_received_time_ = std::make_shared<rclcpp::Time>(this->now());"), and the command still crosses the conversion (2 ms, GAP-CTL-019) and one same_host hop before the gate: 1000 + 2 + hop_same_host = 1012 ms at the sample deployment, against this entry's 1000 ms − hop_same_host = 990 ms outage at the gate. The checker charges the converter's largest path (the 100 ms diagnostic timer), 1110 ms. Kept as an `outage-tightness` deviation on operator_pedals_to_gate (external_command.contract.yaml); finding #134. Not relaxed: the 1 s is AWF's own bound, and it must hold where the command is executed.

### GAP-CTL-011 — MRM heartbeat reaction hop within 200 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.sub.mrm_state.fault_reaction.within
- **Statement:** From the moment the MRM state is 0.5 s old (the detection, AWF-CTL-019) to the gate's emergency stop on its output: at most 200 ms.
- **Reason:** AWF gives only the 0.5 s threshold (AWF-CTL-019); the check is evaluated in onTimer at 10 Hz (AWF-CTL-017), so the reaction is the timer path heartbeat_stop, a polled reaction (rlm v0.3.44, K34): the timeout is seen at the next release, one period (100 ms) plus the timer's release jitter (0 until play_launch measure states it), and the stop is published within the path's 100 ms deadline (GAP-CTL-020): 100 + 0 + 100 = 200 ms. The earlier 600 ms was 0.5 s detection + 0.1 s tick with the tick folded into an input-triggered path whose 100 ms max_latency assumed zero work; under K34 `within` bounds the hop only (the 0.5 s is the detector's FDTI, charged separately), and the path's own deadline is charged. Detection + hop: 0.5 + 0.2 = 0.7 s worst case from the last MRM state (previously stated as 0.6 s).
- **Inputs:** AWF-CTL-017, AWF-CTL-019, GAP-CTL-020
- **Status:** adopted (derived)
- **Autoware 2.1.0 meets it:** yes — onTimer at update_rate 10 Hz checks system_emergency_heartbeat_timeout 0.5 s and calls publishEmergencyStopControlCommands (vehicle_cmd_gate.cpp L458-L467); only after isDataReady() has passed once

### GAP-CTL-012 — gate emergency stop settle, ODD speed over emergency_acceleration
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.paths.{heartbeat_stop,cmd_watchdog_stop}.safe_state.settle
- **Statement:** From the gate emergency command to standstill: odd_speed / |emergency_acceleration| plus 0.1 s actuation delay, both read from the launch tree (docs/odd.md). Sample configuration: 4.17 / 2.4 = 1.74 s.
- **Reason:** The plant settle is needed for every fault-reaction-time check that ends at the gate. Arithmetic: v0 = 4.17 m/s (ODD baseline, docs/odd.md, from AWF-SYS-037), a = 2.4 m/s^2 (AWF-CTL-020), commanded as a step: 4.17 / 2.4 = 1.74 s at the sample configuration. Response 0.1 s, the PID delay_compensation_time (AWF-CTL-045), as in GAP-CTL-005. The gate's own velocity limit (autoware_launch@0.53.0:autoware_universe_launch/autoware_control_config/config/vehicle_cmd_gate/vehicle_cmd_gate.param.yaml:L29 "vel_lim: 25.0") is a filter limit, not the ODD: at 25 m/s the same stop takes 10.42 s, which no derived FTTI covers. The contract writes the quotient, so the checker re-derives it for every deployment.
- **Inputs:** AWF-CTL-020, AWF-CTL-045
- **Status:** adopted (derived)
- **Autoware 2.1.0 meets it:** unknown — measure (the gate commands the -2.4 m/s^2 step; time to standstill depends on the vehicle's actuators)

### GAP-CTL-013 — arrival curves of gate inputs from outside control
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.vehicle_cmd_gate.sub.{emergency_control_cmd,mrm_state,kinematics,acceleration,steering}.arrival_curve
- **Statement:** The gate absorbs: emergency control_cmd 30 Hz, MRM state 10 Hz, kinematics and acceleration 50 Hz, steering 50 Hz, each with burst 2.
- **Reason:** These are event callbacks in the shared multi-threaded container (AWF-CTL-043); without a sporadic bound nothing limits how much of the container a second publisher or a replay can take from the 30 ms controller. Rates from the publishers: autoware_launch@0.53.0:autoware_launch/config/system/mrm_emergency_stop_operator/mrm_emergency_stop_operator.param.yaml:L16 "update_rate: 30"; autoware_launch@0.53.0:autoware_launch/config/system/mrm_handler/mrm_handler.param.yaml:L18 "update_rate: 10"; EKF 50 Hz (GAP-CTL-004); steering: autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/components/vehicle/index.md:L108 "publishes them at 40 Hz" (rounded up to 50 Hz). Burst 2 absorbs one late tick.
- **Inputs:** AWF-CTL-043
- **Status:** adopted (rates derived; burst chosen. The steering 50 Hz is an assumed upper bound: GAP-VEH-002 sets only a 30 Hz floor and no vehicle entry bounds the steering rate from above)
- **Autoware 2.1.0 meets it:** partly — the publishers run at the stated rates (operator 30 Hz, mrm_handler 10 Hz, EKF 50 Hz), but nothing bounds bursts on the gate's depth-1 callbacks (vehicle_cmd_gate.cpp L93-L118)

### GAP-CTL-014 — arrival curves of operator inputs
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_external_cmd_selector/launch/external_cmd_selector.contract.yaml — nodes.external_cmd_selector.sub.*.arrival_curve; autoware_external_cmd_converter/launch/external_cmd_converter.contract.yaml — nodes.external_cmd_converter.sub.{pedals_cmd,heartbeat}.arrival_curve
- **Statement:** The external command selector and converter absorb at most 50 Hz with a burst of 5 per operator input.
- **Reason:** The AD API manual-control and remote interfaces state no rate (the interface list leaves the rate open), so the event callbacks have no bound and cannot be scheduled or protected against a flooding client. 50 Hz exceeds the 33 Hz command rate an operator command needs to keep up with the vehicle loop; burst 5 absorbs network jitter of a remote link.
- **Status:** proposed (the operator client must be held to it)
- **Autoware 2.1.0 meets it:** no — the selector and converter callbacks have no rate or burst limit and the AD API states no operator rate; limiting must be added in the nodes or the middleware

### GAP-CTL-015 — AEB input freshness with a reaction
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/control_checker.contract.yaml — nodes.autonomous_emergency_braking.sub.{pointcloud,velocity}.{max_outage,fault_reaction}, sub.pointcloud.max_publish_age = lidar_scan_period + 85 ms + 6 × hop_same_process + hop_same_host (GAP-PER-003; the deployment's launch arguments, docs/odd.md; 255 ms in the sample), sub.pointcloud.max_outage = 3 × lidar_scan_period − hop_same_host, sub.velocity.max_outage = 200 ms − hop_same_host (290 and 190 ms in the sample)
- **Statement:** AEB shall treat a point cloud published more than 300 ms earlier, or a velocity report published more than 200 ms earlier (max_latency + max_outage), as a fault and report ERROR (path input_fault) within one AEB period plus the path's deadline (200 ms). The obstacle cloud is itself up to 255 ms old at publication at the sample deployment (max_publish_age, GAP-PER-003 and its hops), so the cloud used is at most 555 ms old by its stamp; the velocity report's publish age is the vehicle's and is not bounded here (as GAP-CTL-006).
- **Reason:** With a missing input AEB returns "no collision" and reports OK: autoware_universe@0.53.2:control/autoware_autonomous_emergency_braking/src/node.cpp:L452 "const std::string error_msg = "[AEB]: No Collision";" (reached through checkCollision returning false at L470-L471 when fetchLatestData fails), and it uses stale cached data otherwise. The point-cloud timeout was requested in https://github.com/autowarefoundation/autoware_universe/issues/5633 and is still absent. AEB is the last-resort function, so failing silent defeats it. Point cloud: 300 ms = 3 periods of the 10 Hz LiDAR cycle. Velocity, on the 30 Hz floor of GAP-VEH-002 (which rejects the 10 Hz design value, autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/vehicle-status-velocity-status.md:L7 "rate: 10 (design value)"): 3 periods of 33 ms = 100 ms age at receipt (GAP-VEH-003) + one 100 ms AEB period the report can wait in the polling cache (AWF-CTL-030) = 200 ms. The contract writes the outage as the age bound less the bound of the same_host link (GAP-PLT-004; 10 ms in the sample, unsourced): 290 ms and 190 ms. The check runs where fetchLatestData takes the caches, from the timer (a polled reaction, rlm K34; play_launch a115600c rejects a sampled input that also triggers a path), so the reaction hop is one 100 ms tick (+ jitter, 0 until measured) + input_fault's 100 ms deadline (GAP-CTL-016) = 200 ms.  Spans (rlm v0.3.55): the 300 ms and 200 ms were derived from periods (3 LiDAR periods; 3 report periods + one AEB period) and count no publish age, so they are the hop + silence after publication; as for the planners' cloud input (GAP-PLN-014, #77), no silence can keep a cloud within 300 ms of its stamp once its 185 ms publish age counts. Since #131 the publish age adds the seven hops the walk crosses, from the deployment (6 same_process, 1 same_host; GAP-PER-003, GAP-PLT-004), 255 ms at the sample deployment, which the walk composes exactly (the former deviation is gone). The outage is derived from LiDAR periods, not from the publish age, so it is unchanged.
- **Inputs:** AWF-CTL-030, AWF-CTL-031, GAP-VEH-002, GAP-VEH-003
- **Status:** proposed (multiplier and code change)
- **Autoware 2.1.0 meets it:** no — fetchLatestData (autonomous_emergency_braking node.cpp L349-L417) checks presence, never age; a missing input yields "[AEB]: No Collision" OK; add the 300 ms (point cloud) and 200 ms (velocity) age checks and an ERROR

### GAP-CTL-016 — AEB input fault reported within one period
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/control_checker.contract.yaml — nodes.autonomous_emergency_braking.paths.input_fault.max_latency
- **Statement:** The input-fault ERROR is published by the next diagnostic update, at most 1/aeb_hz = 100 ms after detection.
- **Reason:** AEB publishes diagnostics only from its timer (updater force_update in onTimer, node.cpp L277-L280); input_fault is that timer path reading the point cloud and velocity caches, and its implicit deadline is one period (GAP-CTL-020). The wait for the tick is charged separately in the reaction hop (GAP-CTL-015).
- **Inputs:** AWF-CTL-030, GAP-CTL-015
- **Status:** adopted (derived)
- **Autoware 2.1.0 meets it:** partly — the updater is force_update'd on every AEB tick (node.cpp L277-L279), so a fault would be reported within one period, but no input-fault ERROR exists yet (GAP-CTL-015)

### GAP-CTL-017 — trajectory/odometry to vehicle command 40 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/control.contract.yaml — event_chains.{trajectory_to_command,odometry_to_command}.max_latency
- **Statement:** From a new trajectory or a new odometry sample to the vehicle command that uses it: at most 40 ms.
- **Reason:** AWF has no response-time bound for control (the temporal metric table lists control only as a rate, AWOV-012). The controller compensates fixed delays only (MPC input_delay rounded to whole periods, autoware_universe@0.53.2:control/autoware_mpc_lateral_controller/src/mpc_lateral_controller.cpp:L77 "const double delay_step = std::round(config.input_delay / m_mpc->m_ctrl_period);"; PID delay_compensation_time 0.1 s), so unmodelled delay becomes tracking error. Arithmetic: sampling wait in the controller's cache up to one ctrl_period (30 ms) + controller 7 ms (GAP-CTL-001) + gate 2 ms (GAP-CTL-002) + two local hops 0.5 ms each = 40 ms. The checker (play_launch a115600c, rlm v0.3.50) charges a sampled read on the paths that name it in `reads:` (#31): the gate's forward paths read the kinematics, acceleration and steering caches in publishControlCommands/filterControlCommand (vehicle_cmd_gate.cpp L595-L718), and heartbeat_stop (the 10 Hz onTimer, publishEmergencyStopControlCommands L639-L677, built from prev_control_cmd_) no longer starts a route. Through forward_auto and the controller the chain is 39 ms (30 ms controller period + 9 ms controller and gate) against 40 ms. The bound is the controller's, so the chain is judged in gate mode AUTO (`in_mode: { gate_mode: AUTO }`, rlm v0.3.59, #122): the gate's forward paths state the mode they run in (forward_auto AUTO, L370; forward_external EXTERNAL, L380), and forward_external, which in EXTERNAL forwards a new odometry sample only with the next operator command, up to external_control_cmd's 990 ms outage (GAP-CTL-010) away, is not on the chain's routes. play_launch 6b8ca280 reports nothing on either chain (39 ms); before #122 it charged the EXTERNAL route, 992 ms. In EXTERNAL this requirement is not met unless operator commands arrive every 30 ms; no chain states that mode.
- **Inputs:** GAP-CTL-001, GAP-CTL-002, AWF-CTL-001
- **Status:** proposed (measurement)
- **Autoware 2.1.0 meets it:** unknown — measure (polled controller at 30 ms plus inline gate forwarding; end-to-end delay never measured)

### GAP-CTL-018 — shift decider command age 300 ms
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/command_gate.contract.yaml — nodes.autoware_shift_decider.sub.control_cmd.{max_publish_age = 7 ms, max_latency = hop_same_host, max_outage = 300 ms − hop_same_host} (GAP-PLT-004; 10 and 290 ms in the sample)
- **Statement:** The shift decider shall not decide the gear from a controller command published more than 300 ms earlier (max_latency + max_outage); the command is published at most 7 ms after its stamp (max_publish_age), so it is at most 307 ms old by its stamp.
- **Reason:** It publishes a gear derived from the last cached command forever (AWF-CTL-012); a drive/reverse decision from a stale command is a direction hazard at low speed. 300 ms = 10 control periods, well inside AWF's 0.5-2.0 s mechanical shift time (autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/control-command-gear-cmd.md:L51 "Mechanical gear shifting takes time (typically 0.5s - 2.0s).").  Spans (rlm v0.3.55): the 300 ms count control periods, so they run from publication; the controller stamps its command on its tick and publishes within its 7 ms control path (GAP-CTL-001), the publish age.
- **Inputs:** AWF-CTL-012, GAP-CTL-001
- **Status:** proposed
- **Autoware 2.1.0 meets it:** no — onTimer takes control_cmd with sub_control_cmd_->take_data() (autoware_shift_decider.cpp L46) and no age check; add the 300 ms check

### GAP-CTL-019 — external command chain: 4 ms plus its linked hop
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/external_command.contract.yaml — event_chains.operator_pedals_to_gate.max_latency = 4 ms + hop_same_host (14 ms in the sample); autoware_external_cmd_selector/launch/external_cmd_selector.contract.yaml — paths.relay_*.max_latency; autoware_external_cmd_converter/launch/external_cmd_converter.contract.yaml — paths.convert.max_latency
- **Statement:** Operator pedals command to /external/selected/control_cmd within 4 ms + the same_host hop into the converter (14 ms at the sample deployment); each of the two event-driven stages within 2 ms.
- **Reason:** Manual/remote driving closes the loop through a human; AWF bounds neither hop. Arithmetic: selector relay 2 ms + converter 2 ms = 4 ms of compute, small against the converter's 1 s timeout and the 30 ms vehicle command period. The 6 ms first written also gave two local hops 1 ms each, with no source: a hop's bound is the deployment's, per hop class (GAP-PLT-004). Since #131 the chain adds the hops the check charges, from the deployment: the converter's pedals and heartbeat inputs name the same_host link, so that hop is charged; the selector's inputs name none, so the hop into the selector is crossed but not charged (a transport the chain does not count until those inputs name a link). 4 ms + hop_same_host = 14 ms at the sample's unsourced 10 ms, which the critical path meets exactly.
- **Status:** proposed (measurement; the per-hop transport is a deployment input per hop class since the 2026-12-19 ruling, #130, and the bound reads it, #131)
- **Autoware 2.1.0 meets it:** unknown — measure (selector relay and converter are inline event callbacks; never timed)

### GAP-CTL-020 — periodic monitors finish within their period
- **Class:** 2 (missing from AWF)
- **Applies to:** all control contracts — every timer path max_latency equal to its period
- **Statement:** Each periodic path (lane departure check, gate timers, shift decider, transition manager, AEB, collision detector, selector status, converter status, evaluator) completes within its own period.
- **Reason:** Without a stated deadline a timer path is unschedulable (no deadline for the mapper) and an overrun silently delays the next release; implicit deadline = period is the standard periodic task model (Liu and Layland 1973).
- **Status:** adopted
- **Autoware 2.1.0 meets it:** unknown — measure (the timers set no deadline and detect no overrun; execution times never measured)

### GAP-CTL-021 — validator keeps up with the command rate
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/control_checker.contract.yaml — nodes.control_validator.paths.validate.max_latency
- **Statement:** One validation completes within 30 ms.
- **Reason:** The validator is triggered by every /control/command/control_cmd at the 30 ms controller period (AWF-CTL-001, AWF-CTL-028) with a depth-1 queue; a slower validation drops the samples it was meant to check, including the latency check of AWF-CTL-029.
- **Inputs:** AWF-CTL-001, AWF-CTL-028
- **Status:** adopted (derived)
- **Autoware 2.1.0 meets it:** unknown — measure (the validator runs on each control_cmd; its run time against 30 ms never measured)

### GAP-CTL-022 — monitors independent of the command path
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_control_launch/launch/control.contract.yaml — independence
- **Statement:** AEB and the collision detector shall not share a process with the controller or the gate.
- **Reason:** A monitor that shares a process with what it monitors fails with it: ISO 26262-9:2018 clause 7 (analysis of dependent failures: a shared process is a common cause of failure of the monitor and the monitored element) and ISO 26262-6:2018 Annex D (freedom from interference between software elements). Autoware states this failure mode for AEB itself: https://github.com/autowarefoundation/autoware_universe/issues/5633 ("If any control module fails, AEB will also fail since this node is included in the control container"). The MRM chain carries the same requirement (GAP-SYS-017), so both monitors have one class. Replaces REC-CTL-001 (#127).
- **Status:** adopted
- **Autoware 2.1.0 meets it:** yes — control_checker.launch.xml L51 and L65 start AEB and collision_detector as standalone nodes; the controller and gate load into /control/control_container

## Class 3 — recommended

### GAP-CTL-023 — converter offers the deadline it can keep
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_external_cmd_converter/launch/external_cmd_converter.contract.yaml — nodes.external_cmd_converter.pub.control_cmd.qos.deadline
- **Statement:** The converter offers a QoS deadline of control_command_timeout + 2 ms on /external/selected/control_cmd (1002 ms at Autoware's default).
- **Reason:** The gate's requested deadline (GAP-CTL-010) only works when the publisher offers one at most as long (play_launch qos-match, as GAP-CTL-008 for the controller). The converter publishes once per pedals command (AWF-CTL-038) and tolerates `control_command_timeout` of silence on that input (AWF-CTL-041), and the conversion takes up to 2 ms (GAP-CTL-019), so it can promise no less. This is longer than the 990 ms the gate requests: Autoware's chain does not hold GAP-CTL-010, as that entry already records, and the mismatch is left to fail rather than the offer shortened (docs/provenance.md).
- **Inputs:** AWF-CTL-038, AWF-CTL-041, GAP-CTL-019, GAP-CTL-010
- **Status:** adopted (derived; needs a code change: a deadline QoS on the publisher)
- **Autoware 2.1.0 meets it:** no — control_cmd is published with rclcpp::QoS{1} and no deadline (node.cpp L31)

### REC-CTL-001 — monitors independent of the command path
- **Class:** 3 (recommended)
- **Applies to:** autoware_control_launch/launch/control.contract.yaml — independence
- **Statement:** AEB and the collision detector shall not share a process with the controller or the gate.
- **Reason:** If a control process fails, a monitor in it fails too; the AEB issue says so explicitly: https://github.com/autowarefoundation/autoware_universe/issues/5633 ("If any control module fails, AEB will also fail since this node is included in the control container"). 2.1.0 already runs both monitors as standalone processes; the requirement keeps that from regressing.
- **Status:** withdrawn — restated as class 2 GAP-CTL-022: the failure mode and the standard behind it (ISO 26262-9 dependent failures) are the same as for the MRM chain, GAP-SYS-017 (#127)
- **Autoware 2.1.0 meets it:** yes — control_checker.launch.xml L51 and L65 start AEB and collision_detector as standalone nodes; the controller and gate load into /control/control_container

### REC-CTL-002 — odometry chain jitter 35 ms
- **Class:** 3 (recommended)
- **Applies to:** autoware_control_launch/launch/control.contract.yaml — event_chains.odometry_to_command.max_jitter
- **Statement:** The odometry-to-command delay shall vary by at most 35 ms.
- **Reason:** The sampling hop already spreads the delay over one control period (30 ms); the remaining 5 ms bounds compute and transport variation. MPC compensates a fixed delay in whole control periods (GAP-CTL-017), so variation is unmodelled. Judged in gate mode AUTO (GAP-CTL-017, #122), the spread is the 30 ms controller period and play_launch 6b8ca280 reports no `jitter-feasibility`; the EXTERNAL route's 990 ms spread through forward_external is off the chain's routes.
- **Inputs:** GAP-CTL-017
- **Status:** proposed
- **Autoware 2.1.0 meets it:** unknown — measure (the sampling hop adds up to 30 ms by construction; compute and transport variation never measured)

## Upstream defects found

Autoware bugs and inconsistencies this register relies on or works around.

1. **Lane departure checker pose timeout never fires.** It computes `stamp - now`, which is
   negative for stale data, so the 1.0 s check of AWF-CTL-010 cannot trip:
   autoware_universe@0.53.2:control/autoware_lane_departure_checker/src/lane_departure_checker_node/lane_departure_checker_node.cpp:L221 "const auto pose_time_diff = rclcpp::Time(current_odom_->header.stamp) - now;"
2. **AEB reports OK when its inputs are missing** (GAP-CTL-015):
   autoware_universe@0.53.2:control/autoware_autonomous_emergency_braking/src/node.cpp:L470-L471 "if (!fetchLatestData()) { return false;"
3. **Gate kinematics topic is hard-coded**, so the launch remap `input/kinematics` is dead:
   autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L101 ""/localization/kinematic_state", 1,"
   and autoware_launch@0.53.0:autoware_universe_launch/autoware_control_launch/launch/command_gate/command_gate.launch.xml:L77 "<remap from="input/kinematics" to="/localization/kinematic_state"/>"
4. **Gate output durability differs from the interface spec** (transient_local vs volatile;
   AWF-CTL-016, AWF-CTL-042). A late-joining vehicle interface receives a latched, possibly
   stale actuation command.
5. **Control monitors without a consumer.** The 2.1.0 control diagnostic graph links only
   topic rates, the gate heartbeat, AEB, lane departure and the PID control state:
   autoware_launch@0.53.0:autoware_launch/config/system/diagnostics/control.yaml:L4-L10 "list:".
   The validator diagnostics (including the 10 ms latency check, AWF-CTL-029), the
   controller's `incoming_message_timeout` (AWF-CTL-007), its MPC solve check and the
   collision detector reach no fault reaction.
6. **Gate and selector "heartbeat" diagnostics are unconditionally OK**; the diag graph uses
   them as node-alive / topic-rate checks:
   autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L218 "stat.summary(diagnostic_msgs::msg::DiagnosticStatus::OK, "Alive");"
7. **Design files contradict the code.** The controller is declared input-triggered, but it is
   a 30 ms timer (AWF-CTL-001):
   autoware_universe@0.53.2:control/autoware_trajectory_follower_node/design/TrajectoryFollower.node.yaml:L64 "- on_input: reference_trajectory".
   The gate declares control_cmd periodic at 10 Hz, but it forwards on arrival (AWF-CTL-014):
   autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/design/VehicleCmdGate.node.yaml:L148 "- periodic: 10.0".
8. **Dead PID parameter.** `enable_large_tracking_error_emergency` is declared and set true
   but never read in the controller:
   autoware_universe@0.53.2:control/autoware_pid_longitudinal_controller/src/pid_longitudinal_controller_node.cpp:L64 "node.declare_parameter<bool>("enable_large_tracking_error_emergency");"
9. **Gate emergency stop freezes the steering** at the previous command (mid-corner lane
   departure risk, https://github.com/autowarefoundation/autoware_universe/issues/13012):
   autoware_universe@0.53.2:control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp:L779 "cmd.lateral.steering_tire_angle = prev_control_cmd_.lateral.steering_tire_angle;"
10. **Stale inputs only logged by the transition manager** (AWF-CTL-024): the engage check
    silently drops them, and `check_engage_condition` is false by default.
11. **Polled ages use the publish time.** The polling helper records the DDS source
    timestamp, not header.stamp, so a re-published old message looks fresh (AWF-CTL-007).
12. **`target_container` is ignored** by the external command selector and converter launch
    files, which start standalone nodes (external_command.launch.xml passes
    /control/control_container).
