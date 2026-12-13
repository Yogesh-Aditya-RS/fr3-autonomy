#!/usr/bin/python3
import time
import cv2
import numpy as np
import message_filters as mf
import rclpy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image, CameraInfo
from tf2_ros import Buffer, TransformListener, TransformException
from scipy.spatial.transform import Rotation


def detect(rgb, depth, k, transform):
    if (len(k)!=9 or not np.isfinite(k).all() or k[0]<=0 or k[4]<=0
            or depth.shape!=rgb.shape[:2]):
        return
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    t, q = transform.translation, transform.rotation
    rotation = Rotation.from_quat([q.x,q.y,q.z,q.w])
    for name, hue in [('red',0), ('green',60), ('blue',120),('barrier',150)]:
        delta = abs(hsv[:,:,0].astype(float)-hue)
        mask = ((np.minimum(delta,180-delta)<12) & (hsv[:,:,1]>125) &
                (hsv[:,:,2]>65) & np.isfinite(depth) & (depth>0)).astype('uint8')
        count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
        for index in range(1,count):
            if stats[index,4] < 65:
                continue
            v,u = np.where(labels==index)
            z = depth[v,u]
            points = np.column_stack(((u-k[2])*z/k[0], (v-k[5])*z/k[4], z))
            world = rotation.apply(points)+[t.x,t.y,t.z]
            if not np.isfinite(world).all():
                continue
            top = np.median(world[:,2])
            surface = world[abs(world[:,2]-top)<.004]
            if len(surface)>60 and .012<top<.22:
                yield name, surface


def acquire(node,required=("red","green","blue")):
    buffer = Buffer()
    listener = TransformListener(buffer,node)
    subs = []
    try:
        for typ,topic in [(Image,'image'),(Image,'depth_image'),(CameraInfo,'camera_info')]:
            subs.append(mf.Subscriber(node,typ,'/overhead/'+topic,qos_profile=5))
        return collect(node,required,buffer,subs)
    finally:
        for sub in subs:
            node.destroy_subscription(sub.sub)
        listener.unregister()


def collect(node,required,buffer,subs):
    bridge = CvBridge()
    sync = mf.TimeSynchronizer(subs, 8)
    seen = {}

    def frame(rgb,depth,info):
        if depth.encoding!='32FC1' or rgb.width!=depth.width or rgb.height!=depth.height:
            return
        try:
            tf = buffer.lookup_transform('world',depth.header.frame_id,
                                         rclpy.time.Time.from_msg(depth.header.stamp))
        except TransformException:
            return
        seen.clear()
        for name, points in detect(bridge.imgmsg_to_cv2(rgb,'rgb8'),
                                   bridge.imgmsg_to_cv2(depth), info.k, tf.transform):
            if name not in required or not (-.40 < np.median(points[:,1]) < -.036 and .27 < np.median(points[:,0]) < .65):
                continue
            print(name,np.median(points,axis=0),flush=True)
            seen[name] = points

    sync.registerCallback(frame)
    deadline = time.monotonic()+25
    while not set(required).issubset(seen) and time.monotonic()<deadline:
        rclpy.spin_once(node,timeout_sec=.25)
    if not set(required).issubset(seen):
        raise TimeoutError('incomplete RGB-D detection')
    return seen

def main():
    rclpy.init()
    node = rclpy.create_node("observe")
    try:
        acquire(node)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__=='__main__':
    main()
