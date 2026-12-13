"""Slide a simulated camera shutter after an actual arm action starts."""
import time
from pathlib import Path
import rclpy
from rclpy.qos import qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from gz.transport13 import Node
from gz.msgs10.twist_pb2 import Twist

rclpy.init()
node=rclpy.create_node('test_shutter')
transport=Node()
publisher=transport.advertise('/model/shutter/cmd_vel',Twist)
stamps=[]


def stamp(msg):
    stamps[:]=[msg.clock.sec+msg.clock.nanosec*1e-9]


node.create_subscription(Clock,'clock',stamp,qos_profile_sensor_data)
deadline=time.monotonic()+45


def tick():
    if time.monotonic()>deadline:
        raise TimeoutError('shutter test')
    rclpy.spin_once(node,timeout_sec=.05)


def move(speed,duration):
    start=stamps[0]
    cmd=Twist()
    cmd.linear.y=speed
    while stamps[0]-start<duration:
        publisher.publish(cmd)
        for _ in range(5):
            tick()
    print('shutter',speed,start,stamps[0],flush=True)


log=Path('log/moveit.txt')
while not (stamps and log.exists() and 'arm started execution' in log.read_text()):
    tick()
try:
    move(-.25,.64)
    move(0.,1.7)
    move(.25,.64)
finally:
    for _ in range(5):
        publisher.publish(Twist())
        time.sleep(.03)
node.destroy_node()
rclpy.shutdown()
