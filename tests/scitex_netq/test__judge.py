"""Tests for scitex_netq._judge (threshold judgement)."""

import pytest

from scitex_netq import Judge, Level

GOOD = {"latency_ms": 10, "jitter_ms": 1, "loss_rate": 0, "throughput_mbps": 50}


@pytest.fixture
def judge():
    return Judge(levels=[Level("A", 50, 10, 0.01, 10), Level("B", 100, 20, 0.05, 1)])


def test_judge_all_good_metrics_gives_best_level(judge):
    # Arrange
    m = dict(GOOD)
    # Act
    level, _ = judge.judge(m)
    # Assert
    assert level == "A"


def test_judge_moderate_loss_drops_one_level(judge):
    # Arrange
    m = {**GOOD, "loss_rate": 0.02}
    # Act
    level, _ = judge.judge(m)
    # Assert
    assert level == "B"


def test_judge_excess_latency_falls_back_with_reason(judge):
    # Arrange
    m = {**GOOD, "latency_ms": 500}
    # Act
    result = judge.judge(m)
    # Assert
    assert result[0] == "NG" and "latency_ms" in result[1]


def test_judge_ignores_metric_not_measured_in_window(judge):
    # Arrange
    m = {**GOOD, "throughput_mbps": None}
    # Act
    level, _ = judge.judge(m)
    # Assert
    assert level == "A"


def test_judge_uses_custom_fallback_name():
    # Arrange
    j = Judge(levels=[Level("ok", max_latency_ms=1)], fallback="degraded")
    # Act
    level, _ = j.judge({"latency_ms": 2})
    # Assert
    assert level == "degraded"
