#!/usr/bin/python3
"""Record and score one task in the active cell, using independent Gazebo observers."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import cv2
import numpy as np

from window import screenshot

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=["nominal", "obstacle", "miss", "drop"])
    args = parser.parse_args()
    root = Path(os.getenv("FR3_SESSION_DIR", "log/interactive")).resolve()
    session = Path((root / "active").read_text())
    if not (session / "ready").exists():
        raise SystemExit("Wait for FR3 ready in the launch terminal.")
    os.environ.update(FR3_SESSION_DIR=str(root), ROS_DOMAIN_ID=(session / "domain").read_text(),
                      GZ_PARTITION=(session / "partition").read_text())
    out = Path(tempfile.mkdtemp(prefix=args.scenario + "-", dir=session))
    os.chdir(out)
    for folder in ("log", "evidence/screenshots", "evidence/videos"):
        Path(folder).mkdir(parents=True)
    print(f"Recording {out}", flush=True)
    (out / "seed").write_text((session / "seed").read_text())
    for label in ("gui", "rviz"):
        pid = session / "log" / (label + ".pid")
        if pid.exists():
            screenshot(int(pid.read_text()), label + "-view")
    groups = (session / "groups").read_text().split()
    timestamps = Path("log/overview.times")
    with Path("log/poses.txt").open("w") as poses:
        evaluator = subprocess.Popen([sys.executable, HERE / "evaluate.py"], stdout=poses)
        recorder = subprocess.Popen([sys.executable, HERE / "gz_capture.py", "overview"])
        try:
            deadline = time.monotonic() + 15
            while not timestamps.exists() or not timestamps.stat().st_size:
                if recorder.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("Camera stream unavailable")
                time.sleep(.1)
            with Path("terminal.txt").open("w") as terminal:
                cmd = ["ros2", "run", "fr3_sort", "task", "sort", "--scenario", args.scenario]
                with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                      text=True) as task:
                    for line in task.stdout:
                        terminal.write(line)
                        print(line, end="", flush=True)
            if task.returncode:
                raise SystemExit(task.returncode)
        finally:
            for child in (recorder, evaluator):
                child.terminate()
                child.wait(timeout=10)
    for group in groups:
        os.killpg(int(group), 0)
    print("Original simulation process groups still present.")
    subprocess.run([sys.executable, HERE / "score.py", "log/poses.txt"], check=True)
    video = next(Path("evidence/videos").glob("*.avi"))
    stamps = np.loadtxt(timestamps)
    cap = cv2.VideoCapture(str(video))
    frames = 0
    while cap.read()[0]:
        frames += 1
    cap.release()
    if frames != len(stamps) or frames < 2 or np.any(np.diff(stamps) <= 0):
        raise SystemExit("Invalid recording or timestamps")
    print(f"{video} | {frames} frames | max simulation gap {np.diff(stamps).max():.3f}s")


if __name__ == "__main__":
    main()
