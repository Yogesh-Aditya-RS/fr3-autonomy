# Source from workspace root in a clean shell.
source /opt/ros/jazzy/setup.bash
if [[ -f install/local_setup.bash ]]; then source install/local_setup.bash; fi
prefix=$PWD/.deps/root/opt/ros/jazzy
export AMENT_PREFIX_PATH="$prefix:$AMENT_PREFIX_PATH"
export CMAKE_PREFIX_PATH="$prefix:$CMAKE_PREFIX_PATH"
export LD_LIBRARY_PATH="$prefix/lib:$LD_LIBRARY_PATH"
export PYTHONPATH="$prefix/lib/python3.12/site-packages:$PYTHONPATH"
export GZ_SIM_SYSTEM_PLUGIN_PATH="$prefix/lib:$GZ_SIM_SYSTEM_PLUGIN_PATH"
export GZ_SIM_RESOURCE_PATH="$PWD/install/franka_description/share:$GZ_SIM_RESOURCE_PATH"
export ROS_DOMAIN_ID=${FR3_DOMAIN:-83} ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST GZ_PARTITION=${FR3_PARTITION:-fr3_local_83}
export ROS_LOG_DIR=$PWD/log/ros
export LD_LIBRARY_PATH="$prefix/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH"
export PYTHONPATH="$PWD/.deps/root/usr/lib/python3/dist-packages:$PYTHONPATH"
