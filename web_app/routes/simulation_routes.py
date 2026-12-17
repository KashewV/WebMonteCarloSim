# this is the "web_app/routes/simulation_routes.py" file...

from flask import Blueprint, render_template, request

from app.fx_model import run_simulation
from web_app.form_inputs import ALL_INPUTS, SECTIONS, build_params, parse_form
from web_app.results import build_histogram, build_metrics

simulation_routes = Blueprint("simulation_routes", __name__)


@simulation_routes.route("/simulate")
def simulate():
    """Run the model with the submitted inputs, or show the form again if any are invalid.

    The inputs travel in the URL (a GET request), so a results page can be
    refreshed, bookmarked or shared.
    """
    inputs, errors = parse_form(request.args)
    if errors:
        return render_template("form.html", sections=SECTIONS, values=request.args, errors=errors), 400

    fx, cashflows, hedge = build_params(inputs)
    summary, samples = run_simulation(fx, cashflows, hedge, sims=inputs["sims"])
    summary = dict(zip(summary["metric"], summary["value"]))

    return render_template(
        "results.html",
        inputs=inputs,
        metrics=build_metrics(summary),
        histogram=build_histogram(samples["usd"], summary["base_usd"]),
        base_usd=summary["base_usd"],
        form_values={f.name: request.args[f.name] for f in ALL_INPUTS if f.name in request.args},
    )
