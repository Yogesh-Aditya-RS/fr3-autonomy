#!/bin/bash
# Sequential, bounded batches. A nonzero run remains in the manifest.
set -eu
cd "$(dirname "$0")/.."
if (( $#<1 || $#>4 )); then echo 'Supply one to four numeric seeds'; exit 2; fi
mkdir -p log
manifest=$(mktemp log/batch-XXXXXX)
echo "manifest $manifest"
failed=0
for seed in "$@"; do
    [[ $seed =~ ^[0-9]+$ ]] || exit 2
    output=$(mktemp log/batch-output-XXXXXX)
    status=0
    SEED="$seed" bash scripts/trial.sh >"$output" 2>&1 || status=$?
    dir=$(head -1 "$output")
    printf '%s\t%s\t%s\t%s\n' "$seed" "$status" "$dir" "$output" >> "$manifest"
    echo "seed $seed exit $status $dir"
    grep -E '^simulation=|^failure|^recovered|confirmed cancel|^contact messages|Error:|UNSCORED' "$output" || true
    if (( status!=0 )); then failed=1; fi
done
exit "$failed"
