"""The example must run end to end against a real server process (smoke mode)."""

import os
import socket
import subprocess
import sys
from pathlib import Path

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "01_two_local_peers.sh"


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def test_example_smoke_mode_lists_one_judged_window(tmp_path):
    # Arrange
    env = {
        **os.environ,
        "NETQ": f"{sys.executable} -m scitex_netq",
        "PORT": str(_free_port()),
        "DB": str(tmp_path / "e.sqlite3"),
    }
    # Act
    out = subprocess.run(
        ["bash", str(EXAMPLE), "--smoke"],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    # Assert: header line + one row; 5 of 100 probes lost -> level NG by default
    assert out.stdout.strip().splitlines()[-1].endswith("\tNG"), out.stderr
