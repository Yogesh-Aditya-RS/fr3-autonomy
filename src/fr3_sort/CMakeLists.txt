cmake_minimum_required(VERSION 3.16)
project(fr3_sort)
find_package(ament_cmake REQUIRED)
install(PROGRAMS observe.py world.py pick.py DESTINATION lib/${PROJECT_NAME})
install(FILES guard.py feedback.py DESTINATION lib/${PROJECT_NAME})
install(PROGRAMS ../../scripts/session.py DESTINATION lib/${PROJECT_NAME} RENAME task)
install(DIRECTORY launch DESTINATION share/${PROJECT_NAME})
install(FILES
  ../../scripts/session.py ../../scripts/sim.sh ../../scripts/cell.sh
  ../../scripts/check_graph.py ../../scripts/moveit.py ../../scripts/controllers.yaml
  DESTINATION share/${PROJECT_NAME}/scripts)
install(FILES ../../tests/move_obstacle.py ../../tests/move_obstacle.sh
  DESTINATION share/${PROJECT_NAME}/tests)
set(moveit_config ../franka_ros2/franka_fr3_moveit_config)
install(FILES
  ${moveit_config}/config/kinematics.yaml
  ${moveit_config}/config/fr3_joint_limits.yaml
  ${moveit_config}/rviz/moveit.rviz
  DESTINATION share/${PROJECT_NAME}/config)
install(FILES ../franka_ros2/LICENSE DESTINATION share/${PROJECT_NAME}/licenses
        RENAME franka_ros2-LICENSE)
install(FILES ../../LICENSE ../../THIRD_PARTY_NOTICES.md DESTINATION share/${PROJECT_NAME})
ament_package()
