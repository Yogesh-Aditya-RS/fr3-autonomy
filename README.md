# Franka FR3 Autonomous Manipulation

A seven-axis Franka FR3 picks randomly placed parts and sorts them into red, green and blue bins. A Python controller uses RGB-D images to plan each grasp. If the obstacle moves during a trajectory, the controller cancels the motion and replans from the measured joint state. If a grasp fails, it looks again and retries.

**ROS 2 Jazzy · Gazebo Harmonic · MoveIt 2 · OMPL · OpenCV · TF2 · ros2_control**

[![FR3 reaching into the pickup tray beside three colour-coded bins](docs/media/run-43-qRB3Yq-overview-342.png)](docs/media/run-43-qRB3Yq-overview.mp4)

[**Watch the complete sort · 46 s**](docs/media/run-43-qRB3Yq-overview.mp4) · [Gazebo workstation](docs/media/run-43-9pj4Ih-gui.png) · [Run records](evidence/benchmarks/revisions.csv)

The overview camera follows the full seed 43 sort at simulation speed. The workstation screenshot shows a separate GUI run with the same seed.

## How the robot sorts

1. **Localize the parts.** OpenCV segments each colour in synchronized RGB-D frames. Camera intrinsics turn depth pixels into 3D points. TF2 transforms them into the world frame at the image timestamp.
2. **Plan the grasp.** The controller fits the top surface and uses the part outline to choose wrist orientation and jaw opening. MoveIt 2 checks joint limits and collisions, solves inverse kinematics with KDL and plans the arm trajectory with OMPL RRTConnect.
3. **Carry and release.** Finger contact moves the part in Gazebo. A temporary collision volume in the planning scene accounts for the payload during transfer. The controller opens the gripper over the matching bin.

### Dynamic obstacle response

The motion guard tracks a magenta marker in the overhead camera. Displacement or stale observations trigger cancellation. After confirmation and three stable observations, the controller updates the obstacle geometry and plans again from the current joint state.

[Obstacle response · 7 s](docs/media/run-17-irM2x8-obstacle.mp4) · [Gazebo viewport · 38 s](docs/media/obstacle-interactive.webm)

### Autonomous grasp recovery

After lift and transfer, the controller checks finger separation and looks for elevated pixels of the expected colour in a side camera. A confirmed loss triggers fresh localization and another grasp, with up to three attempts per colour. Ambiguous feedback or an unresolved motion result stops the task.

[Missed grasp and retry · 19 s](docs/media/run-17-irM2x8-recovery.mp4) · [Gazebo viewport · 96 s](docs/media/recovery-interactive.webm)

The short clips show seed 17 at simulation speed. The sort, clips and workstation screenshot come from revisions `f06c850`, `05ddcde` and `6df1cbe`, respectively. The viewport excerpts show a separate interactive session at wall-clock speed. Its recovery task parked before the runner timed out. The scored recovery below came from a later run.

## System architecture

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

The task controller sends arm and hand commands through ROS 2. The optional evaluator reads Gazebo poses independently and supplies no input to the controller.

## Installation

Use Ubuntu 24.04 with ROS 2 Jazzy Desktop, the ROS and Gazebo package repositories, initialized rosdep and a fresh Bash shell. The tested setup used Python 3.12, Gazebo Sim 8.15.0 and MoveIt 2.12.4. [Environment and dependency details](docs/environment.md)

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

For interactive use, allow 16 GB RAM, a multicore CPU, an Ogre2-capable GPU and 10 GB free for builds and recordings. The tested workstation used a Core i5-13450HX and an RTX 3050 Laptop GPU with 6 GB VRAM. The publication build reused pinned dependencies. A fresh-machine install remains unverified.

## Run the cell

Launch Gazebo, RViz, MoveIt and the controllers in one terminal at the repository root.

```bash
source scripts/env.sh
ros2 launch fr3_sort cell.launch.py
```

Wait for **FR3 ready**, then open a second terminal at the repository root. Sort once, randomize the scene and run a recovery test in the same simulation.

```bash
source scripts/env.sh
ros2 run fr3_sort task sort
ros2 run fr3_sort task randomize --seed 17
ros2 run fr3_sort task sort --scenario miss
```

The arm parks after each sort. Run `reset` or `randomize` before the next sort. Press **Ctrl+C** in the launch terminal to shut down the cell.

### Task commands

| Action | Command |
| --- | --- |
| Sort by colour | `ros2 run fr3_sort task sort` |
| Move the obstacle during execution | `ros2 run fr3_sort task sort --scenario obstacle` |
| Skip the first gripper closure | `ros2 run fr3_sort task sort --scenario miss` |
| Release the part after lift | `ros2 run fr3_sort task sort --scenario drop` |
| Restore the same layout | `ros2 run fr3_sort task reset` |
| Generate a new layout | `ros2 run fr3_sort task randomize` |

### Configuration

- **Scene** — Use `seed:=17` at launch or `randomize --seed 17` to reproduce part positions, dimensions, yaw and cylinder assignment. Add `cube:=1` at launch or `--cube` when randomizing to include a cube.
- **Display** — Add `gui:=0 rviz:=0` to the launch command for headless execution.
- **Deadline** — The interactive task allows 300 wall-clock seconds by default. Use `sort --timeout 360` to extend it.
- **Motion** — Adjust controller settings in [controllers.yaml](scripts/controllers.yaml) and planning settings in [moveit.py](scripts/moveit.py).

## Repository structure

| Location | Contents |
| --- | --- |
| [src/fr3_sort](src/fr3_sort) | ROS 2 package with separate modules for perception, grasp planning, feedback, obstacle monitoring and scene generation |
| [scripts](scripts) | Build and launch helpers, session control and motion configuration |
| [tests](tests) | Regression checks, fault injection, recording and independent pose scoring |
| [docs](docs) · [evidence](evidence) | Demonstrations, experiment methods, measurements and failure records |

## Verified results

| Release check | Result |
| --- | --- |
| Missed grasp, seed 17 | Red grasp recovered and arm parked. Task exit 0, independent score exit 0, 3/3 parts lifted and placed. |
| Obstacle response, seed 43 | Cancellation confirmed, trajectory replanned and arm parked. Task exit 0. |
| Scene reset | An isolated Gazebo check restored all three parts to the seeded tray within 10 mm of their targets. |
| Package | Independent build, dependency check and 10/10 regression tests passed. |

The [smoke record](evidence/smoke.md) includes final coordinates, earlier launch and reset failures and the recovery timeout. The corrected reset and scored recovery were verified in separate sessions.

**Historical benchmarks** across 17 trials on 14 seeds recorded 51/51 correct placements, 8/8 obstacle responses in moving trials and 16/17 successful task checks. A three-part trial averaged 65.3 s including startup and shutdown. Seven trials had MoveIt teardown faults. [Methods and per-run results](docs/BENCHMARK.md)

The [optional evaluator](docs/CAPTURE.md) checks that each part rises above 100 mm and that its last three pose samples fall within its assigned bin. The system assumes separated, flat-topped parts, a level tray and a visible obstacle marker. Occlusion and drops outside the tray can require intervention. The manipulation results come from Gazebo, with partial fixture contact coverage.

## Author and license

**Yogesh Aditya R S** · [Apache-2.0](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
