# FR3 Version 1 historical benchmarks

[Recorded source revisions](../evidence/benchmarks/revisions.csv) lists the full Git revision from each original run directory. The public history begins at v1.0.0. Development commit identifiers refer to the original private history. A recorded revision identifies the parent of the tested working tree. See [publication checks](PUBLICATION.md) for working-tree changes.

## Release check

The diff from `6df1cbe` to `fa22250` changes README, two documentation files,
three benchmark CSVs and the offline batch summarizer. Runtime sources, launch
scripts and simulation configuration are identical. The GUI check therefore
covers that runtime. Publication fixes have separate [test records](PUBLICATION.md).


The exact command `./scripts/demo.sh` ran on the configured Ubuntu 24.04 Jazzy host at code revision 6df1cbe. [Seed 43 release evidence](../evidence/benchmarks/release.csv) records the separate 70 s GUI run 9pj4Ih. Both the script and move_group exited 0. The active simulated clock advanced, all three controllers activated and RRTConnect executed. RGB-D measured the marker moving from x 0.4643 to 0.5021 m. MoveGroup confirmed cancellation and resumed after a scene update. The red cuboid, green upright cylinder and blue cuboid reached peak center heights of 186, 210 and 263 mm. All three settled in the correct bins. The 143,470 contact messages showed no moving robot–fixture pair. The GUI was inspected in [the archived screenshot](media/run-43-9pj4Ih-gui.png).

## Archived reliability batches

[All 18 rows](../evidence/benchmarks/v1.csv) include 17 regular trials over 14 distinct seeds plus one physical camera occlusion. The batches span development revisions. Manual reruns remain separate. The requested freeze ended testing before 20 regular runs. These results do not estimate a single revision's reliability.

| Regular trial measure | Observation |
|---|---|
| Physical lifts and correct bin placements | 51/51 for each measure |
| Task checks through simulation exit | 16/17 |
| Trials with no recorded script or teardown failure | 10/17, including 8 without a recorded move_group exit code |
| Explicitly clean move_group exits | 2/2 after the library fix, seeds 61 and 62 |
| MoveGroup requests reaching trajectory execution | 212/212 |
| Completed arm motions | 204/212, with 8 intended cancellations |
| Measured marker movement, cancel and replan | 8/8 moving trials |
| Unintended moving-link contact pairs on monitored fixtures | 0 across 17 trials |
| Arm execution errors and timeouts | 0 of each in the 17 regular trials |
| Wall time per three-part trial | 1,110 s / 17 = 65.3 s including launch and shutdown |
| Amortized time per sorted part | 1,110 s / 51 = 21.8 s |

Seven regular trials had MoveIt teardown faults after physical placement. These were 51, 52, both 53 runs, 54 and the first 61 and 62 runs. Seed 53 KtuDlr additionally failed with shell exit 2 after a shared launch script was edited during execution. The runner now snapshots project code. An unmapped address during rclcpp callback destruction matched the controller plugin mapping. Keeping that library resident only in move_group resolved the fault in both repeat trials and the GUI release check. The other eight historical regular runs had no logged crash but no explicit MoveIt exit measurement.

## Fault and development evidence

[Eleven additional records](../evidence/benchmarks/integration.csv) are separate from the reliability batches and release check. The four first-attempt faults involving a missed closure, interrupted hand goal, intentional physical drop and interrupted arm motion each recovered on an autonomous retry (4/4, one of each). The two failed-closure cases recovered 2/2. Each ended with three correct placements. The injected arm error was MoveIt -4. The 2.1 s overhead bridge interruption recovered 1/1. Sustained loss canceled and timed out 1/1, with no placement. The separate shutter trial in the batch CSV physically occluded the camera and resumed 1/1, with three placements and a teardown crash.

Seed 43 UZYf9S placed all parts but missed the obstacle response. GyUbI2 passed motion checks but failed video timing. qRB3Yq passed both. Stationary 42 PTYKd2 stopped after one lift when marker visibility failed. Its later batch pass was a separate launch. Seed 44 passed the mixed cube trial. [Development log](DEVELOPMENT_LOG.md) retains earlier failures, including the excluded stale startup evaluation and initial seed 125 timeout. Historical rates in that log use different scenes and are not pooled here.

## Interpretation

The independent evaluator requires center height above 100 mm, the last three samples within 52 mm of the intended bin center on each horizontal axis and center height between 25 and 55 mm, plus physical contact with that bin. Ground truth is never supplied to manipulation. The planning denominator counts combined MoveGroup requests, excluding rejected IK candidates. Expected base mounting and part contacts are excluded from moving-link fixture counts. Fixture telemetry cannot prove absence of self-contact, unintended part contact or every transient collision.

In the CSV, complete describes task checks and accepted additionally excludes observed shutdown failures and nonzero runner exits. Unmeasured shutdown remains unknown. The integration table also includes interrupted or partially completed runs. Historical contact records only contain aggregate message counts. Individual fixture coverage is unknown. Current scoring requires per-topic records and reports silent fixtures separately. The archived totals were reproduced byte for byte locally with the original scorer. Raw trial directories and manifests are excluded from Git. In the original development workspace, use the archived scorer to reproduce the historical definition

```bash
archive=$(mktemp -d)
git show fa22250:tests/report.py > "$archive/report.py"
git show fa22250:tests/summarize_batches.py > "$archive/summarize_batches.py"
python3 "$archive/summarize_batches.py" log/batch-{ZX4qJJ,XzEGpJ,TPpG15,cTHCFG,QCUK5Q,seA8mV,FKTYWJ}
```
