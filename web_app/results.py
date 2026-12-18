# this is the "web_app/results.py" file...

"""Turns the model's raw output into what the results page displays."""

import numpy as np


def format_usd(amount):
    return f"${amount:,.0f}"


def format_shortfall(amount):
    """VaR and CVaR can be negative when hedging locks in a gain."""
    return format_usd(amount) if amount > 0 else "No shortfall"


def build_metrics(summary):
    """Returns a list of (label, value, explanation) rows."""
    return [
        ("Value at today's rates", format_usd(summary["base_usd"]),
         "Your revenue converted at today's spot rates"),
        ("Median outcome", format_usd(summary["median"]),
         "Half of the simulations came in above this, half below"),
        ("Likely range", f'{format_usd(summary["p10"])} to {format_usd(summary["p90"])}',
         "The middle 80% of simulations (10th to 90th percentile)"),
        ("95% VaR", format_shortfall(summary["var95_vs_base"]),
         "Only 5% of simulations fell short of today's value by more than this"),
        ("95% CVaR", format_shortfall(summary["cvar95_vs_base"]),
         "The average shortfall across the worst 5% of simulations"),
        ("Chance of a loss", f'{summary["prob_loss_vs_base"]:.0%}',
         "How often revenue came in below today's value"),
    ]


def build_hedge_rows(sweep):
    """Returns rows for the hedging chart. Bars are sized relative to the largest VaR."""
    largest = max(var for _, var in sweep)
    return [
        {
            "share": f"{ratio:.0%}",
            "var95": format_shortfall(var),
            "width": max(0, 100 * var / largest) if largest > 0 else 0,
        }
        for ratio, var in sweep
    ]


def build_histogram(samples, base_usd, bins=40):
    """Returns bars for the chart, or None if every simulation had the same result."""
    if samples.max() - samples.min() < 1:  # fully hedged: less than $1 of variation
        return None

    counts, edges = np.histogram(samples, bins=bins)
    return [
        {
            "height": 100 * count / counts.max(),
            "count": int(count),
            "start": format_usd(start),
            "end": format_usd(end),
            "is_loss": bool((start + end) / 2 < base_usd),
        }
        for count, start, end in zip(counts, edges[:-1], edges[1:])
    ]
