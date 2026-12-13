import cv2
import rclpy
import os
from pathlib import Path
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
from rclpy.qos import qos_profile_sensor_data

rclpy.init()
node=rclpy.create_node('record_cell')
bridge=CvBridge()
writers={}
run=Path.cwd().name
folder='failures' if os.getenv('TEST_MISS')=='1' or os.getenv('TEST_DROP')=='1' else 'videos'


def record(msg,name,fps):
    image=bridge.imgmsg_to_cv2(msg,'bgr8')
    if name not in writers:
        cv2.imwrite(f'evidence/screenshots/{run}-{name}.png',image)
        writer=cv2.VideoWriter(f'evidence/{folder}/{run}-{name}.avi',
                               cv2.VideoWriter_fourcc(*'MJPG'),fps,(msg.width,msg.height))
        if not writer.isOpened():
            raise IOError('camera writer')
        writers[name]=writer
    writers[name].write(image)
    with open("log/"+name+".times","a") as stream:
        print(msg.header.stamp.sec+msg.header.stamp.nanosec*1e-9,file=stream)


node.create_subscription(Image,'/overhead/image',lambda m:record(m,'overhead',8),qos_profile_sensor_data)
node.create_subscription(Image,'/side',lambda m:record(m,'side',12),qos_profile_sensor_data)
node.create_subscription(Image,"/overview",lambda m:record(m,"overview",15),qos_profile_sensor_data)
try:
    rclpy.spin(node)
finally:
    for writer in writers.values():
        writer.release()
