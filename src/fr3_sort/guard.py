import time
import numpy as np
import message_filters as mf
from sensor_msgs.msg import Image, CameraInfo
from cv_bridge import CvBridge
from tf2_ros import Buffer, TransformListener, TransformException
import rclpy
from observe import detect


class Interrupted(RuntimeError):
    pass


class Guard:
    def __init__(self,node):
        self.node=node
        self.tf=Buffer()
        self.listener=TransformListener(self.tf,node)
        self.bridge=CvBridge()
        self.center=None
        self.reference=None
        self.last=0
        self.stable=0
        self.subs=[mf.Subscriber(node,t,'/overhead/'+name,qos_profile=3)
                   for t,name in [(Image,'image'),(Image,'depth_image'),(CameraInfo,'camera_info')]]
        self.sync=mf.TimeSynchronizer(self.subs,5)
        self.sync.registerCallback(self.observe)

    def observe(self,rgb,depth,info):
        if depth.encoding!='32FC1':
            return
        age=(self.node.get_clock().now()-rclpy.time.Time.from_msg(depth.header.stamp)).nanoseconds*1e-9
        if self.node.get_parameter("use_sim_time").value and age>.55:
            return
        try:
            transform=self.tf.lookup_transform('world',depth.header.frame_id,
                rclpy.time.Time.from_msg(depth.header.stamp)).transform
        except TransformException:
            return
        for name,pts in detect(self.bridge.imgmsg_to_cv2(rgb,'rgb8'),
                               self.bridge.imgmsg_to_cv2(depth),info.k,transform):
            if name!='barrier':
                continue
            if len(pts)<850:
                continue
            center=np.median(pts,axis=0)
            if self.center is None or np.linalg.norm(center-self.center)>.002:
                self.stable=0
            else:
                self.stable+=1
            self.last=time.monotonic()
            self.center=center

    def changed(self):
        if self.reference is not None and time.monotonic()-self.last>1.2:
            print("stale obstacle observation",flush=True)
        return (self.reference is None or time.monotonic()-self.last>1.2 or
                np.linalg.norm(self.reference-self.center)>.018)

    def refresh(self,motion):
        deadline=time.monotonic()+6
        self.stable=0
        while self.stable<3:
            if time.monotonic()>deadline:
                raise TimeoutError('obstacle not visible or still moving')
            rclpy.spin_once(self.node,timeout_sec=.1)
        self.reference=self.center.copy()
        print('barrier',self.reference,flush=True)
        motion.update({})
