#!/bin/bash
set -eo pipefail
source scripts/env.sh
mkdir -p log
exec 9>log/trial.lock
flock -n 9 || { echo 'Another trial is running'; exit 2; }
export SEED=${SEED:-$RANDOM}
[[ $SEED =~ ^[0-9]+$ ]]
out=$(mktemp -d "$PWD/log/run-$SEED-XXXXXX")
echo "$out"
export RUN_DIR="$out"
export FR3_DOMAIN=$((10+RANDOM%70))
export FR3_PARTITION="fr3_$(basename "$out")"
mkdir "$out"/{log,build}
mkdir "$out/src"
cp -r scripts tests "$out/"
cp -r src/fr3_sort "$out/src/"
for d in src/franka_ros2 src/franka_description install .deps evidence; do
    ln -s "$PWD/$d" "$out/$d"
done
(cd "$out" && find scripts tests src/fr3_sort -type f ! -path '*/__pycache__/*' -print0 | sort -z | xargs -0 sha256sum > source.sha256)
bash -n "$out/scripts/sim.sh"
git rev-parse HEAD > "$out/revision"
printf 'seed=%s domain=%s partition=%s dynamic=%s speed=%s miss=%s drop=%s\n' "$SEED" "$FR3_DOMAIN" "$FR3_PARTITION" "${DYNAMIC:-0}" "${SPEED:-0.055}" "${TEST_MISS:-0}" "${TEST_DROP:-0}" > "$out/settings"
echo "cube=${CUBE:-0} action_fault=${ACTION_FAULT:-none} sensor_fault=${SENSOR_FAULT:-none} gui=${GUI:-0} capture=${CAPTURE:-0}" >> "$out/settings"
# Use the already built overlay. The snapshot holds the trial sources.
test -f "$out/install/fr3_sort/share/fr3_sort/package.xml"
cd "$out"
status=0
timeout -k 20 240 bash scripts/sim.sh pick > log/pick.txt 2>&1 || status=$?
echo "simulation=$status elapsed=$SECONDS" | tee status
grep -E 'failure|recovered|Error|cancel|replan' log/pick.txt || true
if [[ $status != 0 ]]; then echo "UNSCORED failed execution"; exit "$status"; fi
test -s log/evaluation.txt && test -f cleaned || exit 3
grep -q "clock ready" log/pick.txt
for controller in arm hand joint_state_broadcaster; do grep -q "Configured and activated $controller" log/pick.txt; done
grep -q "geometric::RRTConnect" log/moveit.txt
grep -q "Solution was found and executed" log/moveit.txt
if [[ ${DYNAMIC:-0} == 1 ]]; then
    grep -q "commanded velocity" log/disturbance.txt
    python3 - <<'PYTEST'
from pathlib import Path
from math import dist
import re
log=Path("log/pick.txt").read_text()
centers=[list(map(float,row.split())) for row in re.findall(r'^barrier \[([^\]]+)\]',log,re.M)]
if not any(dist(a,b)>.018 for a,b in zip(centers,centers[1:])) or not re.search(
        'confirmed cancel.*replan from current state.*executed wall',log,re.S):
    raise SystemExit('missing obstacle displacement, cancellation or resumed execution')
PYTEST
fi
if [[ ${TEST_MISS:-0} == 1 || ${TEST_DROP:-0} == 1 ]]; then grep -q "^recovered" log/pick.txt || exit 5; fi
if [[ ${SENSOR_FAULT:-none} != none ]]; then grep -q "confirmed cancel" log/pick.txt || exit 7; fi
if [[ -n $ACTION_FAULT ]]; then grep -q "interrupted $ACTION_FAULT" log/fault.txt && grep -q "^recovered" log/pick.txt || exit 8; fi
python3 tests/score.py log/evaluation.txt | tee score.txt
PYTHONPATH=tests:$PYTHONPATH python3 - <<'PY' | tee contact_score.txt
import json
from fixture_contacts import task_coverage
data=json.load(open('log/contacts.json'))
if not task_coverage(data):
    raise SystemExit('incomplete fixture telemetry, collision count unknown')
silent=[t.split('/')[4] for t,n in data['by_topic'].items() if not n]
if silent:
    print('Unknown contact coverage on silent fixtures',sorted(silent))
print('contact messages',data['frames'],'observed moving robot-fixture pairs',data['collisions'])
if not data['frames'] or data['collisions']:
    raise SystemExit(6)
for i in range(3):
    if not any(a.startswith(f'bin{i}::') and b.startswith(f'block{i}::') for a,b in data['pairs']):
        raise SystemExit(f'missing physical bin contact {i}')
PY
if [[ $CAPTURE == 1 ]]; then
    folder=videos
    if [[ $TEST_DROP == 1 || $TEST_MISS == 1 ]]; then folder=failures; fi
    timeout -k 2 50 python3 tests/window.py evidence/"$folder"/"$(basename "$PWD")"-*.avi | tee video_check.txt
fi
if [[ $(cat log/moveit.exit) != 0 ]]; then
    echo 'MoveIt exited abnormally during shutdown'
    exit 9
fi
