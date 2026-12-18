# this is the "test/fx_model_test.py" file...

import numpy as np
import pytest

from app.fx_model import (
    CashflowParams, FXParams, HedgeParams,
    forward_price, hedge_sweep, run_simulation, simulate_fx_paths,
)


def get_summary(fx=None, cashflows=None, hedge=None):
    summary, _ = run_simulation(fx or FXParams(), cashflows or CashflowParams(), hedge or HedgeParams())
    return dict(zip(summary["metric"], summary["value"]))


def test_base_value_uses_todays_rates():
    # 250,000 EUR x 1.10 + 20,000,000 INR x 0.012
    assert get_summary()["base_usd"] == pytest.approx(515_000)


def test_same_inputs_give_same_results():
    assert get_summary() == get_summary()


def test_paths_match_the_volatility_and_correlation_requested():
    fx = FXParams(vol_eur=0.15, vol_inr=0.12, rho=0.6)
    eur, inr = simulate_fx_paths(fx, months=12, sims=50_000, seed=1)

    eur_returns = np.log(eur[:, -1] / fx.spot_eur)
    inr_returns = np.log(inr[:, -1] / fx.spot_inr)
    assert eur_returns.std() == pytest.approx(0.15, rel=0.02)
    assert inr_returns.std() == pytest.approx(0.12, rel=0.02)
    assert np.corrcoef(eur_returns, inr_returns)[0, 1] == pytest.approx(0.6, abs=0.02)
    assert eur[:, -1].mean() == pytest.approx(fx.spot_eur, rel=0.01)  # no drift, so no change on average


def test_no_volatility_means_no_uncertainty():
    _, samples = run_simulation(FXParams(vol_eur=0, vol_inr=0), CashflowParams(), HedgeParams())
    assert samples["usd"].min() == pytest.approx(515_000)
    assert samples["usd"].max() == pytest.approx(515_000)


def test_fully_hedged_gives_one_result():
    _, samples = run_simulation(FXParams(), CashflowParams(), HedgeParams(hedge_eur=1, hedge_inr=1))
    assert samples["usd"].max() - samples["usd"].min() < 0.01


def test_worst_case_average_is_worse_than_var():
    summary = get_summary()
    assert summary["cvar95_vs_base"] > summary["var95_vs_base"] > 0


def test_forward_price_follows_interest_rates():
    assert forward_price(1.10, 0.04, 0.02, 1) == pytest.approx(1.10 * 1.04 / 1.02)
    assert forward_price(1.10, 0.03, 0.03, 1) == pytest.approx(1.10)


def test_more_hedging_means_less_risk():
    sweep = hedge_sweep(FXParams(), CashflowParams(), HedgeParams())
    ratios = [ratio for ratio, _ in sweep]
    risks = [risk for _, risk in sweep]
    assert ratios == [0, 0.25, 0.5, 0.75, 1]
    assert risks == sorted(risks, reverse=True)
    assert risks[0] == pytest.approx(get_summary()["var95_vs_base"])  # 0% hedged matches the main result


def test_impossible_correlation_is_rejected():
    with pytest.raises(ValueError):
        simulate_fx_paths(FXParams(rho=1.5), months=12, sims=10)
