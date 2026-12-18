# this is the "web_app/routes/simulation_routes.py" file...

from urllib.parse import urlencode

from flask import Blueprint, render_template, request

from app.fx_model import hedge_sweep, run_simulation
from web_app.form_inputs import ALL_INPUTS, build_params, parse_form
from web_app.results import build_hedge_rows, build_histogram, build_metrics
from web_app.routes.home_routes import render_form

simulation_routes = Blueprint("simulation_routes", __name__)


def run_from_inputs(inputs):
    """Run the model. Returns the summary as a dictionary, and the simulated USD amounts."""
    fx, cashflows, hedge = build_params(inputs)
    summary, samples = run_simulation(fx, cashflows, hedge, sims=inputs["sims"])
    return dict(zip(summary["metric"], summary["value"])), samples["usd"]


@simulation_routes.route("/simulate")
def simulate():
    """Run the model with the submitted inputs, or show the form again if any are invalid.

    The inputs travel in the URL (a GET request), so a results page can be
    refreshed, bookmarked or shared.
    """
    inputs, errors = parse_form(request.args)
    if errors:
        return render_form(request.args, errors=errors), 400

    summary, samples = run_from_inputs(inputs)
    sweep = hedge_sweep(*build_params(inputs), sims=inputs["sims"])
    query = urlencode({field.name: request.args[field.name] for field in ALL_INPUTS if field.name in request.args})

    return render_template(
        "results.html",
        inputs=inputs,
        metrics=build_metrics(summary),
        histogram=build_histogram(samples, summary["base_usd"]),
        hedge_rows=build_hedge_rows(sweep),
        query=query,
    )
