#!/bin/bash
set -e
group=$1
for i in {1..800}; do
    if grep -q 'arm started execution' log/moveit.txt; then
        trap 'kill -CONT -- "-$group" 2>/dev/null || true' EXIT
        kill -STOP -- "-$group"
        echo "overhead bridge paused"
        if [[ $SENSOR_FAULT == temporary ]]; then sleep 2.1; else sleep 10; fi
        echo "restoring overhead bridge"
        exit 0
    fi
    sleep .05
done
exit 1
