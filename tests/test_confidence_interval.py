import math

from backend.ml.prediction.service import z_score_for, compute_interval, daily_volatility


class TestConfidenceInterval:
    def test_z_score_grows_with_confidence(self):
        z90 = z_score_for(0.90)
        z95 = z_score_for(0.95)
        z99 = z_score_for(0.99)
        assert 1.6 < z90 < 1.7
        assert 1.9 < z95 < 2.0
        assert 2.5 < z99 < 2.6
        assert z90 < z95 < z99

    def test_interval_widens_with_confidence_level(self):
        rate = 5.80
        vol = 0.006
        lower90, upper90 = compute_interval(rate, vol, 7, 0.90)
        lower95, upper95 = compute_interval(rate, vol, 7, 0.95)
        lower99, upper99 = compute_interval(rate, vol, 7, 0.99)
        width90 = upper90 - lower90
        width95 = upper95 - lower95
        width99 = upper99 - lower99
        assert width90 < width95 < width99
        for lower, upper in ((lower90, upper90), (lower95, upper95), (lower99, upper99)):
            assert lower <= rate <= upper

    def test_interval_widens_with_horizon(self):
        rate = 5.80
        vol = 0.006
        _, upper1 = compute_interval(rate, vol, 1, 0.95)
        _, upper30 = compute_interval(rate, vol, 30, 0.95)
        assert upper30 - rate > upper1 - rate
        assert math.isclose((upper30 - rate) / (upper1 - rate), math.sqrt(30), rel_tol=0.01)

    def test_daily_volatility_from_dataframe(self):
        import pandas as pd

        df = pd.DataFrame({"rate": [5.0, 5.1, 5.05, 5.2, 5.15, 5.3, 5.25, 5.4]})
        vol = daily_volatility(df)
        assert 0.002 <= vol <= 0.1
        assert daily_volatility(None) == 0.006
        assert daily_volatility(pd.DataFrame({"rate": [1.0, 1.0]})) == 0.006
