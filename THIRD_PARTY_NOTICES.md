# Third-party notices

The root [Apache License 2.0](LICENSE) covers original project contributions.
The upstream software, robot descriptions, meshes and other assets retain
their own terms. The demonstration media show these assets in simulation.
The repository uses separate upstream checkouts. The build installs the
FR3 kinematics, joint limits and RViz configuration from the pinned
`franka_ros2/franka_fr3_moveit_config` package under Apache-2.0. The runtime
adapts the RViz planning group for the single-arm cell. Preserve the upstream
license and notices when redistributing those installed files.

## Pinned sources

[upstream.repos](upstream.repos) records exact Git revisions. The links
below point to the license files at those revisions.

| Project | Provider | Repository license |
| --- | --- | --- |
| franka_description | Franka Robotics | [Apache-2.0](https://github.com/frankarobotics/franka_description/blob/7aeeddc449edf8d62b594f9e36a81da53e7796f9/LICENSE) |
| franka_ros2 | Franka Robotics | [Apache-2.0](https://github.com/frankarobotics/franka_ros2/blob/e3dc9aca67ec0a8e0150bebe20ad6cbcf98fe50c/LICENSE) |
| libfranka | Franka Robotics | [Apache-2.0](https://github.com/frankarobotics/libfranka/blob/3cc708cafa1cdba49ceaab536a14216dfb7bf48a/LICENSE) |
| olvx_descriptions_module | Olive Robotics GmbH | [MIT](https://github.com/olive-robotics/olvx_descriptions_module/blob/c3444ed7742305ecda813433371ee2113abc7a44/LICENSE) |

## External runtime and tools

- ROS 2 Jazzy, TF2, ros2_control and ros2_controllers provide communication,
  transforms, state feedback and trajectory execution.
- Gazebo Harmonic, ros_gz and gz_ros2_control provide physics, rendering,
  sensor transport and simulated controller integration.
- MoveIt 2 uses KDL kinematics and OMPL RRTConnect planning.
- OpenCV, cv_bridge, NumPy and SciPy support image and geometry processing.
  PyYAML, Xacro, vcstool, ament and colcon support configuration and builds.

Consult the installed package licenses and any asset-specific notices when
redistributing dependencies. This independent project implies no endorsement.
