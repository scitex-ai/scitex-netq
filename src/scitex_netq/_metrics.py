"""Pure metric computations (no I/O) for one measurement window.

Probe model: the offerer sends sequenced probes over an unordered,
no-retransmit WebRTC DataChannel; the answerer echoes each probe back.
A probe sample is ``(rtt_ms, during_burst)`` where ``rtt_ms < 0`` means the
echo never arrived within the grace period (= lost on the round trip).
"""

from __future__ import annotations

import statistics
from collections.abc import Iterable, Sequence


def rfc3550_jitter(values: Sequence[float]) -> float | None:
    """RFC 3550 interarrival-jitter estimator applied to a delay series.

    ``J_i = J_{i-1} + (abs(D_i) - J_{i-1}) / 16``, with ``D_i = v_i - v_{i-1}``.
    The estimator is seeded with the mean ``abs(D)`` of the first 16 differences so a
    single short window is not biased towards zero. The window value is the
    time-average of the running J (the instantaneous J is an EWMA over ~16
    packets and too noisy to summarize a whole window).
    """
    if len(values) < 2:
        return None
    diffs = [abs(b - a) for a, b in zip(values, values[1:])]
    j = sum(diffs[:16]) / len(diffs[:16])
    acc = 0.0
    for d in diffs:
        j += (d - j) / 16.0
        acc += j
    return acc / len(diffs)


def _percentile(sorted_vals: Sequence[float], q: float) -> float:
    if not sorted_vals:
        return float("nan")
    k = (len(sorted_vals) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def summarize_window(
    samples: Iterable[Sequence],
    throughput_bytes: int | None = None,
    throughput_ms: float | None = None,
) -> dict:
    """Summarize one window of probe samples (+ optional bulk transfer result).

    Latency, jitter AND loss use only probes in flight outside a throughput
    burst: the burst deliberately saturates the path (and the shared SCTP
    association), so probes during it measure self-induced congestion, not the
    network. ``probes_burst_lost`` keeps that count for transparency.
    Latency is reported as RTT/2 (one-way estimate without clock sync).
    """
    samples = [(float(s[0]), bool(s[1]) if len(s) > 1 else False) for s in samples]
    quiet = [(r, b) for r, b in samples if not b] or samples
    sent = len(quiet)
    got = [r for r, _ in quiet if r >= 0]
    out: dict = {
        "probes_sent": sent,
        "probes_recv": len(got),
        "loss_rate": (1.0 - len(got) / sent) if sent else None,
        "probes_burst": sum(1 for _, b in samples if b),
        "probes_burst_lost": sum(1 for r, b in samples if b and r < 0),
        "rtt_ms_mean": None,
        "rtt_ms_p50": None,
        "rtt_ms_p95": None,
        "latency_ms": None,
        "jitter_ms": None,
        "throughput_mbps": None,
    }
    if got:
        s = sorted(got)
        out["rtt_ms_mean"] = statistics.fmean(got)
        out["rtt_ms_p50"] = _percentile(s, 0.5)
        out["rtt_ms_p95"] = _percentile(s, 0.95)
        out["latency_ms"] = out["rtt_ms_p50"] / 2.0
        out["jitter_ms"] = rfc3550_jitter(got)
    if throughput_bytes and throughput_ms and throughput_ms > 0:
        out["throughput_mbps"] = throughput_bytes * 8 / (throughput_ms / 1000.0) / 1e6
    return out
