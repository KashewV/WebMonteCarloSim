from __future__ import annotations
import math
from dataclasses import dataclass, replace
from typing import Tuple, Literal, Optional
import numpy as np
import pandas as pd

Seasonality = Literal["even", "front", "back", "custom"]

@dataclass
class FXParams:
    spot_eur: float = 1.10     # EURUSD today
    spot_inr: float = 0.012    # INRUSD today
    vol_eur: float = 0.15      # annualized
    vol_inr: float = 0.12      # annualized
    mu_eur: float = 0.00       # annual drift for EURUSD (scenario drift)
    mu_inr: float = 0.00       # annual drift for INRUSD (scenario drift)
    rho: float = 0.20          # correlation between monthly log-returns

@dataclass
class CashflowParams:
    rev_eur: float = 250_000.0
    rev_inr: float = 20_000_000.0
    months: int = 12
    seasonality: Seasonality = "even"  # or "front", "back", "custom"
    # If custom, provide arrays of length `months` that sum to 1.0
    weights_eur: Optional[np.ndarray] = None
    weights_inr: Optional[np.ndarray] = None

@dataclass
class HedgeParams:
    hedge_eur: float = 0.0  # 0..1
    hedge_inr: float = 0.0  # 0..1
    usd_rate: float = 0.04  # domestic (USD) annual rate
    eur_rate: float = 0.02  # foreign annual rate
    inr_rate: float = 0.06  # foreign annual rate

def _seasonal_weights(months: int, kind: Seasonality) -> np.ndarray:
    if kind == "even":
        return np.ones(months) / months
    if kind == "front":
        w = np.linspace(1.0, 0.2, months)  # front-loaded
        w /= w.sum()
        return w
    if kind == "back":
        w = np.linspace(0.2, 1.0, months)  # back-loaded
        w /= w.sum()
        return w
    raise ValueError("For custom seasonality, pass explicit weights arrays.")

def _cholesky_2x2(rho: float) -> np.ndarray:
    if not (-0.999 <= rho <= 0.999):
        raise ValueError("rho must be in [-0.999, 0.999]")
    return np.array([[1.0, 0.0],[rho, math.sqrt(1 - rho*rho)]], dtype=float)

def simulate_fx_paths(params: FXParams, months: int, sims: int, seed: Optional[int] = None) -> Tuple[np.ndarray, np.ndarray]:
    """Simulate EURUSD and INRUSD month-end spots across `sims` paths.
    Returns (eur_hist, inr_hist) arrays of shape (sims, months).
    GBM with correlation via Cholesky.
    """
    rng = np.random.default_rng(seed)
    dt = 1.0/12.0
    L = _cholesky_2x2(params.rho)

    eur = np.full((sims,), params.spot_eur, dtype=float)
    inr = np.full((sims,), params.spot_inr, dtype=float)

    eur_hist = np.zeros((sims, months), dtype=float)
    inr_hist = np.zeros((sims, months), dtype=float)

    drift_eur = (params.mu_eur - 0.5 * params.vol_eur**2) * dt
    drift_inr = (params.mu_inr - 0.5 * params.vol_inr**2) * dt
    sig_eur = params.vol_eur * math.sqrt(dt)
    sig_inr = params.vol_inr * math.sqrt(dt)

    for m in range(months):
        eps = rng.standard_normal((sims, 2))
        z = eps @ L.T  # correlated normals

        eur *= np.exp(drift_eur + sig_eur * z[:, 0])
        inr *= np.exp(drift_inr + sig_inr * z[:, 1])

        eur_hist[:, m] = eur
        inr_hist[:, m] = inr

    return eur_hist, inr_hist

def forward_price(spot: float, r_dom: float, r_for: float, t_years: float) -> float:
    return spot * (1.0 + r_dom * t_years) / (1.0 + r_for * t_years)

def forward_curves(params: FXParams, hedge: HedgeParams, months: int) -> Tuple[np.ndarray, np.ndarray]:
    F_eur = np.array([forward_price(params.spot_eur, hedge.usd_rate, hedge.eur_rate, (m+1)/12.0) for m in range(months)], dtype=float)
    F_inr = np.array([forward_price(params.spot_inr, hedge.usd_rate, hedge.inr_rate, (m+1)/12.0) for m in range(months)], dtype=float)
    return F_eur, F_inr

def monthly_usd_revenue_with_forwards(eur_hist: np.ndarray,
                                      inr_hist: np.ndarray,
                                      cf: CashflowParams,
                                      hedge: HedgeParams,
                                      F_eur: np.ndarray,
                                      F_inr: np.ndarray) -> np.ndarray:
    sims, months = eur_hist.shape
    assert months == cf.months == inr_hist.shape[1]
    assert len(F_eur) == months and len(F_inr) == months

    # Seasonality weights
    if cf.seasonality == "custom":
        if cf.weights_eur is None or cf.weights_inr is None:
            raise ValueError("Custom seasonality requires weights_eur and weights_inr")
        w_eur = np.asarray(cf.weights_eur, dtype=float); w_eur = w_eur / w_eur.sum()
        w_inr = np.asarray(cf.weights_inr, dtype=float); w_inr = w_inr / w_inr.sum()
    else:
        w_eur = _seasonal_weights(months, cf.seasonality)
        w_inr = _seasonal_weights(months, cf.seasonality)

    R_eur_m = cf.rev_eur * w_eur
    R_inr_m = cf.rev_inr * w_inr

    usd = np.zeros((sims,), dtype=float)
    for m in range(months):
        usd += R_eur_m[m] * (hedge.hedge_eur * F_eur[m] + (1.0 - hedge.hedge_eur) * eur_hist[:, m])
        usd += R_inr_m[m] * (hedge.hedge_inr * F_inr[m] + (1.0 - hedge.hedge_inr) * inr_hist[:, m])
    return usd

def base_usd(spot_eur: float, spot_inr: float, cf: CashflowParams) -> float:
    return cf.rev_eur * spot_eur + cf.rev_inr * spot_inr

def summarize(samples_usd: np.ndarray, base: float) -> pd.DataFrame:
    samples = np.sort(samples_usd.copy())
    n = len(samples)
    def q(p: float) -> float:
        pos = (n - 1) * p
        i = int(np.floor(pos))
        frac = pos - i
        return samples[i] + frac * (samples[i+1] - samples[i]) if i+1 < n else samples[i]

    p05 = q(0.05); p10 = q(0.10); med = q(0.50); p90 = q(0.90)
    var95 = base - p05
    tail = samples[samples <= p05]
    cvar95 = base - float(tail.mean()) if len(tail) > 0 else float("nan")
    prob_loss = float((samples < base).mean())

    return pd.DataFrame({
        "metric": ["base_usd", "median", "p10", "p90", "var95_vs_base", "cvar95_vs_base", "prob_loss_vs_base"],
        "value": [base, med, p10, p90, var95, cvar95, prob_loss],
    })

def hedge_sweep(fx: FXParams, cf: CashflowParams, hedge: HedgeParams, sims: int = 5000, seed: int | None = 42, ratios=(0.0, 0.25, 0.5, 0.75, 1.0)):
    """Find the 95% VaR at several hedge ratios, hedging both currencies by the same share.

    Every ratio uses the same simulated paths, so only the hedging differs.
    Returns a list of (ratio, VaR) pairs.
    """
    eur_hist, inr_hist = simulate_fx_paths(fx, months=cf.months, sims=sims, seed=seed)
    F_eur, F_inr = forward_curves(fx, hedge, cf.months)
    base = base_usd(fx.spot_eur, fx.spot_inr, cf)

    results = []
    for ratio in ratios:
        both_hedged = replace(hedge, hedge_eur=ratio, hedge_inr=ratio)
        usd = monthly_usd_revenue_with_forwards(eur_hist, inr_hist, cf, both_hedged, F_eur, F_inr)
        results.append((ratio, base - float(np.quantile(usd, 0.05))))
    return results

def run_simulation(fx: FXParams, cf: CashflowParams, hedge: HedgeParams, sims: int = 5000, seed: int | None = 42):
    eur_hist, inr_hist = simulate_fx_paths(fx, months=cf.months, sims=sims, seed=seed)
    F_eur, F_inr = forward_curves(fx, hedge, cf.months)
    usd_samples = monthly_usd_revenue_with_forwards(eur_hist, inr_hist, cf, hedge, F_eur, F_inr)
    base = base_usd(fx.spot_eur, fx.spot_inr, cf)
    summary = summarize(usd_samples, base)
    import pandas as pd
    samples_df = pd.DataFrame({ "sim_id": np.arange(len(usd_samples)), "usd": usd_samples })
    return summary, samples_df
