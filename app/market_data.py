# this is the "app/market_data.py" file...

"""Fetches real exchange rates and turns them into inputs for the model.

This is Steps 1 and 2 of notebooks/fx_monte_carlo_investigation.ipynb. Rates come
from the European Central Bank through the Frankfurter API (free, no key needed).
"""

import math
from datetime import timedelta
from functools import lru_cache

import numpy as np
import pandas as pd
import requests

API_URL = "https://api.frankfurter.dev/v1"


def fetch_rates(start, end):
    """Daily EURUSD and INRUSD rates (US dollars per unit of foreign currency)."""
    response = requests.get(f"{API_URL}/{start}..{end}", params={"from": "USD", "to": "EUR,INR"}, timeout=10)
    response.raise_for_status()

    raw = pd.DataFrame.from_dict(response.json()["rates"], orient="index")
    raw.index = pd.to_datetime(raw.index)
    raw = raw.sort_index()
    # the API gives foreign currency per dollar, so flip it:
    return pd.DataFrame({"EURUSD": 1 / raw["EUR"], "INRUSD": 1 / raw["INR"]})


def calibrate(rates, today):
    """Work out today's spot rates, annual volatilities and correlation from past rates."""
    month_end = rates.resample("ME").last().dropna()
    # leave out the current month until it ends, because it would count as a full month's move:
    month_end = month_end[month_end.index <= pd.Timestamp(today)]
    log_returns = np.log(month_end / month_end.shift(1)).dropna()

    return {
        "spot_eur": rates["EURUSD"].iloc[-1],
        "spot_inr": rates["INRUSD"].iloc[-1],
        "vol_eur": log_returns["EURUSD"].std() * math.sqrt(12),
        "vol_inr": log_returns["INRUSD"].std() * math.sqrt(12),
        "rho": log_returns["EURUSD"].corr(log_returns["INRUSD"]),
    }


@lru_cache(maxsize=16)
def get_market_inputs(years, today):
    """Returns (model inputs, date of the latest rate).

    Results are remembered for the day, so repeat visits don't call the API again.
    """
    rates = fetch_rates(today - timedelta(days=365 * years), today)
    return calibrate(rates, today), rates.index[-1].date()
