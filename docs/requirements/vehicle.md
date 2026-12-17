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

## Class 2 — missing from AWF

### GAP-VEH-001 — the vehicle stops by itself after 100 ms without control_cmd
- **Class:** 2 (missing from AWF)
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — topics./control/command/control_cmd.external.on_silence.after
- **Statement:** The drive-by-wire side detects 100 ms without `/control/command/control_cmd` and starts its own bounded-deceleration stop (its safe state), without help from the Autoware computer.
- **Reason:** AWF states the reaction but no time (AWF-VEH-007). The only Autoware-side detectors are the 1 s topic monitor (AWF-VEH-011) and the gate's 0.5 s heartbeat, and both run on the computer whose failure silences the command. 100 ms = 3 nominal periods of 30 ms (AWF-VEH-006) + 10 ms jitter margin: two lost commands are tolerated, a third is a fault. At 16.7 m/s (60 km/h) the vehicle covers 1.7 m unsupervised before it brakes, against 16.7 m with a 1 s detector.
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
- **Statement:** A velocity (or steering) report is at most 100 ms old (now - header.stamp) when Autoware receives it.
- **Reason:** Only gyro_odometer checks the twist's age (relative to the IMU, 0.2 s, AWF-LOC-018); vehicle_velocity_converter, the controller and the gate's steering input check none (AWF-VEH-005). gyro_odometer pairs the vehicle twist with the IMU within a 0.2 s window (AWF-LOC-018): bounding both sources at 100 ms (this entry and GAP-SEN-002) keeps the spread under the window with 2x margin. A stale steering angle feeds the gate's steering limits and the MPC state.
- **Inputs:** AWF-VEH-005, AWF-LOC-018
- **Status:** proposed
- **Autoware 2.1.0 meets it:** partly — gyro_odometer drops twists older than message_timeout_sec 0.2 s; vehicle_velocity_converter, the controller and the gate's steering subscription never check age; nothing enforces 100 ms

### GAP-VEH-004 — velocity status arrival curve: 100 Hz sustained, burst 2
- **Class:** 2 (missing from AWF)
- **Applies to:** autoware_vehicle_velocity_converter/launch/vehicle_velocity_converter.contract.yaml — nodes.autoware_vehicle_velocity_converter_node.sub.velocity_status.arrival_curve
- **Statement:** The vehicle publishes at most 100 reports per second, and at most 2 back to back.
- **Reason:** Each report becomes one gyro_odometer twist into the EKF, whose twist staging queue keeps `max_twist_queue_size: 2` per 20 ms tick and drops the oldest beyond it ("if multiple measurements arrive within one ekf_dt, this limits must be adjusted", AWF-LOC-005): 2 / 20 ms = 100 Hz, burst 2. Publishers that send one report per CAN frame set (pacmod_interface, AWF-VEH-003's page) must pace to this.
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
- **Applies to:** sample_vehicle_launch/launch/vehicle_interface.contract.yaml — services./control/control_mode_request (comment; an external server has no endpoint to carry `max_response`)
- **Statement:** The vehicle answers `/control/control_mode_request` within 1 s.
- **Reason:** The transition manager sends the request asynchronously with no per-call timeout; only its 10 s `transition_timeout` ends the whole mode transition (AWF-CTL-026). A request that never returns leaves the operation mode undecided for those 10 s. 1 s keeps the answer an order of magnitude inside that bound.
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

## Upstream defects found

- The interface list gives a 10 Hz design rate for velocity and steering status (autoware-documentation@e4a457b:docs/design/autoware-architecture-v1/interfaces/components/list/vehicle-status-velocity-status.md:L7 "rate: 10 (design value)"), while the AWF sample vehicle design publishes 50 Hz (AWF-VEH-004). Neither is a requirement; we state 30 Hz (GAP-VEH-002).
- The requirement that the VelocityReport frame is `base_link` exists only in code (AWF-VEH-010): a vehicle that reports in another frame makes gyro_odometer drop every pair, silently, apart from a diagnostic.
- The command QoS conflict (spec volatile vs gate transient_local, AWF-VEH-008) is documented by AWF and left to integrators.
