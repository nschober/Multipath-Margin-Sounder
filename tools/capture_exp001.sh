#!/usr/bin/env bash
# Capture one labeled EXP-001 interval from the two flashed ESP32 nodes.
# The service owns both UARTs normally; this script always returns them to it.
set -euo pipefail

if [[ $# -ne 2 || ! $1 =~ ^[a-z0-9][a-z0-9_-]*$ || ! $2 =~ ^[1-9][0-9]*$ ]]; then
    echo "Usage: $0 LABEL DURATION_SECONDS" >&2
    echo "LABEL: lowercase letters, digits, _ or -; DURATION_SECONDS: positive integer" >&2
    exit 2
fi

label=$1
duration=$2
repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
stamp=$(date -u +%Y%m%dT%H%M%SZ)
run_dir="$repo_dir/data/EXP-001/${label}-${stamp}"
service=verdant-radar-web.service
pid_a=
pid_b=

if [[ -e $run_dir ]]; then
    echo "Refusing to overwrite $run_dir" >&2
    exit 1
fi

restore_hub() {
    [[ -n $pid_a ]] && kill "$pid_a" 2>/dev/null || true
    [[ -n $pid_b ]] && kill "$pid_b" 2>/dev/null || true
    sudo -n systemctl start "$service" || true
}
trap restore_hub EXIT INT TERM

mkdir -p "$run_dir"
printf 'utc_start=%s\nlabel=%s\nduration_seconds=%s\ngit_commit=%s\n' \
    "$(date -u --iso-8601=seconds)" "$label" "$duration" \
    "$(git -C "$repo_dir" rev-parse HEAD)" > "$run_dir/provenance.txt"

sudo -n systemctl stop "$service"
stty -F /dev/ttyUSB0 115200 raw -echo
stty -F /dev/ttyUSB1 115200 raw -echo

timeout "$duration" cat /dev/ttyUSB0 > "$run_dir/node-a.log" & pid_a=$!
timeout "$duration" cat /dev/ttyUSB1 > "$run_dir/node-b.log" & pid_b=$!
wait "$pid_a" || true
wait "$pid_b" || true
pid_a=
pid_b=

sudo -n systemctl start "$service"
trap - EXIT INT TERM
sudo -n systemctl is-active --quiet "$service"
printf 'saved=%s\n' "$run_dir"
wc -c "$run_dir/node-a.log" "$run_dir/node-b.log"
