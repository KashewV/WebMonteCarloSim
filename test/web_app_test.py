# this is the "test/web_app_test.py" file...

from datetime import date

import pytest

from web_app.routes import home_routes
from web_app.routes.auth_routes import is_local_path


def test_home(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Run simulation" in response.data


def test_about(client):
    response = client.get("/about")
    assert response.status_code == 200
    assert b"How it works" in response.data


def test_results(client):
    response = client.get("/simulate")
    assert response.status_code == 200
    for text in [b"$515,000", b"Median outcome", b"95% VaR", b"95% CVaR", b"Chance of a loss",
                 b"Range of outcomes", b"How much would hedging help?"]:
        assert text in response.data


def test_results_when_fully_hedged(client):
    response = client.get("/simulate?hedge_eur=100&hedge_inr=100")
    assert response.status_code == 200
    assert b"No shortfall" in response.data


def test_invalid_input_keeps_the_other_entries(client):
    response = client.get("/simulate?vol_eur=abc&rev_eur=777")
    assert response.status_code == 400
    assert b"Please fix the following" in response.data
    assert b'value="777"' in response.data


def test_market_data_fills_in_rates_only(client, monkeypatch):
    market_inputs = {"spot_eur": 1.0711, "spot_inr": 0.010834, "vol_eur": 0.0736, "vol_inr": 0.0351, "rho": 0.336}
    monkeypatch.setattr(home_routes, "get_market_inputs", lambda years, today: (market_inputs, date(2026, 12, 17)))

    page = client.get("/?market=1&rev_eur=777&vol_eur=99").data
    assert b'value="1.0711"' in page
    assert b'value="7.36"' in page
    assert b'value="777"' in page
    assert b"December 17, 2026" in page


def test_market_data_unavailable(client):
    response = client.get("/?market=1&rev_eur=777")  # the internet is blocked during tests
    assert response.status_code == 200
    assert b"available right now" in response.data
    assert b'value="777"' in response.data


def test_app_works_without_google(client):
    assert b"Log in with Google" not in client.get("/").data
    assert client.get("/login").location == "/"


@pytest.mark.parametrize("path, expected", [
    ("/simulate?vol_eur=10", True),
    ("https://example.com", False),
    ("//example.com", False),
    ("/\\example.com", False),
])
def test_login_only_returns_to_this_site(path, expected):
    assert is_local_path(path) == expected
