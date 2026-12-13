# M1 environment
Ubuntu 24.04.5, ROS Jazzy, Gazebo Sim 8.15.0, ros_gz 1.0.25, MoveIt 2.12.4.
The older Humble v2.7.1 workspace is excluded. Start with a fresh shell and source only /opt/ros/jazzy/setup.bash before building.
Restore sources with vcs import src < upstream.repos and git -C src/libfranka submodule update --init --recursive.
The first isolated build succeeded for franka_description. Selecting bringup alone failed because colcon needs its source dependencies built first. Use --packages-up-to for bringup.

## Verified free-space motion
All 12 packages through franka_gazebo_bringup built in 105 seconds. Run from the project root with bash scripts/build.sh followed by bash scripts/sim.sh test. Omit test to leave Gazebo running. The simulator uses the official single-arm xacro in position mode with a local controller configuration and read-only state interfaces for finger 2. The hand trajectory action commands finger 1. gz_ros2_control follows the URDF mimic relation. Gazebo reports unsupported native physics mimic constraints and ODE provide_feedback warnings. Test both fingers under load before relying on contact behavior.

The test requires successful action completion and both joint positions within 2 mm of each target. Measured in mm in the first passing Gazebo run:

|Target per finger|Finger 1|Finger 2|
|---|---|---|
|35|34.975|34.972|
|5|5.270|5.300|
|35|34.979|34.976|

This tests free motion only. No object was present.
For a clean checkout run bash scripts/deps.sh after restoring sources and before building. This downloads missing packages into .deps using the host apt index.
