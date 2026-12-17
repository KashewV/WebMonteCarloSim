import argparse
import pandas as pd
from fx_model import FXParams, CashflowParams, HedgeParams, run_simulation

def main():
    parser = argparse.ArgumentParser(
        description="FX Monte Carlo Simulator — correlated GBM, monthly cashflows, and forward hedging."
    )

    # Revenues
    parser.add_argument("--rev-eur", type=float, default=250000, help="Annual revenue in EUR")
    parser.add_argument("--rev-inr", type=float, default=20000000, help="Annual revenue in INR")

    # Spots
    parser.add_argument("--spot-eur", type=float, default=1.10, help="EURUSD spot")
    parser.add_argument("--spot-inr", type=float, default=0.012, help="INRUSD spot")

    # Vols & drift
    parser.add_argument("--vol-eur", type=float, default=0.15, help="EURUSD annual volatility")
    parser.add_argument("--vol-inr", type=float, default=0.12, help="INRUSD annual volatility")
    parser.add_argument("--mu-eur", type=float, default=0.0, help="EURUSD annual drift (scenario)")
    parser.add_argument("--mu-inr", type=float, default=0.0, help="INRUSD annual drift (scenario)")

    # Correlation & simulation setup
    parser.add_argument("--rho", type=float, default=0.2, help="Correlation between EUR and INR returns (-0.9..0.9)")
    parser.add_argument("--months", type=int, default=12, help="Number of months to simulate")
    parser.add_argument("--sims", type=int, default=5000, help="Number of Monte Carlo paths")
    parser.add_argument("--seasonality", choices=["even", "front", "back"], default="even",
                        help="Seasonality pattern for revenue distribution")

    # Hedging
    parser.add_argument("--hedge-eur", type=float, default=0.0, help="Hedge ratio for EUR (0..1)")
    parser.add_argument("--hedge-inr", type=float, default=0.0, help="Hedge ratio for INR (0..1)")

    # Rates
    parser.add_argument("--usd-rate", type=float, default=0.04, help="USD annual interest rate")
    parser.add_argument("--eur-rate", type=float, default=0.02, help="EUR annual interest rate")
    parser.add_argument("--inr-rate", type=float, default=0.06, help="INR annual interest rate")

    # Output
    parser.add_argument("--out", type=str, default=None, help="CSV path to save per-simulation outcomes")

    args = parser.parse_args()

    # Build parameter objects
    fx = FXParams(
        spot_eur=args.spot_eur,
        spot_inr=args.spot_inr,
        vol_eur=args.vol_eur,
        vol_inr=args.vol_inr,
        mu_eur=args.mu_eur,
        mu_inr=args.mu_inr,
        rho=args.rho,
    )
    cf = CashflowParams(
        rev_eur=args.rev_eur,
        rev_inr=args.rev_inr,
        months=args.months,
        seasonality=args.seasonality,
    )
    hedge = HedgeParams(
        hedge_eur=args.hedge_eur,
        hedge_inr=args.hedge_inr,
        usd_rate=args.usd_rate,
        eur_rate=args.eur_rate,
        inr_rate=args.inr_rate,
    )

    # Run simulation
    summary, samples = run_simulation(fx, cf, hedge, sims=args.sims, seed=42)

    # Print summary
    pd.options.display.float_format = "{:,.2f}".format
    print("\n=== Summary (USD) ===")
    print(summary.to_string(index=False))

    # Save samples if requested
    if args.out:
        samples.to_csv(args.out, index=False)
        print(f"\nWrote per-simulation outcomes to {args.out}")

if __name__ == "__main__":
    main()
