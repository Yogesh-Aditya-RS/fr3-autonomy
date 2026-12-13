"""Record raw Gazebo camera frames directly. No images are synthesized."""
import os
import signal
import time
from pathlib import Path
import cv2
import numpy as np
from gz.transport13 import Node
from gz.msgs10.image_pb2 import Image

running=True
def stop(*args):
    global running
    running=False


def record(view,topic,fps):
    transport=Node()
    run=Path.cwd().name
    folder='failures' if any(os.getenv(k)=='1' for k in ('TEST_MISS','TEST_DROP')) else 'videos'
    writer=None
    with open(f'log/{view}.times','w',buffering=1) as stamps:
        def callback(msg):
            nonlocal writer
            if not running:
                return
            pixels=np.frombuffer(msg.data,np.uint8).reshape(msg.height,msg.width,3)
            frame=cv2.cvtColor(pixels,cv2.COLOR_RGB2BGR)
            if writer is None:
                path=f'evidence/{folder}/{run}-{view}.avi'
                writer=cv2.VideoWriter(path,cv2.VideoWriter_fourcc(*'MJPG'),fps,(msg.width,msg.height))
                if not writer.isOpened():
                    raise IOError(path)
                cv2.imwrite(f'evidence/screenshots/{run}-{view}.png',frame)
            writer.write(frame)
            print(msg.header.stamp.sec+msg.header.stamp.nsec*1e-9,file=stamps)

        transport.subscribe(Image,topic,callback)
        while running:
            time.sleep(.1)
        transport.unsubscribe(topic)
        if writer is not None:
            writer.release()


if __name__=='__main__':
    import sys
    signal.signal(signal.SIGINT,stop)
    signal.signal(signal.SIGTERM,stop)
    view=sys.argv[1]
    record(view,*{'overview':('/overview',15),'overhead':('/overhead/image',8),'side':('/side',12)}[view])
