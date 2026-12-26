from pathlib import Path
import subprocess
import yaml

from ament_index_python.packages import get_package_share_directory

cfg = Path('src/franka_ros2/franka_fr3_moveit_config/config')
if not cfg.is_dir():
    cfg = Path(get_package_share_directory('fr3_sort')) / 'config'
description = Path(get_package_share_directory('franka_description'))
joints = [f'fr3_joint{i}' for i in range(1,8)]
planner = 'RRTConnectkConfigDefault'
params = dict(
    use_sim_time=True,
    trajectory_execution=dict(allowed_execution_duration_scaling=1.5,allowed_goal_duration_margin=1.0),
    robot_description=Path('build/sim.urdf').read_text(),
    robot_description_semantic=subprocess.check_output(
        ['xacro',str(description/'robots/fr3/fr3.srdf.xacro')],text=True),
    robot_description_kinematics=yaml.safe_load((cfg/'kinematics.yaml').read_text()),
    robot_description_planning=yaml.safe_load((cfg/'fr3_joint_limits.yaml').read_text()),
    planning_pipelines=['ompl'],default_planning_pipeline='ompl',
    ompl=dict(planning_plugins=['ompl_interface/OMPLPlanner'],
              request_adapters=['default_planning_request_adapters/'+a for a in
                                ['ResolveConstraintFrames','ValidateWorkspaceBounds','CheckStartStateBounds','CheckStartStateCollision']],
              response_adapters=['default_planning_response_adapters/'+a for a in
                                 ['AddTimeOptimalParameterization','ValidateSolution']],
              planner_configs={planner:{'type':'geometric::RRTConnect','range':0.0}},
              fr3_arm=dict(planner_configs=[planner],longest_valid_segment_fraction=0.002)),
    moveit_controller_manager='moveit_simple_controller_manager/MoveItSimpleControllerManager',
    moveit_simple_controller_manager=dict(controller_names=['arm'],arm=dict(
        type='FollowJointTrajectory',action_ns='follow_joint_trajectory',default=True,joints=joints)))
params['robot_description_kinematics']['fr3_arm']['kinematics_solver_timeout']=0.1
import re
params["robot_description_semantic"]=re.sub(r"<virtual_joint[^>]*/>", "",params["robot_description_semantic"])  # URDF anchors world
Path('build/moveit.yaml').write_text(yaml.safe_dump({'/**':{'ros__parameters':params}}))
