if [[ $1 == interactive ]]; then
    ros2 run fr3_sort world.py "$SEED"
else
    python3 src/fr3_sort/world.py "${SEED:-$RANDOM}"
fi
if [[ $CAPTURE == 1 ]]; then sed -i 's|<world name="cell">|<world name="cell"><physics name="record" type="ignored"><max_step_size>0.001</max_step_size><real_time_factor>0.55</real_time_factor></physics>|' build/cell.sdf; fi
if [[ $SENSOR_FAULT == occlusion ]]; then
    python3 - <<'PYTEST'
from pathlib import Path
world=Path('build/cell.sdf')
world.write_text(world.read_text().replace('</world>',Path('tests/shutter.sdf').read_text()+'</world>'))
PYTEST
fi
start gazebo gz sim -s -r --headless-rendering -v 3 "$PWD/build/cell.sdf"
start camera ros2 run ros_gz_bridge parameter_bridge '/overhead/image@sensor_msgs/msg/Image[gz.msgs.Image' '/overhead/depth_image@sensor_msgs/msg/Image[gz.msgs.Image' '/overhead/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo'
camera_pid=$!
start optical ros2 run tf2_ros static_transform_publisher --x .45 --z 1.25 --roll 3.14159265359 --yaw -1.57079632679 --frame-id world --child-frame-id optical
start side ros2 run ros_gz_bridge parameter_bridge '/side@sensor_msgs/msg/Image[gz.msgs.Image'
