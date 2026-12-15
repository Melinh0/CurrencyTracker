import numpy as np

from backend.api.routes.predictions import trend_reversion_forecast


class TestTrendReversionForecast:
    def test_recovers_after_drop_below_long_term_trend(self):
        x = np.arange(370, dtype=float)
        y = 5.0 + 0.002 * x
        y[-1] -= 0.30
        path = trend_reversion_forecast(y, 30)
        assert path[-1] > y[-1]
        assert path[-1] < y[-1] + 0.30

    def test_falls_after_spike_above_long_term_trend(self):
        y = np.full(370, 5.0, dtype=float)
        y[-1] = 5.50
        path = trend_reversion_forecast(y, 30)
        assert path[-1] < y[-1]
        assert path[-1] > 4.9

    def test_flat_series_stays_flat(self):
        y = np.full(370, 5.0, dtype=float)
        path = trend_reversion_forecast(y, 30)
        assert np.allclose(path, 5.0)

    def test_uptrend_keeps_rising_moderately(self):
        x = np.arange(370, dtype=float)
        y = 5.0 + 0.002 * x
        path = trend_reversion_forecast(y, 30)
        assert path[-1] > y[-1]
        assert (path[-1] / y[-1] - 1) < 0.05

    def test_first_day_is_close_to_last_rate(self):
        x = np.arange(370, dtype=float)
        y = 5.0 + 0.002 * x + 0.03 * np.sin(x / 7.0)
        path = trend_reversion_forecast(y, 30)
        assert abs(path[0] / y[-1] - 1) < 0.02

    def test_short_series_returns_last_rate(self):
        y = np.array([5.0, 5.1, 5.2])
        path = trend_reversion_forecast(y, 7)
        assert np.allclose(path, 5.2)

    def test_direction_is_not_always_the_same_across_regimes(self):
        x = np.arange(370, dtype=float)
        base = 5.0 + 0.002 * x
        below = base.copy()
        below[-1] -= 0.30
        above = base.copy()
        above[-1] += 0.30
        up = trend_reversion_forecast(below, 30)
        down = trend_reversion_forecast(above, 30)
        assert up[-1] > below[-1]
        assert down[-1] < above[-1]
