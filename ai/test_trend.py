"""Unit tests for trend detection functions in ai_engine.py."""
from __future__ import annotations

import pytest
from  ai_engine import (
    _linear_trend,
    _rolling_trend,
    _exponential_smoothing,
)


# ---------------------------------------------------------------------------
# _linear_trend
# ---------------------------------------------------------------------------
class TestLinearTrend:
    def test_empty_list(self):
        assert _linear_trend([]) == 0.0

    def test_single_value(self):
        assert _linear_trend([42.0]) == 0.0

    def test_constant_values(self):
        assert _linear_trend([5.0, 5.0, 5.0, 5.0]) == 0.0

    def test_perfect_positive_trend(self):
        # y = x, so slope should be ~1.0
        values = [1.0, 2.0, 3.0, 4.0, 5.0]
        result = _linear_trend(values)
        assert 0.9 < result < 1.1

    def test_perfect_negative_trend(self):
        # y = -x, so slope should be ~-1.0
        values = [5.0, 4.0, 3.0, 2.0, 1.0]
        result = _linear_trend(values)
        assert -1.1 < result < -0.9

    def test_upward_trend(self):
        values = [10.0, 12.0, 14.0, 16.0, 18.0]
        result = _linear_trend(values)
        assert result > 0  # Positive slope

    def test_downward_trend(self):
        values = [20.0, 17.0, 14.0, 11.0, 8.0]
        result = _linear_trend(values)
        assert result < 0  # Negative slope


# ---------------------------------------------------------------------------
# _rolling_trend
# ---------------------------------------------------------------------------
class TestRollingTrend:
    def test_empty_list(self):
        assert _rolling_trend([]) == 0.0

    def test_short_list(self):
        # Fewer points than window => returns 0.0
        assert _rolling_trend([1.0, 2.0], window=6) == 0.0

    def test_window_exact(self):
        values = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
        result = _rolling_trend(values, window=6)
        assert result > 0  # Positive trend

    def test_only_uses_last_window(self):
        # First 6 months: steadily rising; last 6 months: flat
        values = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0]
        result = _rolling_trend(values, window=6)
        assert abs(result) < 0.01  # Flat trend for last window

    def test_window_larger_than_data(self):
        values = [1.0, 2.0, 3.0]
        result = _rolling_trend(values, window=10)
        assert result == 0.0  # Not enough data


# ---------------------------------------------------------------------------
# _exponential_smoothing
# ---------------------------------------------------------------------------
class TestExponentialSmoothing:
    def test_empty_list(self):
        assert _exponential_smoothing([]) == 0.0

    def test_single_value(self):
        assert _exponential_smoothing([42.0]) == 0.0

    def test_constant_values(self):
        assert _exponential_smoothing([5.0, 5.0, 5.0, 5.0]) == 0.0

    def test_upward_trend(self):
        values = [10.0, 12.0, 14.0, 16.0, 18.0]
        result = _exponential_smoothing(values)
        assert result > 0  # Positive slope

    def test_downward_trend(self):
        values = [20.0, 17.0, 14.0, 11.0, 8.0]
        result = _exponential_smoothing(values)
        assert result < 0  # Negative slope

    def test_response_to_recent_change(self):
        # Long flat trend, then a sudden spike
        values = [10.0] * 20 + [20.0]
        result = _exponential_smoothing(values)
        assert result > 0  # Should detect the recent positive change

    def test_recent_drop(self):
        # Long flat trend, then a sudden drop
        values = [10.0] * 20 + [5.0]
        result = _exponential_smoothing(values)
        assert result < 0  # Should detect the recent negative change


# ---------------------------------------------------------------------------
# Integration-style tests
# ---------------------------------------------------------------------------
class TestTrendComparison:
    def test_rolling_more_responsive_than_linear(self):
        """Rolling trend should react faster to recent changes than full-series linear trend."""
        # Flat for a long time, then steep rise at the end.
        values = [10.0] * 20 + [20.0, 30.0, 40.0]
        linear = _linear_trend(values)
        rolling = _rolling_trend(values, window=6)
        # Rolling should be more positive than the full linear trend which is dampened
        # by the 20 flat values.
        assert rolling > linear

    def test_exponential_tracks_recent_changes(self):
        """EMA should be most responsive to the most recent values."""
        values = [10.0] * 20 + [20.0]
        linear = _linear_trend(values)
        ema_slope = _exponential_smoothing(values)
        # EMA should detect the recent jump better than linear trend which is dampened
        assert ema_slope > linear