"""Capture only the Gazebo X11 window, or verify every frame in saved streams."""
import os
import re
import subprocess
import sys
import time
from pathlib import Path
import cv2
import numpy as np


def screenshot(group, label="gui"):
    if label == "gui":
        time.sleep(10)
    for line in subprocess.check_output(['xwininfo','-root','-tree'],text=True,timeout=2).splitlines():
        match=re.search(r'^\s*(0x[\da-f]+).*?\s(\d+)x(\d+)\+',line)
        if not match or int(match[2])<640 or int(match[3])<450:
            continue
        window=match[1]
        prop=subprocess.run(['xprop','-id',window,'_NET_WM_PID'],capture_output=True,text=True,timeout=2)
        pid=re.search(r'= (\d+)',prop.stdout)
        if not pid or os.getpgid(int(pid[1]))!=group:
            continue
        data=subprocess.check_output(['xwd','-silent','-id',window],timeout=4)
        hdr=np.frombuffer(data,dtype='>u4',count=25)
        offset,w,h,bpp,stride,count=map(int,hdr[[0,4,5,11,12,19]])
        print("XWD",hdr.tolist(),len(data),flush=True)
        if bpp not in (24,32):
            raise RuntimeError('unsupported X11 format')
        frame=np.frombuffer(data,dtype=np.uint8,offset=offset+12*count).reshape(h,stride)
        path=Path('evidence/screenshots')/(Path.cwd().name+'-'+label+'.png')
        if not cv2.imwrite(str(path),frame[:,:bpp//8*w].reshape(h,w,bpp//8)[:,:,:3]):
            raise IOError(path)
        print(path)
        return
    raise RuntimeError('no window in Gazebo process group')


def verify(path):
    cap=cv2.VideoCapture(str(path))
    count=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps=cap.get(cv2.CAP_PROP_FPS)
    if count<2 or fps<=0:
        raise IOError(path)
    for i in range(count):
        ok,frame=cap.read()
        if not ok:
            raise IOError(f'{path} failed at {i}')
        if i in (0,count//2,count-1):
            cv2.imwrite(f'evidence/screenshots/{path.stem}-{i}.png',frame)
    cap.release()
    print(path,count,'frames',round(count/fps,2),'seconds')
    stamps=Path('log')/path.stem.rsplit('-',1)[0]/'log'
    if Path.cwd().name==path.stem.rsplit('-',1)[0]:
        stamps=Path('log')
    if not (stamps/'interval').exists():
        raise RuntimeError("no saved simulation interval")
    if (stamps/'interval').exists():
        start,end=map(float,(stamps/'interval').read_text().split())
        samples=np.loadtxt(stamps/(path.stem.rsplit('-',1)[1]+'.times'))
        if len(samples)!=count or samples[0]>start or samples[-1]<end or np.any(np.diff(samples)<=0):
            raise RuntimeError('incomplete camera interval')
        gap=np.diff(samples).max()
        print('covered',start,end,'max gap',gap)
        if gap>3/fps or abs(count/fps-(samples[-1]-samples[0]))>max(.3,.05*count/fps):
            raise RuntimeError('dropped frames or playback duration mismatch')


if __name__=='__main__':
    if sys.argv[1]=='capture':
        screenshot(int(sys.argv[2]), *sys.argv[3:])
    else:
        failures=[]
        for arg in sys.argv[1:]:
            try:
                verify(Path(arg))
            except (RuntimeError,IOError) as exc:
                failures.append((arg,str(exc)))
        if failures:
            raise SystemExit(str(failures))
