import sys
import time
import rclpy
from rosgraph_msgs.msg import Clock
from rclpy.qos import qos_profile_sensor_data

rclpy.init()
node=rclpy.create_node('trial_preflight')
if len(sys.argv)==1:
    time.sleep(1.2)
    others=set(node.get_node_names())-{'trial_preflight'}
    if others:
        raise RuntimeError(f'occupied ROS domain {others}')
elif sys.argv[1]=='scene':
    from moveit_msgs.srv import ApplyPlanningScene
    client=node.create_client(ApplyPlanningScene,'apply_planning_scene')
    if not client.wait_for_service(timeout_sec=20):
        raise TimeoutError('MoveIt planning scene')
    print('moveit_msgs/srv/ApplyPlanningScene')
else:
    stamps=[]
    node.create_subscription(Clock,'clock',lambda m: stamps.append(
        m.clock.sec+m.clock.nanosec*1e-9),qos_profile_sensor_data)
    start=time.monotonic()
    while len(stamps)<3 or stamps[-1]-stamps[0]<.5:
        rclpy.spin_once(node,timeout_sec=.1)
        if time.monotonic()-start>10:
            raise TimeoutError('simulation clock')
    print('clock ready',stamps[0],stamps[-1],time.monotonic()-start,flush=True)
node.destroy_node()
rclpy.shutdown()
