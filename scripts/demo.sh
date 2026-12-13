#!/bin/bash
set -e
cd "$(dirname "$0")/.."
export GUI=${GUI:-1} DYNAMIC=${DYNAMIC:-1} SEED=${SEED:-43}
exec bash scripts/trial.sh
