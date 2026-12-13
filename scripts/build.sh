#!/bin/bash
set -e
source scripts/env.sh
CMAKE_BUILD_PARALLEL_LEVEL=2 colcon build --executor sequential --packages-up-to franka_gazebo_bringup fr3_sort --cmake-args -DBUILD_TESTING=OFF -DBUILD_TESTS=OFF -DBUILD_EXAMPLES=OFF -DCMAKE_BUILD_TYPE=Release
