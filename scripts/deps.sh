#!/bin/bash
set -eo pipefail
mkdir -p .deps/debs
(
cd .deps/debs
apt-get -s install ros-jazzy-{gz-ros2-control,ros2-controllers,ros2-control,pinocchio,joint-state-publisher-gui,realsense2-description} > plan
awk '/^Inst /{print $2}' plan | xargs -r apt-get download
for file in *.deb; do
    [[ -f "$file" ]] && dpkg-deb -x "$file" ../root
done
)
prefix=$PWD/.deps/root/opt/ros/jazzy
if [[ -d $prefix/lib/x86_64-linux-gnu/cmake ]]; then
    find "$prefix/lib/x86_64-linux-gnu/cmake" -type f -name '*.cmake' -exec sed -i "s|\"/opt/ros/jazzy/lib/python3.12|\"$prefix/lib/python3.12|g" {} +
fi
