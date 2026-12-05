"""Tests for scitex_netq._metrics (pure computations)."""

import random

import pytest

from scitex_netq import rfc3550_jitter, summarize_window


@pytest.fixture
def window():
    samples = [(20.0, 0)] * 90 + [(-1, 0)] * 10 + [(500.0, 1)] * 5
    return summarize_window(samples, throughput_bytes=1_250_000, throughput_ms=1000)


def test_jitter_of_constant_delay_is_zero():
    # Arrange
    vals = [10.0] * 50
    # Act
    j = rfc3550_jitter(vals)
    # Assert
    assert j == 0.0


def test_jitter_of_single_sample_is_undefined():
    # Arrange
    vals = [10.0]
    # Act
    j = rfc3550_jitter(vals)
    # Assert
    assert j is None


def test_jitter_of_gaussian_delay_converges_to_mean_abs_diff():
    # Arrange: D ~ N(0, 10*sqrt2) -> E|D| = 10*sqrt2*sqrt(2/pi) = 11.28
    rng = random.Random(0)
    vals = [50 + rng.gauss(0, 10) for _ in range(5000)]
    # Act
    j = rfc3550_jitter(vals)
    # Assert
    assert abs(j - 11.28) < 1.5


def test_window_loss_rate_counts_unanswered_probes(window):
    # Arrange
    expected = 10 / 100  # burst-flagged probes excluded
    # Act
    got = window["loss_rate"]
    # Assert
    assert abs(got - expected) < 1e-9


def test_window_latency_excludes_burst_flagged_probes(window):
    # Arrange
    expected_one_way = 10.0
    # Act
    got = window["latency_ms"]
    # Assert
    assert got == expected_one_way


def test_window_throughput_converts_bytes_per_ms_to_mbps(window):
    # Arrange
    expected = 10.0
    # Act
    got = window["throughput_mbps"]
    # Assert
    assert abs(got - expected) < 1e-9


def test_window_counts_burst_flagged_probes_separately(window):
    # Arrange
    expected = 5
    # Act
    got = window["probes_burst"]
    # Assert
    assert got == expected


def test_window_without_burst_has_no_throughput():
    # Arrange
    samples = [(20.0, 0)] * 10
    # Act
    out = summarize_window(samples)
    # Assert
    assert out["throughput_mbps"] is None


def test_empty_window_has_undefined_loss_rate():
    # Arrange
    samples = []
    # Act
    out = summarize_window(samples)
    # Assert
    assert out["loss_rate"] is None
