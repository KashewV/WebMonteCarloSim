# this is the "web_app/form_inputs.py" file...

"""Defines the form's inputs in one place.

The same definitions draw the HTML form, set its default values, and check what
the user submits, so adding an input only means adding one line here.
"""

from dataclasses import dataclass, fields
from typing import Optional

from app.fx_model import CashflowParams, FXParams, HedgeParams


@dataclass
class NumberInput:
    name: str               # matches the parameter name in app/fx_model.py
    label: str
    min: float
    max: float
    step: str = "any"       # "any" lets the browser accept any decimal
    percent: bool = False   # shown as 15 (%), but passed to the model as 0.15
    help: Optional[str] = None


@dataclass
class SelectInput:
    name: str
    label: str
    options: dict           # {submitted value: text shown to the user}
    default: Optional[str] = None
    help: Optional[str] = None


def currency_inputs(code, pair, min_spot, max_spot):
    """The same five inputs are needed for every currency."""
    key = code.lower()
    return [
        NumberInput(f"rev_{key}", f"Revenue over the period ({code})", 0, 1e12),
        NumberInput(f"spot_{key}", f"{pair} rate today", min_spot, max_spot, help=f"US dollars per 1 {code}"),
        NumberInput(f"vol_{key}", "Volatility (annual)", 0, 100, percent=True, help="How much the rate tends to move in a year"),
        NumberInput(f"mu_{key}", "Expected drift (annual)", -100, 100, percent=True, help="Leave at 0 for no view on direction"),
        NumberInput(f"hedge_{key}", "Share hedged", 0, 100, percent=True, help="Share of revenue locked in with forward contracts"),
    ]


SECTIONS = [
    ("Euro", currency_inputs("EUR", "EURUSD", 0.0001, 100)),
    ("Indian rupee", currency_inputs("INR", "INRUSD", 0.000001, 100)),
    ("Simulation", [
        SelectInput("months", "Time period", {"6": "6 months", "12": "12 months", "18": "18 months", "24": "24 months"}),
        SelectInput("seasonality", "When revenue arrives", {"even": "Evenly", "front": "More at the start", "back": "More at the end"}),
        SelectInput("sims", "Number of simulations", {"1000": "1,000", "2000": "2,000", "5000": "5,000", "10000": "10,000"}, default="5000"),
        NumberInput("rho", "EUR and INR correlation", -0.9, 0.9, help="From -0.9 to 0.9. Positive means they tend to move together"),
    ]),
    ("Interest rates", [
        NumberInput("usd_rate", "US dollar (annual)", 0, 100, percent=True, help="Interest rates set the forward contract prices"),
        NumberInput("eur_rate", "Euro (annual)", 0, 100, percent=True),
        NumberInput("inr_rate", "Indian rupee (annual)", 0, 100, percent=True),
    ]),
]

ALL_INPUTS = [field for _, section_inputs in SECTIONS for field in section_inputs]


LOOKBACK_YEARS = [1, 3, 5]
DEFAULT_LOOKBACK = 5


def default_values():
    """Form defaults, read from the model's own defaults so they can't drift apart."""
    model_defaults = {**vars(FXParams()), **vars(CashflowParams()), **vars(HedgeParams())}
    values = {}
    for field in ALL_INPUTS:
        value = getattr(field, "default", None) or model_defaults[field.name]
        if getattr(field, "percent", False):
            value = value * 100
        values[field.name] = f"{value:.10g}" if isinstance(value, float) else str(value)
    return values


def market_values(market_inputs):
    """Round calibrated inputs and convert them to the text the form shows."""
    values = {}
    for field in ALL_INPUTS:
        if field.name in market_inputs:
            value = float(market_inputs[field.name]) * (100 if field.percent else 1)
            value = min(max(value, field.min), field.max)
            values[field.name] = f"{value:.5g}" if field.name.startswith("spot_") else f"{value:.2f}"
    return values


def parse_form(form):
    """Check submitted text and convert it for the model.

    Returns (inputs, errors). An input that is missing uses its default value.
    """
    submitted = {**default_values(), **form}
    inputs, errors = {}, []

    for field in ALL_INPUTS:
        text = submitted[field.name].strip()

        if isinstance(field, SelectInput):
            if text not in field.options:
                errors.append(f"{field.label} - choose one of the listed options.")
                continue
            inputs[field.name] = int(text) if text.isdigit() else text
            continue

        try:
            number = float(text)
        except ValueError:
            errors.append(f"{describe(field)} - enter a number.")
            continue
        if not field.min <= number <= field.max:  # also rejects "nan" and "inf"
            errors.append(f"{describe(field)} - must be between {field.min:,.15g} and {field.max:,.15g}.")
            continue
        inputs[field.name] = number / 100 if field.percent else number

    if not errors and inputs["rev_eur"] + inputs["rev_inr"] == 0:
        errors.append("Enter revenue in at least one currency.")

    return inputs, errors


def describe(field):
    """Name an input with its section, because labels like "Volatility" appear twice."""
    for title, section_inputs in SECTIONS:
        if field in section_inputs:
            return f"{title}: {field.label}"


def build_params(inputs):
    """Sort the inputs into the three parameter objects the model expects."""
    def build(params_class):
        names = {f.name for f in fields(params_class)}
        return params_class(**{name: value for name, value in inputs.items() if name in names})

    return build(FXParams), build(CashflowParams), build(HedgeParams)
