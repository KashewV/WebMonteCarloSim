# this is the "test/form_inputs_test.py" file...

import pytest

from web_app.form_inputs import build_params, market_values, parse_form


def test_defaults_are_valid():
    inputs, errors = parse_form({})
    assert errors == []
    assert inputs["rev_eur"] == 250_000
    assert inputs["sims"] == 5000


def test_percentages_become_decimals():
    inputs, _ = parse_form({"vol_eur": "7.5", "hedge_inr": "50"})
    assert inputs["vol_eur"] == pytest.approx(0.075)
    assert inputs["hedge_inr"] == pytest.approx(0.5)


@pytest.mark.parametrize("name, value", [
    ("vol_eur", "abc"),
    ("vol_eur", ""),
    ("vol_eur", "nan"),
    ("rev_eur", "inf"),
    ("rev_eur", "-1"),
    ("hedge_eur", "101"),
    ("rho", "2"),
    ("months", "7"),
    ("sims", "99999999"),
])
def test_invalid_inputs_are_rejected(name, value):
    _, errors = parse_form({name: value})
    assert len(errors) == 1


def test_errors_name_the_section():
    _, errors = parse_form({"vol_eur": "abc", "vol_inr": "abc"})
    assert errors[0].startswith("Euro")
    assert errors[1].startswith("Indian rupee")


def test_revenue_is_required():
    _, errors = parse_form({"rev_eur": "0", "rev_inr": "0"})
    assert errors == ["Enter revenue in at least one currency."]


def test_inputs_reach_the_model():
    inputs, _ = parse_form({"vol_eur": "10", "months": "24", "hedge_eur": "25"})
    fx, cashflows, hedge = build_params(inputs)
    assert fx.vol_eur == pytest.approx(0.10)
    assert cashflows.months == 24
    assert hedge.hedge_eur == pytest.approx(0.25)


def test_market_values_are_rounded_for_the_form():
    values = market_values({"spot_inr": 0.010834237, "vol_eur": 0.073629, "rho": 0.33595})
    assert values == {"spot_inr": "0.010834", "vol_eur": "7.36", "rho": "0.34"}
