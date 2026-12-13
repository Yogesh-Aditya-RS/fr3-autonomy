#!/bin/bash
set -u
status=0
for seed in "$@"; do
    SEED=$seed bash scripts/trial.sh || status=1
done
exit "$status"
