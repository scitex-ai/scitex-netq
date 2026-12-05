"""SQLite storage with attribute search."""

from __future__ import annotations

import json
import sqlite3
import threading
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS peers (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session TEXT NOT NULL, role TEXT, ip TEXT, user_agent TEXT,
  attrs TEXT, joined_at REAL, left_at REAL
);
CREATE TABLE IF NOT EXISTS measurements (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session TEXT NOT NULL, ts REAL NOT NULL, window_start REAL, window_end REAL,
  user TEXT, site TEXT, device TEXT, condition TEXT, attrs TEXT,
  probes_sent INTEGER, probes_recv INTEGER, loss_rate REAL,
  probes_burst INTEGER, probes_burst_lost INTEGER,
  rtt_ms_mean REAL, rtt_ms_p50 REAL, rtt_ms_p95 REAL,
  latency_ms REAL, jitter_ms REAL, throughput_mbps REAL,
  ice_local_type TEXT, ice_remote_type TEXT, ice_protocol TEXT,
  ice_local_addr TEXT, ice_remote_addr TEXT,
  level TEXT, reason TEXT, judge_version TEXT
);
CREATE INDEX IF NOT EXISTS ix_m_session ON measurements(session);
CREATE INDEX IF NOT EXISTS ix_m_ts ON measurements(ts);
"""

SEARCHABLE = (
    "session",
    "user",
    "site",
    "device",
    "condition",
    "level",
    "ice_local_type",
    "ice_remote_type",
)

_COLUMNS = frozenset(
    "session ts window_start window_end user site device condition attrs "
    "probes_sent probes_recv loss_rate probes_burst probes_burst_lost "
    "rtt_ms_mean rtt_ms_p50 rtt_ms_p95 latency_ms jitter_ms throughput_mbps "
    "ice_local_type ice_remote_type ice_protocol ice_local_addr ice_remote_addr "
    "level reason judge_version".split()
)


class Store:
    """Thread-safe SQLite store for peers and judged measurement windows."""

    def __init__(self, path: str):
        self.path = path
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(SCHEMA)
        self._db.commit()

    def close(self) -> None:
        with self._lock:
            self._db.close()

    def add_peer(self, session: str, role: str, ip: str, ua: str, attrs: dict) -> int:
        with self._lock:
            cur = self._db.execute(
                "INSERT INTO peers(session, role, ip, user_agent, attrs, joined_at) VALUES (?,?,?,?,?,?)",
                (
                    session,
                    role,
                    ip,
                    ua,
                    json.dumps(attrs, ensure_ascii=False),
                    time.time(),
                ),
            )
            self._db.commit()
            return cur.lastrowid

    def peer_left(self, peer_id: int) -> None:
        with self._lock:
            self._db.execute(
                "UPDATE peers SET left_at=? WHERE id=?", (time.time(), peer_id)
            )
            self._db.commit()

    def add_measurement(self, row: dict) -> int:
        cols = [c for c in row if c != "id"]
        unknown = [c for c in cols if c not in _COLUMNS]
        if unknown:  # column names are interpolated into SQL: whitelist them
            raise ValueError(f"unknown measurement columns: {unknown}")
        with self._lock:
            cur = self._db.execute(
                f"INSERT INTO measurements({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                [row[c] for c in cols],
            )
            self._db.commit()
            return cur.lastrowid

    def search(
        self,
        since: float | None = None,
        until: float | None = None,
        limit: int = 1000,
        **attrs,
    ) -> list[dict]:
        """Return measurement rows, newest first, filtered by exact attribute match."""
        where, args = [], []
        for k, v in attrs.items():
            if v in (None, ""):
                continue
            if k not in SEARCHABLE:
                raise ValueError(f"not searchable: {k}")
            where.append(f"{k} = ?")
            args.append(v)
        if since is not None:
            where.append("ts >= ?")
            args.append(since)
        if until is not None:
            where.append("ts <= ?")
            args.append(until)
        sql = "SELECT * FROM measurements"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY ts DESC LIMIT ?"
        args.append(limit)
        with self._lock:
            return [dict(r) for r in self._db.execute(sql, args)]

    def peers(self, session: str | None = None) -> list[dict]:
        sql, args = "SELECT * FROM peers", []
        if session:
            sql += " WHERE session=?"
            args.append(session)
        with self._lock:
            return [dict(r) for r in self._db.execute(sql + " ORDER BY id", args)]

    def counts(self) -> dict:
        with self._lock:
            return {
                t: self._db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                for t in ("peers", "measurements")
            }
