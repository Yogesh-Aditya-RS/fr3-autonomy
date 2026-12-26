"""Drive a Gazebo velocity command for a bounded interval of simulated time."""
import os
import time
from pathlib import Path
import rclpy
from rosgraph_msgs.msg import Clock
from rclpy.qos import qos_profile_sensor_data
from gz.transport13 import Node
from gz.msgs10.twist_pb2 import Twist

rclpy.init()
node=rclpy.create_node('disturbance_clock')
clock=[]
def tick(msg):
    clock[:]=[msg.clock.sec+msg.clock.nanosec*1e-9]
node.create_subscription(Clock,'clock',tick,qos_profile_sensor_data)
transport=Node()
pub=transport.advertise('/model/obstacle/cmd_vel',Twist)
deadline=time.monotonic()+50
log=Path('log/moveit.txt')
offset=int(os.getenv('MOTION_OFFSET','0'))
while not (clock and log.exists() and 'arm started execution' in log.read_bytes()[offset:].decode(errors='replace')):
    rclpy.spin_once(node,timeout_sec=.05)
    if time.monotonic()>deadline:
        raise TimeoutError('first arm motion')
start=clock[0]
cmd=Twist()
cmd.linear.x=float(os.getenv('SPEED','0.055'))
try:
    while clock[0]-start<.85:
        pub.publish(cmd)
        for _ in range(10):
            rclpy.spin_once(node,timeout_sec=.005)
        if time.monotonic()>deadline:
            raise TimeoutError('disturbance clock')
finally:
    for _ in range(5):
        pub.publish(Twist())
        time.sleep(.04)
print('commanded velocity',cmd.linear.x,'sim interval',start,clock[0])
node.destroy_node()
rclpy.shutdown()
