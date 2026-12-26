#!/usr/bin/python3
"""Persistent simulation and serialized task commands for one local workcell."""
import argparse
import fcntl
from math import dist
import os
from pathlib import Path
import secrets
import signal
import subprocess
import tempfile
from threading import Event
import time
import xml.etree.ElementTree as ET

from ament_index_python.packages import get_package_share_directory

SHARE = Path(get_package_share_directory("fr3_sort"))
ROOT = Path(os.getenv("FR3_SESSION_DIR", "log/interactive")).resolve()
ACTIVE = ROOT / "active"
DOMAIN = os.getenv("FR3_DOMAIN", "83")
PARTITION = os.getenv("FR3_PARTITION", "fr3_local_83")


def lock(name):
    handle = (ROOT / name).open("a")
    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    return handle


def start(args):
    ROOT.mkdir(parents=True, exist_ok=True)
    with lock("session.lock"):
        run = Path(tempfile.mkdtemp(prefix="cell-", dir=ROOT))
        os.chdir(run)
        for name in ("log", "build"):
            Path(name).mkdir()
        Path("seed").write_text(str(args.seed))
        Path("cube").write_text(args.cube)
        Path("domain").write_text(DOMAIN)
        Path("partition").write_text(PARTITION)
        env = dict(os.environ, ROS_DOMAIN_ID=DOMAIN, GZ_PARTITION=PARTITION,
                   ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST", SEED=str(args.seed),
                   CUBE=args.cube, GUI=args.gui, RVIZ=args.rviz, CAPTURE="0")
        print(f"Session {run} | seed {args.seed} | domain {DOMAIN}", flush=True)
        sim = subprocess.Popen(["bash", str(SHARE / "scripts/sim.sh"), "interactive"],
                               env=env, start_new_session=True)

        def stop(*_):
            sim.terminate()

        signal.signal(signal.SIGTERM, stop)
        signal.signal(signal.SIGINT, stop)
        try:
            ACTIVE.write_text(str(run))
            code = sim.wait()
        finally:
            ACTIVE.unlink(missing_ok=True)
            if sim.poll() is None:
                sim.terminate()
                sim.wait()
        if code != 143 or Path("log/moveit.exit").read_text().strip() != "0":
            raise SystemExit("Check simulation logs for startup or shutdown errors")
        print("Simulation stopped", flush=True)


def reset(seed, cube):
    """Replace movable parts only. Leave the server, clock and controllers running."""
    from gz.transport13 import Node
    from gz.msgs10.boolean_pb2 import Boolean
    from gz.msgs10.entity_factory_pb2 import EntityFactory
    from gz.msgs10.entity_pb2 import Entity
    from gz.msgs10.pose_pb2 import Pose
    from gz.msgs10.pose_v_pb2 import Pose_V

    node = Node()

    def request(service, msg):
        ok, result = node.request("/world/cell/" + service, msg, type(msg), Boolean, 5000)
        if not ok or not result.data:
            raise RuntimeError(f"Gazebo {service} failed (reply received: {ok})")

    # UserCommands acknowledges queued operations before the world applies them.
    # Use the live pose stream to confirm each phase, including partial resets.
    topic = "/world/cell/dynamic_pose/info"

    def wait_for(predicate, phase):
        matched = Event()
        positions = None

        def observe(message):
            nonlocal positions
            positions = {p.name: (p.position.x, p.position.y, p.position.z)
                         for p in message.pose if p.name in targets}
            if predicate(positions):
                matched.set()

        if not node.subscribe(Pose_V, topic, observe):
            raise RuntimeError("Cannot read Gazebo poses")
        try:
            if not matched.wait(5):
                raise RuntimeError(f"Reset {phase} unconfirmed. Live poses: {positions}")
            return positions
        finally:
            node.unsubscribe(topic)

    original = Path("build/cell.sdf")
    with tempfile.TemporaryDirectory(dir=".") as folder:
        target = Path(folder) / "build"
        target.mkdir()
        subprocess.run(["ros2", "run", "fr3_sort", "world.py", str(seed)],
                       cwd=folder, env=dict(os.environ, CUBE=cube), check=True)
        scene = target / "cell.sdf"
        world = ET.parse(scene).find("world")
        parts = [world.find(f"model[@name='block{i}']") for i in range(3)]
        obstacle = world.find("model[@name='obstacle']")
        x, y, z, *_ = map(float, obstacle.findtext("pose").split())
        pose = Pose(name="obstacle")
        pose.position.x, pose.position.y, pose.position.z = x, y, z
        pose.orientation.w = 1.0
        targets = {part.get("name"): tuple(map(float, part.findtext("pose").split()[:3]))
                   for part in parts}
        present = wait_for(lambda current: True, "initial scene")
        Path("dirty").touch()
        request("set_pose", pose)
        for name in present:
            request("remove", Entity(name=name, type=Entity.MODEL))
        wait_for(lambda current: not current, "removal")
        for part in parts:
            model = ET.tostring(part, encoding="unicode")
            request("create", EntityFactory(sdf=f'<sdf version="1.9">{model}</sdf>'))
        wait_for(lambda current: all(name in current and dist(current[name], target) < .01
                                     for name, target in targets.items()), "placement")
        scene.replace(original)
    Path("seed").write_text(str(seed))
    Path("cube").write_text(cube)
    Path("sorted").unlink(missing_ok=True)
    Path("dirty").unlink()
    print(f"Scene reset | seed {seed} | cube {cube}")


def sort(scenario, timeout):
    if Path("sorted").exists():
        raise SystemExit("Reset or randomize the scene before sorting again.")
    env = dict(os.environ, FR3_PARK="1", TEST_MISS=str(int(scenario == "miss")),
               TEST_DROP=str(int(scenario == "drop")), CAPTURE="0")
    stamp = time.time_ns()
    output = Path(f"log/sort-{stamp}.txt")
    print(f"Sorting | {scenario} | seed {Path('seed').read_text()} | {output}", flush=True)
    Path("dirty").touch()
    helper = None
    if scenario == "obstacle":
        env["MOTION_OFFSET"] = str(Path("log/moveit.txt").stat().st_size)
        helper = subprocess.Popen(["bash", str(SHARE / "tests/move_obstacle.sh")], env=env,
                                  start_new_session=True)
    try:
        with output.open("w") as log:
            cmd = ["timeout", "-k", "3", str(timeout), "ros2", "run", "fr3_sort", "pick.py",
                   "--ros-args", "-p", "use_sim_time:=true"]
            with subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True) as task:
                for line in task.stdout:
                    print(line, end="", flush=True)
                    log.write(line)
                    log.flush()
            if task.returncode:
                raise SystemExit(task.returncode)
        Path("sorted").touch()
        Path("dirty").unlink()
        if helper and helper.wait(timeout=10):
            raise RuntimeError("Obstacle command failed")
        if scenario == "obstacle":
            text = output.read_text()
            if "confirmed cancel" not in text or "replan from current state" not in text:
                raise RuntimeError("No confirmed obstacle response")
        if scenario in ("miss", "drop") and "recovered red" not in output.read_text():
            raise RuntimeError("No confirmed grasp recovery")
    finally:
        if helper and helper.poll() is None:
            os.killpg(helper.pid, signal.SIGTERM)
            helper.wait()
    print("Sort complete. Simulation still running.")


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    launch = commands.add_parser("start")
    launch.add_argument("seed", type=int)
    for option in ("cube", "gui", "rviz"):
        launch.add_argument(option, choices=["0", "1"])
    task = commands.add_parser("sort")
    task.add_argument(
        "--scenario", choices=["nominal", "obstacle", "miss", "drop"], default="nominal")
    task.add_argument("--timeout", type=int, default=300,
                      help="Whole interactive task deadline in wall seconds (default: 300)")
    commands.add_parser("reset")
    randomize = commands.add_parser("randomize")
    randomize.add_argument("--seed", type=int, default=secrets.randbits(32))
    randomize.add_argument("--cube", action="store_true")
    args = parser.parse_args()
    if args.command == "start":
        return start(args)
    if not ACTIVE.exists():
        parser.error("Start the workcell with ros2 launch fr3_sort cell.launch.py")
    with lock("task.lock"):
        os.chdir(ACTIVE.read_text())
        if not Path("ready").exists():
            raise SystemExit("Simulation is starting or stopped.")
        os.environ.update(ROS_DOMAIN_ID=Path("domain").read_text(),
                          GZ_PARTITION=Path("partition").read_text(),
                          ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
        if Path("dirty").exists():
            raise SystemExit("Incomplete task or reset. Restart the session.")
        if args.command == "sort":
            if args.timeout <= 0:
                parser.error("--timeout must be positive")
            return sort(args.scenario, args.timeout)
        if args.command == "reset":
            cube = Path("cube").read_text()
            return reset(int(Path("seed").read_text()), cube)
        reset(args.seed, str(int(args.cube)))


if __name__ == "__main__":
    main()
