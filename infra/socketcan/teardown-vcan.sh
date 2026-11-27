#!/usr/bin/env bash
set -euo pipefail
interface="${1:-vcan0}"
if ip link show "$interface" >/dev/null 2>&1; then sudo ip link delete "$interface"; fi
