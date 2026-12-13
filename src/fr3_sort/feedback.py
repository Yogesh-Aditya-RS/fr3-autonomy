"""Finger separation and side-camera color are sampled after lift and transfer.
Occlusion and similar colors can mislead these checks. No force sensing or control.
"""
import time
import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image, JointState
from rclpy.qos import qos_profile_sensor_data


class Lost(RuntimeError):
    pass


class Feedback:
    def __init__(self,node):
        self.node=node
        self.bridge=CvBridge()
        self.last_joint=0
        self.last_image=0
        self.gap=0
        self.counts={}
        node.create_subscription(JointState,'joint_states',self.joints,qos_profile_sensor_data)
        node.create_subscription(Image,'side',self.image,qos_profile_sensor_data)

    def joints(self,msg):
        values=dict(zip(msg.name,msg.position))
        if 'fr3_finger_joint2' in values and 'fr3_finger_joint1' in values:
            self.gap=values['fr3_finger_joint1']+values['fr3_finger_joint2']
            self.last_joint=time.monotonic()

    def image(self,msg):
        # Horizontal camera at 190 mm. The table and unlifted blocks project below this band.
        hsv=cv2.cvtColor(self.bridge.imgmsg_to_cv2(msg,'rgb8')[:262],cv2.COLOR_RGB2HSV)
        for name,hue in [('red',0),('green',60),('blue',120)]:
            diff=np.abs(hsv[:,:,0].astype(float)-hue)
            self.counts[name]=np.count_nonzero((np.minimum(diff,180-diff)<12)&
                (hsv[:,:,1]>120)&(hsv[:,:,2]>55))
        self.last_image=time.monotonic()

    def check(self,name,width):
        start=time.monotonic()
        while time.monotonic()-start<2:
            rclpy.spin_once(self.node,timeout_sec=.05)
            if min(self.last_joint,self.last_image)>start+.15:
                print('feedback',name,self.gap,self.counts[name],flush=True)
                if not width-.009<self.gap<width+.006 or self.counts[name]<8:
                    raise Lost('no visual or finger confirmation')
                return
        raise TimeoutError('missing grasp observations')
