# Autoware 2.1.0 contracts — validation recipes
#
# play_launch main >= 1a87cccb (rlm v0.3.61). Build it from NEWSLabNTU/play_launch
# (colcon + `just build-pyexec`, see docs/toolchain.md) and point PLAY_LAUNCH
# at the binary, or install the wheel.

play_launch := env("PLAY_LAUNCH", "play_launch")
map_path := env("AUTOWARE_MAP_PATH", "/opt/autoware/2.1.0/share/autoware_maps/sample-map-planning")
# ML model parameter files must exist for the launch tree to resolve; point
# AUTOWARE_DATA_PATH at downloaded models, or run `just stub-data` and set
# AUTOWARE_DATA_PATH=.stub_data (never stub into a real model directory).
data_path := env("AUTOWARE_DATA_PATH", env("HOME") / "autoware_data")
# The sample deployment's own choices (docs/odd.md); a deployment passes its own.
deployment := env("AUTOWARE_DEPLOYMENT_ARGS", "obstacle_chain_margin_share:=0.5 hop_same_process:=10 hop_same_host:=10 lidar_scan_period:=100")
vehicle := "vehicle_model:=sample_vehicle sensor_model:=sample_sensor_kit data_path:=" + data_path + " " + deployment

# Provenance lint: every value tagged, every tag registered
lint:
    python3 scripts/lint_provenance.py

# Install the git hooks (pre-push runs the lint)
hooks:
    git config core.hooksPath scripts/hooks

# Check the real-vehicle tree (primary target)
check: lint
    {{play_launch}} check --contracts . --target posix \
        autoware_launch autoware.launch.xml \
        map_path:={{map_path}} {{vehicle}}

# Check the planning simulator tree (same leaf contracts)
check-psim: lint
    {{play_launch}} check --contracts . --target posix \
        autoware_launch planning_simulator.launch.xml \
        map_path:={{map_path}} {{vehicle}}

# Check the e2e simulator tree (AWSIM; rough traffic light path)
check-e2e: lint
    {{play_launch}} check --contracts . --target posix \
        autoware_launch e2e_simulator.launch.xml \
        map_path:={{map_path}} {{vehicle}}

# Check the e2e simulator tree in CARLA mode (the CARLA bridge and sensor kit in the tree)
check-carla: lint
    {{play_launch}} check --contracts . --target posix \
        autoware_launch e2e_simulator.launch.xml \
        map_path:={{map_path}} data_path:={{data_path}} {{deployment}} \
        vehicle_model:=sample_vehicle sensor_model:=carla_sensor_kit simulator_type:=carla

# Check the logging simulator tree (replay)
check-logsim: lint
    {{play_launch}} check --contracts . --target posix \
        autoware_launch logging_simulator.launch.xml \
        map_path:={{map_path}} {{vehicle}}

# Check the real-vehicle tree with whole-image traffic light recognition (no entry file
# passes it; AWF-PER-022)
check-tl-whole-image: lint
    {{play_launch}} check --contracts . --target posix \
        autoware_launch autoware.launch.xml \
        map_path:={{map_path}} {{vehicle}} \
        traffic_light_recognition/high_accuracy_detection_type:=whole_image_detection

# Check the tree against the RTOS safety island's platform file (target zephyr,
# autoware.system.zephyr.yaml; GAP-PLT-006). One check judges one target, so the
# nodes that stay on Linux read as unrealized here (#151)
check-island: lint
    {{play_launch}} check --contracts . --target zephyr \
        autoware_launch autoware.launch.xml \
        map_path:={{map_path}} {{vehicle}}

# Show the derived scheduling plan with provenance
explain:
    {{play_launch}} check --contracts . --target posix --explain \
        autoware_launch autoware.launch.xml \
        map_path:={{map_path}} {{vehicle}}

# Report retired spellings without rewriting
migrate-check:
    {{play_launch}} migrate . --check

# Create stub ML parameter files so the launch tree resolves without models
stub-data dir=(justfile_directory() / ".stub_data"):
    for f in lidar_centerpoint/base/ml_package.param.yaml traffic_light_classifier/lamp_recognizer_ml.param.yaml; do \
        mkdir -p "{{dir}}/$(dirname $f)"; [ -e "{{dir}}/$f" ] || printf '/**:\n  ros__parameters: {}\n' > "{{dir}}/$f"; done
