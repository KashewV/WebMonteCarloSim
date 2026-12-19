# this is the "test/market_data_test.py" file...

#Code Adapted from: "https://claude.ai/share/eb7fc835-9ea8-4213-aae2-7b904c36e5e4" To help with the integration.

import math
from datetime import date

import numpy as np
import pandas as pd
import pytest
import requests

from app.market_data import calibrate, fetch_rates


class FakeResponse:
    """Rates in the same format as the Frankfurter API."""

    def raise_for_status(self):
        pass

    def json(self):
        return {"base": "USD", "rates": {
            "2026-12-17": {"EUR": 0.8, "INR": 100},  # out of order on purpose
            "2026-12-16": {"EUR": 0.5, "INR": 80},
        }}


def test_fetch_rates_converts_to_dollars_per_unit(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: FakeResponse())
    rates = fetch_rates(date(2026, 12, 16), date(2026, 12, 17))

    assert rates["EURUSD"].tolist() == [2.0, 1.25]  # oldest first
    assert rates["INRUSD"].tolist() == [0.0125, 0.01]


def month_end_rates(eur, inr):
    dates = pd.date_range("2026-01-31", periods=len(eur), freq="ME")
    return pd.DataFrame({"EURUSD": eur, "INRUSD": inr}, index=dates)


def test_calibrate_volatility_and_correlation():
    # each month moves up or down by 1%, and the rupee always moves the opposite way:
    moves = np.array([0, 0.01, -0.01, 0.01, -0.01])
    rates = month_end_rates(eur=np.exp(moves.cumsum()), inr=np.exp(-moves.cumsum()))
    result = calibrate(rates, today=date(2026, 12, 31))

    assert result["vol_eur"] == pytest.approx(moves[1:].std(ddof=1) * math.sqrt(12))
    assert result["rho"] == pytest.approx(-1)
    assert result["spot_eur"] == rates["EURUSD"].iloc[-1]


def test_calibrate_leaves_out_the_unfinished_month():
    finished = month_end_rates(eur=[1.00, 1.02, 1.01, 1.03], inr=[0.010, 0.011, 0.010, 0.012])
    today = pd.DataFrame({"EURUSD": [2.0], "INRUSD": [0.05]}, index=[pd.Timestamp("2026-05-10")])

    before = calibrate(finished, today=date(2026, 4, 30))
    during = calibrate(pd.concat([finished, today]), today=date(2026, 5, 10))
    assert during["vol_eur"] == before["vol_eur"]
    assert during["spot_eur"] == 2.0  # today's rate is still used as the starting point
