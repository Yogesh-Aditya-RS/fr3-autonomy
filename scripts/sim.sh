#!/bin/bash
set -eo pipefail
if [[ $1 == interactive ]]; then
    runtime=$(dirname "$(realpath "$0")")
else
    source scripts/env.sh
    runtime=$PWD/scripts
fi
mkdir -p log build evidence/{videos,failures,screenshots}
if [[ -z $RUN_DIR && $1 != interactive ]]; then
    export GZ_PARTITION="fr3_$$" ROS_DOMAIN_ID=$((10+RANDOM%70))
fi
python3 "$runtime/check_graph.py"
model=$(ros2 pkg prefix --share franka_gazebo_bringup)/urdf/franka_arm.gazebo.xacro
xacro "$model" robot_type:=fr3 hand:=true gazebo_effort:=false | sed -E "s|<parameters>[^<]+franka_gazebo_controllers.yaml</parameters>|<parameters>$runtime/controllers.yaml</parameters>|" > build/sim.urdf
grep -Fq "$runtime/controllers.yaml" build/sim.urdf
sed -i 's|</ros2_control>|<joint name="fr3_finger_joint2"><state_interface name="position"/><state_interface name="velocity"/></joint></ros2_control>|' build/sim.urdf
pids=()
start() {
    local name=$1
    shift
    setsid "$@" > "log/$name.txt" 2>&1 &
    pids+=("$!")
}
cleanup() {
    rm -f ready
    if [[ -n $moveit_pid ]]; then
        kill -INT "$moveit_pid" 2>/dev/null || true
        for _ in {1..40}; do
            kill -0 "$moveit_pid" 2>/dev/null || break
            sleep .1
        done
        if kill -0 "$moveit_pid" 2>/dev/null; then
            echo timeout > log/moveit.exit
        else
            code=0
            wait "$moveit_pid" || code=$?
            echo "$code" > log/moveit.exit
        fi
    fi
    for pid in "${pids[@]}"; do kill -INT -- "-$pid" 2>/dev/null || true; done
    sleep 3
    for pid in "${pids[@]}"; do kill -TERM -- "-$pid" 2>/dev/null || true; done
    sleep 1
    for pid in "${pids[@]}"; do
        if kill -0 -- "-$pid" 2>/dev/null; then
            echo "forcing shutdown of owned group $pid"
            kill -KILL -- "-$pid" 2>/dev/null || true
        fi
    done
    for pid in "${pids[@]}"; do wait "$pid" 2>/dev/null || true; done
    if [[ -n $RUN_DIR ]]; then touch cleaned; fi
}
trap cleanup EXIT
trap 'exit 143' TERM INT
if [[ $1 == test ]]; then start gazebo gz sim -s -r -v 3 empty.sdf; else source "$runtime/cell.sh"; fi
start clock ros2 run ros_gz_bridge parameter_bridge '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'
if [[ $TEST_STARTUP_FAILURE == 1 ]]; then exit 41; fi
start state ros2 run robot_state_publisher robot_state_publisher build/sim.urdf --ros-args -p use_sim_time:=true
timeout 35 ros2 run ros_gz_sim create -name fr3 -file "$PWD/build/sim.urdf"
timeout 55 ros2 run controller_manager spawner joint_state_broadcaster arm hand --controller-manager-timeout 35
if [[ $1 == pick || $1 == cell || $1 == interactive ]]; then
    python3 "$runtime/check_graph.py" clock
    python3 "$runtime/moveit.py"
    if [[ $1 != interactive ]]; then
        start evaluation python3 tests/evaluate.py
        start contacts bash tests/contact.sh
    fi
    if [[ $CAPTURE == 1 ]]; then
        for view in overview overhead side; do start "capture_$view" python3 tests/gz_capture.py "$view"; done
    fi
    if [[ $GUI == 1 ]]; then
        if [[ -s "$HOME/.gz/sim/8/gui.config" ]]; then
            sed -E "s@<camera_pose>.*</camera_pose>@<camera_pose>2.05 -0.41 1.39 0 0.555 2.91</camera_pose>@;s@<width>1000</width>@<width>1280</width>@;s@<height>845</height>@<height>850</height>@" "$HOME/.gz/sim/8/gui.config" > build/gui.config
            start gui gz sim -g --gui-config "$PWD/build/gui.config"
        else
            start gui gz sim -g
        fi
        echo "$!" > log/gui.pid
        if [[ $CAPTURE == 1 ]]; then start window timeout -k 2 25 python3 tests/window.py capture "${pids[-1]}"; fi
    fi
    if [[ $RVIZ == 1 ]]; then
        sed "s/fr3_manipulator/fr3_arm/g" "$(ros2 pkg prefix --share fr3_sort)/config/moveit.rviz" > build/cell.rviz
        start rviz rviz2 -d "$PWD/build/cell.rviz" --ros-args --params-file "$PWD/build/moveit.yaml"
        echo "$!" > log/rviz.pid
    fi
    # Keep the controller plugin resident until the last rclcpp callback is destroyed.
    # Only this simulation's move_group inherits the loader setting.
    controller_lib="$(ros2 pkg prefix moveit_simple_controller_manager)/lib/libmoveit_simple_controller_manager.so"
    test -f "$controller_lib"
    start moveit env LD_PRELOAD="$controller_lib${LD_PRELOAD:+:$LD_PRELOAD}" "$(ros2 pkg prefix moveit_ros_move_group)/lib/moveit_ros_move_group/move_group" --ros-args --params-file "$PWD/build/moveit.yaml"
    moveit_pid=$!
    if [[ $1 == interactive ]]; then
        printf "%s\n" "${pids[@]}" > groups
        timeout 30 python3 "$runtime/check_graph.py" scene > log/scene.txt
        grep -q moveit_msgs/srv/ApplyPlanningScene log/scene.txt
        for pid in "${pids[@]}"; do kill -0 "$pid"; done
        touch ready
        echo "FR3 ready. Use ros2 run fr3_sort task sort"
        wait -n
        exit 1
    fi
    if [[ $ACTION_FAULT == arm || $ACTION_FAULT == hand ]]; then start fault timeout -k 2 55 python3 tests/interrupt_action.py "$ACTION_FAULT"; fi
    if [[ $SENSOR_FAULT == occlusion ]]; then start shutter timeout -k 2 50 python3 tests/occlude.py; fi
    if [[ $SENSOR_FAULT == temporary || $SENSOR_FAULT == loss ]]; then start interruption timeout -k 2 60 bash tests/interrupt_camera.sh "$camera_pid"; fi
    if [[ $DYNAMIC == 1 ]]; then start disturbance bash tests/move_obstacle.sh; fi
fi
if [[ $1 == test ]]; then
    timeout 65 python3 tests/gripper.py
else
    if [[ $1 == pick ]]; then timeout -k 3 195 python3 src/fr3_sort/pick.py --ros-args -p use_sim_time:=true; elif [[ $1 == observe ]]; then ros2 run fr3_sort observe.py; else wait -n; fi
fi
