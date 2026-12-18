# this is the "web_app/routes/home_routes.py" file...

from datetime import date

from flask import Blueprint, current_app, render_template, request
from requests.exceptions import RequestException

from app.market_data import get_market_inputs
from web_app.form_inputs import DEFAULT_LOOKBACK, LOOKBACK_YEARS, SECTIONS, default_values, market_values

home_routes = Blueprint("home_routes", __name__)


def render_form(values, errors=(), market_date=None):
    """Show the input form. Any input missing from the values gets its default."""
    return render_template(
        "form.html",
        sections=SECTIONS,
        values={**default_values(), **values},
        errors=errors,
        market_date=market_date,
        lookback_years=LOOKBACK_YEARS,
        years=chosen_lookback(),
    )


def chosen_lookback():
    years = request.args.get("years", type=int)
    return years if years in LOOKBACK_YEARS else DEFAULT_LOOKBACK


@home_routes.route("/")
def index():
    """Show the input form, keeping any values in the URL.

    The "Fill in market data" button adds market=1, which replaces the rates,
    volatilities and correlation with real ones.
    """
    values = request.args.to_dict()
    if "market" not in request.args:
        return render_form(values)

    try:
        market_inputs, latest = get_market_inputs(chosen_lookback(), date.today())
    except (RequestException, KeyError, ValueError):
        current_app.logger.exception("Could not get market data")
        return render_form(values, errors=["Market data isn't available right now. Your own numbers are unchanged."])

    return render_form(
        {**values, **market_values(market_inputs)},
        market_date=f"{latest:%B} {latest.day}, {latest.year}",
    )


@home_routes.route("/about")
def about():
    return render_template("about.html")
