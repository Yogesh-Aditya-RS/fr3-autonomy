# FR3 Autonomous Manipulation

**Perception, Motion Planning and Failure Recovery**

A simulated Franka Research 3 locates three parts from live RGB-D images, picks them with a parallel gripper and sorts them by color. When a marked obstacle moves, the controller cancels the active MoveGroup goal, updates the planning scene and replans from the current joint state.

[![Franka FR3 sorting station in Gazebo Harmonic](docs/media/run-43-9pj4Ih-gui.png)](docs/media/run-43-qRB3Yq-overview.mp4)

[Download the complete demonstration · 46 s MP4](docs/media/run-43-qRB3Yq-overview.mp4) · [Publication tests](docs/PUBLICATION.md) · [Historical benchmarks](docs/BENCHMARK.md)

The screenshot shows release check `9pj4Ih`. The video preserves all 685 overview frames from verified development run `qRB3Yq` at simulation speed.

## How it works

```mermaid
flowchart LR
  G[Gazebo Harmonic] -->|RGB-D and CameraInfo| P[HSV segmentation and TF2]
  P -->|part geometry| T[Pick and recovery loop]
  P -->|marker displacement or stale data| A[Motion guard]
  A -->|stop request| T
  T -->|IK and planning scene services| M[MoveIt 2]
  T -->|move_action| M
  M -->|RRTConnect arm trajectory| C[ros2_control]
  T -->|hand trajectory| C
  C --> G
  G -->|side image and joint states| T
  G -->|poses and fixture contacts| E[Independent evaluator]
```

- **Perception** synchronizes overhead color, depth and intrinsics. OpenCV masks isolate parts. TF2 projects samples into the world frame. SVD checks surface tilt before rectangle or circle fitting.
- **Manipulation** uses collision-aware KDL IK, OMPL RRTConnect and a planning-only payload model. Gazebo contact carries the object. Ground-truth poses feed only the evaluator.
- **Recovery** checks finger separation and side-camera color after lift and transfer. A confirmed loss can trigger fresh localization and a new grasp, with up to three attempts per color. Ambiguous payloads and unresolved action results stop the task.

## Run the demo

From the configured workspace root, run `./scripts/demo.sh`. Seed 43 enables the GUI and moving obstacle. The first output line gives the isolated run directory. Follow its `log/pick.txt` for progress. The GUI closes after scoring. Run one simulation at a time.

| Scenario | Command |
| --- | --- |
| Mixed shapes including a cube | `CUBE=1 SEED=44 bash scripts/trial.sh` |
| Missed closure | `TEST_MISS=1 SEED=17 ./scripts/demo.sh` |
| Drop after lift | `TEST_DROP=1 SEED=125 ./scripts/demo.sh` |
| Temporary camera loss | `SENSOR_FAULT=temporary SEED=17 bash scripts/trial.sh` |
| Record the demonstration | `CAPTURE=1 ./scripts/demo.sh` |

## Installation

Tested on Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic and MoveIt 2 with an RTX 3050 6 GB and 16 GB RAM. Use a clean Jazzy shell and a desktop session for the GUI. Install colcon, vcstool, rosdep, Xacro, ros_gz, MoveIt with OMPL, Gazebo Transport 13 and Messages 10 Python bindings, OpenCV, NumPy, SciPy and PyYAML. GUI recording also needs X11, xprop, xwininfo and xwd.

On an equivalently provisioned host, from the repository root run

```bash
source /opt/ros/jazzy/setup.bash
vcs import src < upstream.repos
git -C src/libfranka submodule update --init --recursive
bash scripts/deps.sh
bash scripts/build.sh
source scripts/env.sh
rosdep check --from-paths src/fr3_sort --ignore-src
python3 tests/test_publication.py
./scripts/demo.sh
```

The [dependency helper](scripts/deps.sh) unpacks packages locally using the host apt index. A clean-machine install remains unverified. See [environment notes](docs/environment.md).

## Results and limits

Across **17 regular development trials on 14 seeds**, 51/51 parts were lifted and correctly placed, 212/212 planning requests reached execution and 8/8 moving trials showed an obstacle response. Task checks passed in **16/17** trials. Mean wall time was 65.3 s. Seven trials had MoveIt teardown faults. No unintended moving-link contacts were detected on monitored fixtures. Historical logs lack individual sensor coverage. These observations span revisions and cannot establish final-release reliability.

Simulation only. The system assumes isolated, flat-topped parts on a level tray and a visible marked obstacle. Finger and camera checks provide no force control and may miss losses between samples. A hidden part or a drop outside the tray can require intervention.

## Repository

| Path | Contents |
| --- | --- |
| [src/fr3_sort](src/fr3_sort) | Workcell, perception, manipulation and recovery |
| [scripts](scripts) | Dependency setup, controller configuration and isolated trials |
| [tests](tests) | Fault injection, regression tests, scoring and capture |
| [evidence](evidence) | Archived summaries, checksums and failure records |
| [docs](docs) | [Development history](docs/DEVELOPMENT_LOG.md), tests and selected media |

Original contributions use [Apache-2.0](LICENSE). See [third-party notices](THIRD_PARTY_NOTICES.md) for Franka Robotics, Olive Robotics, MoveIt 2, OMPL and other dependencies.
