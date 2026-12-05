#!/usr/bin/env bash
# Run every example in its non-interactive mode.
set -euo pipefail
cd "$(dirname "$0")"
./01_two_local_peers.sh --smoke
