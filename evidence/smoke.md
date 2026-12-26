# V1.1 publication candidate smoke record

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

The installed helper now resolves its Python file relative to its own directory. An offline check from an unrelated directory verified the path. Mocked Gazebo service requests verified seeded repeatability, a changed layout and the three remove/create pairs. The corrected build passed the dependency and regression checks. Live in-place reset, a second sort and the final public launch path require [interactive verification](../docs/CAPTURE.md).

The two historical clips use the original seed 17 overview stream, run `irM2x8`, revision `05ddcdeb471cb2a3df994aeee1523e8464717da3`. The obstacle clip covers simulation time 2.800–9.734 s (105 frames). The recovery clip covers 9.800–28.467 s (281 frames). Both were resized to 960 × 600 and decoded at 15 fps. The original AVI SHA-256 is `5d4ddc6f54004b0754b939d99a751203c19c11e49c856b69bcf07e8f51f9b83b`.
