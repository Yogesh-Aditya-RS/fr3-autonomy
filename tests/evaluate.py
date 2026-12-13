"""Read-only Gazebo physics observer, independent of all autonomy nodes."""
import signal
import time
from gz.transport13 import Node
from gz.msgs10.pose_v_pb2 import Pose_V

transport=Node()
running=True
last=-1.
started=time.monotonic()


def stop(*_):
    global running
    running=False


def sample(message):
    global last
    stamp=message.header.stamp.sec+message.header.stamp.nsec*1e-9
    if stamp-last<.095:
        return
    last=stamp
    for pose in message.pose:
        if pose.name in ('block0','block1','block2'):
            p=pose.position
            print(round(stamp,4),pose.name,round(p.x,5),round(p.y,5),round(p.z,5),flush=True)


signal.signal(signal.SIGTERM,stop)
signal.signal(signal.SIGINT,stop)
transport.subscribe(Pose_V,'/world/cell/dynamic_pose/info',sample)
while running and time.monotonic()-started<230:
    time.sleep(.1)
