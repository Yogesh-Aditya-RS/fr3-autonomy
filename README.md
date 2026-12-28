# Franka FR3 Autonomous Manipulation

**Vision-Guided Pick-and-Place, Dynamic Obstacle Avoidance and Autonomous Failure Recovery.**

A simulated Franka Research 3 sorts three randomly placed parts into red, green and blue bins. The controller estimates each grasp from live RGB-D images. When an obstacle moves during execution, it cancels the active goal, refreshes the planning scene and replans from the measured joint state.

[![Gazebo view of the FR3, pickup tray and three sorting bins](docs/media/run-43-9pj4Ih-gui.png)](docs/media/run-43-qRB3Yq-overview.mp4)

[Complete sort · 46 s](docs/media/run-43-qRB3Yq-overview.mp4) · [Obstacle response · 7 s](docs/media/run-17-irM2x8-obstacle.mp4) · [Missed grasp and retry · 19 s](docs/media/run-17-irM2x8-recovery.mp4)

Historical Gazebo recordings at simulation speed. The full sort is seed 43 at `f06c850`. Both clips are from seed 17 at `05ddcde`. The screenshot is from a separate GUI run at `6df1cbe`. [Run records](evidence/benchmarks/revisions.csv)

[Interactive obstacle response · 38 s](docs/media/obstacle-interactive.webm) · [Interactive grasp recovery · 96 s](docs/media/recovery-interactive.webm)

These excerpts show the Gazebo viewport at wall-clock speed during the December 26 interactive session. The recovery task parked before the runner timed out at 195 seconds. A separate December 28 run completed recovery and passed independent placement scoring.

## Architecture

```mermaid
flowchart LR
    G[Gazebo Harmonic] -->|RGB-D and intrinsics| V[OpenCV and TF2]
    V -->|Part pose and dimensions| P[Python task controller]
    V -->|Marker displacement or stale data| S[Motion guard]
    S -->|Cancel and replan| P
    P -->|KDL IK and scene updates| M[MoveIt 2]
    M -->|OMPL RRTConnect| C[ros2_control]
    P -->|Hand trajectory| C
    C -->|Arm and fingers| G
    G -->|Side image and joint states| P
    G -->|Poses and contacts| E[Independent evaluator]
```

- **Perception** synchronizes RGB, depth and camera intrinsics. HSV masks isolate parts. TF2, surface fitting and contour geometry estimate position, yaw and jaw opening.
- **Manipulation** uses collision-aware IK, joint limits and MoveIt trajectory execution. Gazebo contact carries the part. A temporary collision volume represents the payload in MoveIt.
- **Recovery** checks finger separation and side-camera colour after lift and transfer. Confirmed loss triggers fresh localization and a new grasp, with up to three attempts per colour. Ambiguous payloads and unresolved action results stop the task.

## Installation

Tested on Ubuntu 24.04.5 LTS with ROS 2 Jazzy, Gazebo Sim 8.15.0 (Harmonic), ros_gz 1.0.25, MoveIt 2.12.4 and Python 3.12. Start with the Jazzy desktop, ROS and Gazebo package repositories, an initialized rosdep database and a fresh Bash shell.

```bash
sudo apt update
sudo apt install git python3-vcstool python3-colcon-common-extensions python3-rosdep \
  ros-jazzy-moveit ros-jazzy-ros-gz ros-jazzy-cv-bridge ros-jazzy-message-filters \
  python3-opencv python3-scipy python3-numpy python3-yaml
git clone https://github.com/Yogesh-Aditya-RS/fr3-autonomy.git
cd fr3-autonomy
source /opt/ros/jazzy/setup.bash
vcs import src < upstream.repos
git -C src/libfranka submodule update --init --recursive
bash scripts/deps.sh
bash scripts/build.sh
source scripts/env.sh
rosdep check --from-paths src/fr3_sort --ignore-src
python3 tests/test_publication.py
```

The dependency helper extracts missing controller packages into `.deps/`. The publication build reused an isolated copy of the pinned dependency install and rebuilt `fr3_sort`. A fresh-machine installation remains unverified. [Environment details](docs/environment.md)

## Run the cell

From the repository root, launch once in the first terminal.

```bash
source scripts/env.sh
ros2 launch fr3_sort cell.launch.py
```

Wait for **FR3 ready**. In a second terminal at the repository root, run `source scripts/env.sh` once. Choose one sort per scene.

| Action | Command |
| --- | --- |
| Normal sorting | `ros2 run fr3_sort task sort` |
| Moving obstacle | `ros2 run fr3_sort task sort --scenario obstacle` |
| Reset the current layout | `ros2 run fr3_sort task reset` |
| Reset with randomized objects | `ros2 run fr3_sort task randomize` |
| Recover from a missed grasp | `ros2 run fr3_sort task sort --scenario miss` |

The arm parks after sorting. Before the next sort, use either reset command. Gazebo, RViz, MoveIt and the controllers stay running. Press **Ctrl+C** in the launch terminal to shut down.

The interactive task has a 300-second wall-clock deadline. Use `sort --timeout 360` to adjust it. Use `randomize --seed 17` for a repeatable layout, `randomize --cube` to include a cube or `sort --scenario drop` to open the gripper after lift. [Optional recording and evaluation](docs/CAPTURE.md)

| Location | Purpose |
| --- | --- |
| [src/fr3_sort](src/fr3_sort) | ROS package, workcell generation, perception, planning and feedback |
| [scripts](scripts) | Session control, controller settings, MoveIt configuration and bounded trials |
| [tests](tests) | Regression checks, fault injection, recording and physical scoring |
| [evidence](evidence) | Release smoke checks, historical measurements, source revisions and failure records |

Use `gui:=0 rviz:=0` for headless operation. `scripts/controllers.yaml` configures the controllers. `scripts/moveit.py` selects the planner and trajectory settings. Standalone benchmark trials use `scripts/trial.sh` and clean up their own processes on exit.

## v1.1.0 validation

| Evidence | Outcome |
| --- | --- |
| Historical V1 development, 17 regular trials on 14 seeds | 51/51 parts lifted and placed, 16/17 task checks passed, 8/8 moving trials showed obstacle response |
| Historical fault injection | Four first-attempt faults recovered in four individual trials. Sustained camera loss stopped the task. |
| December 26 interactive session, seed 43 | Confirmed obstacle cancellation, replanned, sorted and parked. Task exit 0. |
| Same session, seed 17 | Missed closure detected, red grasp recovered and arm parked. Task exit 124 at the 195-second deadline. |
| Corrected reset | Isolated Gazebo test returned all three parts to the seeded tray and cleared the bins. Exit 0. |
| December 28 recovery, seed 17 | The controller detected the missed red grasp, reobserved the tray, retried and parked. Task exit 0. Independent Gazebo pose scoring confirmed 3/3 lifts and placements. Score exit 0. |
| Package checks | Independent build, dependency check and 10/10 regression tests passed. |

The December 26 reset lost two parts. The operator restored them in the running scene before recovery. Both recordings show the transfers and empty tray. Final bin coordinates were unavailable for those two tasks. The corrected reset was verified separately. The December 28 recovery ran in a fresh session with the 300-second interactive deadline. Seven historical trials had MoveIt teardown faults. [Historical results](docs/BENCHMARK.md) · [Smoke record](evidence/smoke.md)

## Hardware and limitations

The lowest tested configuration is the available workstation with an Intel Core i5-13450HX, 16 GB RAM and a GeForce RTX 3050 Laptop GPU with 6 GB VRAM. Lower hardware requirements have yet to be measured. For interactive use, I recommend a comparable multicore CPU, 16 GB RAM, an Ogre2-capable GPU and 10 GB free for dependencies, builds and recordings.

The isolated workspace used roughly 1 GB before new recordings. The GUI session used several CPU cores across Gazebo, RViz and MoveIt. An archived 46-second overview AVI used 43 MB. Peak RAM and VRAM were unmeasured. Users manage hardware resources through their operating system and drivers.

Simulation only. The system assumes separated, flat-topped parts, a level tray and a visible marked obstacle. Occlusion, drops outside the tray and losses between samples can require intervention. Fixture telemetry has incomplete coverage. No physical robot validation or industrial safety certification is claimed.

**Yogesh Aditya R S** · [Apache-2.0](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
