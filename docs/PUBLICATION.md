# Historical publication verification

The following bounded trials ran on the configured Jazzy host. Each used a new ROS domain and Gazebo partition, a source snapshot and independent pose and contact evaluation. These are local working-tree tests following `fa22250`. The revision file records the parent commit. The snapshot checksums identify the actual tested files.

| Run | Scenario | Seconds | Placed | Runner exit | MoveIt exit |
| --- | --- | ---: | ---: | ---: | ---: |
| run-43-XwpNdg | GUI, first coverage check failed | 67 | 3/3 | 1 | 0 |
| run-43-evWrAh | GUI with moving obstacle | 66 | 3/3 | 0 | 0 |
| run-44-mCiwlI | Mixed shapes with cube | 63 | 3/3 | 0 | 0 |
| run-17-AYjbtX | Missed closure, moving obstacle | 78 | 3/3 | 0 | 0 |
| run-125-EXxT59 | Physical drop, moving obstacle | 81 | 3/3 | 0 | 0 |

All five simulations exited 0 and wrote cleanup markers. The arm, hand and joint state broadcaster activated. Every moving trial recorded displacement, terminal cancellation, replanning and resumed execution. Both injected grasp failures were detected after lift and recovered on red. The two fault runs used headless mode with `DYNAMIC=1`.

The first scorer required a message from each of 18 contact topics. All 18 were discovered and subscribed, but only the table, obstacle and three bin floors emitted messages. The revised task check requires those five, verifies all expected topic identities and rejects observed moving robot–fixture contacts. All runs showed no such pair in received data. **Coverage of the workstation and 12 bin walls remains unknown.** The first scoring failure is retained even though the revised scorer would accept the task.

## Evidence and media

Full run logs remain local under `log/<run>/`. [Per-run measurements](../evidence/benchmarks/publication.csv) retain the original runner exit separately from task checks. Reproduce the historical table using the instructions in [BENCHMARK.md](BENCHMARK.md).

For the original recordings, the three streams for each run passed frame decoding and timestamp checks against their respective manipulation intervals. To inspect the original recordings locally, run the following from the development workspace root. The verifier also writes sampled screenshots.

```bash
timeout 60 python3 tests/window.py evidence/videos/run-43-qRB3Yq-{overview,overhead,side}.avi
timeout 60 python3 tests/window.py evidence/failures/run-17-irM2x8-{overview,overhead,side}.avi
```

The [overview still](media/run-43-qRB3Yq-overview-342.png) and [complete MP4](media/run-43-qRB3Yq-overview.mp4) come from the same trial. To publish additional angles, attach the validated original AVI files to the GitHub Release for the approved tag. Label each asset with its original run ID, camera, simulation time base and scenario. Include SHA-256 checksums and link the release from the README. Keep raw recordings outside Git.
