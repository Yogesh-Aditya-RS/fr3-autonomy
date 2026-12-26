# Optional recording and evaluation

Use the [direct task commands](../README.md#run-the-cell) for manual recording. Capture Gazebo and RViz after **FR3 ready**. Start video before each sort and stop after the arm parks. Save original files in the active session's `media/` directory under `log/interactive/`. Keep the scenario, seed and task exit with each recording.

## Independent pose scoring

In a separate terminal at the repository root, start the observer before a sort. Choose a fresh filename for each task.

```bash
source scripts/env.sh
cell=$(cat log/interactive/active)
python3 tests/evaluate.py > "$cell/obstacle-poses.txt"
```

After the task finishes, press **Ctrl+C** in the observer terminal and score the samples before resetting.

```bash
python3 tests/score.py "$cell/obstacle-poses.txt"
```

Expect three `placed True` lines and exit 0. The observer stops after 230 seconds. The separate benchmark also checks fixture contacts.

## Optional automatic recording

The X11 recorder runs a task itself. Use it in place of a direct sort when you want automated screenshots, video and pose scoring. It needs `xwd`, `xprop` and `xwininfo`, and both windows must be discoverable by their process groups. If window capture fails before motion, use the direct task command.

## Launch

In the first terminal, from the repository root

```bash
source scripts/env.sh
ros2 launch fr3_sort cell.launch.py seed:=43 gui:=1 rviz:=1
```

Wait for **FR3 ready**. Keep both windows visible and large enough to show the robot, tray and bins. In RViz, display the robot and planning scene in the world frame.

## Capture and validate

In a second terminal, from the same root

```bash
source scripts/env.sh
set -o pipefail
cell=$(cat log/interactive/active)
cat "$cell/groups"
python3 tests/record_sort.py obstacle 2>&1 | tee "$cell/obstacle.txt"
```

The recorder saves both X11 windows, the overview video, simulation timestamps, terminal output and independent pose samples. Check for `confirmed cancel`, `replan from current state`, three `placed True` lines and `parked`. The first video is the complete demonstration. Keep the simulation open.

If the first task succeeds, reset the scene with a new seed and record the missed closure. This replaces the three parts and restores the obstacle in the same Gazebo world.

```bash
ros2 run fr3_sort task randomize --seed 17
python3 tests/record_sort.py miss 2>&1 | tee "$cell/recovery.txt"
cat "$cell/groups"
find "$cell" -type f \( -name '*.avi' -o -name '*.png' -o -name terminal.txt \)
```

Check for a failed verification, fresh observation, `recovered red`, three correct placements and the original process groups. Each task uses a fresh log directory. Retain any failure and its exit status. The pose scorer checks lifts and final positions. The bounded benchmark also checks fixture contacts.

Press **Ctrl+C** in the first terminal. Check the shutdown from the second terminal.

```bash
cat "$cell/log/moveit.exit"
test ! -e log/interactive/active
while read -r group; do
  if kill -0 -- "-$group" 2>/dev/null; then echo "Group still running $group"; fi
done < "$cell/groups"
```

Expect MoveIt exit 0, no active session and no remaining groups.

## Export clips

After shutdown, review both recordings. The following optional FFmpeg commands use the same footage. Choose the start and duration from the actual playback so each clip includes the trigger and resumed motion. These example offsets are editing defaults, since timing varies.

```bash
obstacle=$(find "$cell"/obstacle-*/evidence/videos -name '*-overview.avi' -print -quit)
recovery=$(find "$cell"/miss-*/evidence/videos -name '*-overview.avi' -print -quit)
ffmpeg -i "$obstacle" -c:v libx264 -pix_fmt yuv420p "$cell/demo.mp4"
ffmpeg -ss 2 -t 10 -i "$obstacle" -c:v libx264 -pix_fmt yuv420p "$cell/obstacle.mp4"
ffmpeg -ss 7 -t 22 -i "$recovery" -c:v libx264 -pix_fmt yuv420p "$cell/recovery.mp4"
sha256sum "$cell"/*.mp4 > "$cell/media.sha256"
```

Review the screenshots and terminal text for personal information before publishing. Keep original timestamps, source revision, seed and score with each clip. Label playback by simulation time.
