# v1.1.0 publication smoke record

## Initial candidate checks

The private development workspace and public v1.0.0 history were preserved. The candidate was built in an independent checkout of `27b2aac` with local copies of the pinned upstream sources and compatible Franka dependencies. The interactive attempt used a working tree before the helper correction and removal of local hardware controls.

| Check | Result |
| --- | --- |
| Independent colcon build, rosdep and lightweight regressions | Passed, 10/10 tests |
| First launch attempt | GPU query timed out in the personal monitor before simulation. Zero sorting trials. |
| Guarded retry, seed 43 | Gazebo, RViz, MoveIt and three controllers started. The installed obstacle helper failed to resolve its script from the session directory. |
| Obstacle response | The same helper was invoked separately in the existing session. It commanded 0.055 m/s over simulation time 45.468–46.327 s. The marker moved from x = 0.4643 to 0.5083 m. The task confirmed cancellation and replanned. |
| Physical pose score | 3/3 lifted and placed. All three final samples per part satisfied the bin bounds. No fixture contact score was collected. |
| Task and shutdown | Arm parked. Runner exit 1 due to the original helper failure. The harness requested shutdown. MoveIt and launch exited 0. |
| Second sort | Unattempted. The first task's exit ended the session before reset. |

Independent Gazebo pose samples from the attempt, in metres.

| Part | Peak height | Final x | Final y | Final z |
| --- | ---: | ---: | ---: | ---: |
| Red | 0.18610 | 0.20345 | 0.36178 | 0.02815 |
| Green | 0.19743 | 0.38435 | 0.36140 | 0.02981 |
| Blue | 0.26457 | 0.56405 | 0.36159 | 0.03141 |

The installed helper now resolves its Python file relative to its own directory. An offline check from an unrelated directory verified the path. Mocked Gazebo service requests verified seeded repeatability, a changed layout and the three remove/create pairs. The corrected build passed the dependency and regression checks. The next session is documented below.

The two historical clips use the original seed 17 overview stream, run `irM2x8`, revision `05ddcdeb471cb2a3df994aeee1523e8464717da3`. The obstacle clip covers simulation time 2.800–9.734 s (105 frames). The recovery clip covers 9.800–28.467 s (281 frames). Both were resized to 960 × 600 and decoded at 15 fps. The original AVI SHA-256 is `5d4ddc6f54004b0754b939d99a751203c19c11e49c856b69bcf07e8f51f9b83b`.


## Interactive session on 4a89343

The two tasks ran in one Gazebo session. The optional recorder stopped during an RViz screenshot before motion. The operator used the direct task commands and captured both runs manually.

| Step | Observed result |
| --- | --- |
| Seed 43 obstacle | The task confirmed cancellation and replanned. The arm parked after 169.26 s. Exit 0. |
| In-place randomization to seed 17 | The original command returned before Gazebo finished removing two models. Gazebo rejected the duplicate names and only red remained. A patched reset timed out on the obstacle service. Green and blue were restored directly in the existing world. Live poses confirmed all three on the tray and empty bins. |
| Seed 17 missed closure | The first red lift had zero elevated red pixels. The controller logged failed verification, reobserved, retried and logged `recovered red`. It then handled green and blue and parked. Exit 124. |
| Shutdown | MoveIt exited 0. The active session marker and all nine original process groups were gone. |

Both logs show transfers to the three intended bin centres and successful hand actions. Both recordings show an empty tray after the transfers. No independent post-sort pose or contact stream was saved. The screenshots do not resolve the parts inside the bins, so these runs have no independent placement score.

The recovery wrapper started at Unix time 1798265275.060. MoveIt reported final park success at 1798265469.077, about 194.02 s later. The 195-second wrapper expired during the final sleep or shutdown. The task retained exit 124. The interactive deadline now defaults to 300 seconds and accepts `--timeout` in wall seconds. Action deadlines and benchmark timeouts are unchanged.

## Corrected reset check

An isolated headless Gazebo world contained the table, bins, obstacle and three parts initialized in the bins. The installed `task randomize --seed 17` waited for the old models to disappear before creating their replacements. Five independent dynamic-pose samples confirmed the new layout within 10 mm of the seed targets. The task and server both exited 0. This check used no robot or sorting task.

| Part | Final x (m) | Final y (m) | Final z (m) |
| --- | ---: | ---: | ---: |
| Red | 0.42639 | -0.28861 | 0.02006 |
| Green | 0.44285 | -0.19409 | 0.02062 |
| Blue | 0.52326 | -0.09432 | 0.01998 |

[Obstacle excerpt](../docs/media/obstacle-interactive.webm) and [recovery excerpt](../docs/media/recovery-interactive.webm) show the first 38 s and 96 s of the respective desktop recordings, cropped to the Gazebo viewport at 12 fps. The original recordings and result screenshots remain private.

## Recovery validation on c72d71a

On December 26, the seed 17 launch in `cell-qcd1fi7o` ended before sorting. The result recorded task exit 1 and score exit 1. The pose file was empty.

On December 28, a fresh seed 17 session (`cell-st6gjmrt`) completed `ros2 run fr3_sort task sort --scenario miss` within the 300-second deadline. The first red lift produced zero elevated red pixels. The controller reported failed verification, reobserved the tray, retried the grasp and logged `recovered red`. It sorted green and blue and parked. **Task exit 0.**

The [independent Gazebo observer](../tests/evaluate.py) recorded dynamic poses. The [scorer](../tests/score.py) required a peak centre height above 0.10 m and the last three samples inside the assigned bin bounds. All three parts passed both checks. **Score exit 0.**

| Part | Peak height (m) | Final x (m) | Final y (m) | Final z (m) | Placement |
| --- | ---: | ---: | ---: | ---: | --- |
| Red | 0.33422 | 0.20123 | 0.36518 | 0.03009 | Pass |
| Green | 0.19065 | 0.38557 | 0.36086 | 0.03065 | Pass |
| Blue | 0.19879 | 0.56416 | 0.36170 | 0.03001 | Pass |

The local session directory under `log/interactive/` holds `result.txt`, `poses.txt` and `log/sort-1798467708631741887.txt`. The placement score covers lifts and final positions. The session was still active when the results were reviewed.
