"""Save full-length, spatially cropped views of a real recorded Gazebo run."""
from pathlib import Path
import sys
import cv2

source=Path(sys.argv[1])
if not source.name.endswith('-overview.avi'):
    raise ValueError('expected a 1280 by 800 overview recording')
camera=cv2.VideoCapture(str(source))
fps=camera.get(cv2.CAP_PROP_FPS)
count=int(camera.get(cv2.CAP_PROP_FRAME_COUNT))
if not (fps>0 and count>0):
    raise IOError(source)
writers={}
try:
    for name in ('pickup','placement'):
        path=source.with_name(source.stem[:-8]+name+'.avi')
        if path.exists():
            raise FileExistsError(path)
        writers[name]=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),fps,(480,400))
        if not writers[name].isOpened():
            raise IOError(path)
    for i in range(count):
        ok,frame=camera.read()
        if not ok or frame.shape[:2]!=(800,1280):
            raise IOError(i)
        writers['pickup'].write(frame[300:700,220:700])
        writers['placement'].write(frame[250:650,620:1100])
finally:
    for writer in writers.values():
        writer.release()
    camera.release()
for name in writers:
    clip=cv2.VideoCapture(str(source.with_name(source.stem[:-8]+name+'.avi')))
    if int(clip.get(cv2.CAP_PROP_FRAME_COUNT))!=count:
        raise IOError(name)
    for i in range(count):
        if not clip.read()[0]:
            raise IOError(i)
    clip.release()
    print(name,count,'frames decoded',fps,'fps')
