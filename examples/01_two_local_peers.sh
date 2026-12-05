#!/usr/bin/env bash
# Example: measure between two browser tabs on this machine.
#
# Starts the management server on a local port, prints one URL to open in TWO
# browser tabs (or two browsers / devices that can reach this host), and on
# Ctrl-C lists the judged windows stored in SQLite.
#
#   ./01_two_local_peers.sh            # open the printed URL twice, then Ctrl-C
#   ./01_two_local_peers.sh --smoke    # no browser: post one synthetic window
#
# Environment: NETQ (CLI, default "scitex-netq"), PORT (default 8765),
#              DB (default: a new temp file).
#
# Both peers are on the same host, so the numbers describe the loopback path
# (sub-millisecond latency, ICE pair host/host). Put the peers on different
# networks to measure a real path.
set -euo pipefail

NETQ="${NETQ:-scitex-netq}"
PORT="${PORT:-8765}"
DB="${DB:-$(mktemp -d)/netq.sqlite3}"
BASE="http://127.0.0.1:${PORT}"
URL="${BASE}/measure?session=demo&user=example&site=localhost&device=tab"

$NETQ start-server --port "$PORT" --db "$DB" &
SERVER=$!
trap 'kill "$SERVER" 2>/dev/null || true; wait "$SERVER" 2>/dev/null || true' EXIT

for _ in $(seq 50); do
    curl -fsS "${BASE}/healthz" >/dev/null 2>&1 && break
    sleep 0.2
done
curl -fsS "${BASE}/healthz" >/dev/null

if [ "${1:-}" = "--smoke" ]; then
    # What a browser reports for one window: [rtt_ms, during_burst] samples
    # (rtt < 0 = echo never came back) plus the throughput burst result.
    SAMPLES="$(printf '[30.0,0],%.0s' $(seq 95))$(printf '[-1,0],%.0s' $(seq 4))[-1,0]"
    curl -fsS -X POST "${BASE}/api/report" -H 'content-type: application/json' \
        -d "{\"session\":\"smoke\",\"attrs\":{\"user\":\"example\",\"site\":\"localhost\"},\"samples\":[${SAMPLES}],\"throughput\":{\"bytes\":2500000,\"ms\":1000}}" \
        >/dev/null
else
    echo "Open this URL in TWO browser tabs, then press Ctrl-C here:"
    echo "  ${URL}"
    echo "Management page: ${BASE}/"
    trap 'true' INT
    wait "$SERVER" || true
    trap - INT
fi

kill "$SERVER" 2>/dev/null || true
wait "$SERVER" 2>/dev/null || true
$NETQ list-measurements --db "$DB"
