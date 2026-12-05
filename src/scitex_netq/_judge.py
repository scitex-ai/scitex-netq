"""Server-side quality-level judgement from configurable thresholds."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Level:
    """A quality level; a window qualifies if ALL given bounds hold.

    ``None`` bounds are ignored, and so are metrics missing from a window.
    Levels are evaluated best-first.
    """

    name: str
    max_latency_ms: float | None = None
    max_jitter_ms: float | None = None
    max_loss_rate: float | None = None
    min_throughput_mbps: float | None = None


@dataclass
class Judge:
    """Ordered list of levels plus the name returned when none qualifies.

    ``version`` is stored with every judged window so results judged under
    different threshold sets stay distinguishable.
    """

    levels: list[Level]
    fallback: str = "NG"
    version: str = "unversioned"

    def _violations(self, lv: Level, m: dict) -> list[str]:
        v = []
        checks = [
            ("latency_ms", lv.max_latency_ms, lambda x, t: x <= t),
            ("jitter_ms", lv.max_jitter_ms, lambda x, t: x <= t),
            ("loss_rate", lv.max_loss_rate, lambda x, t: x <= t),
            ("throughput_mbps", lv.min_throughput_mbps, lambda x, t: x >= t),
        ]
        for key, thr, ok in checks:
            if thr is None:
                continue
            x = m.get(key)
            if x is None:  # not measured in this window (e.g. no burst) -> not judged
                continue
            if not ok(x, thr):
                v.append(f"{key}={round(x, 4)} vs {thr}")
        return v

    def judge(self, metrics: dict) -> tuple[str, str]:
        """Return (level_name, reason). Reason lists why better levels failed."""
        reasons = []
        for lv in self.levels:
            v = self._violations(lv, metrics)
            if not v:
                return lv.name, "; ".join(reasons)
            reasons.append(f"not {lv.name}: " + ", ".join(v))
        return self.fallback, "; ".join(reasons)
