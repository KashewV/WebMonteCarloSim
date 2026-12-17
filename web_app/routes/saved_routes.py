# this is the "web_app/routes/saved_routes.py" file...

from urllib.parse import parse_qsl, urlencode

from flask import Blueprint, current_app, flash, redirect, render_template, request, session
from gspread.exceptions import GSpreadException
from requests.exceptions import RequestException

from app.models.saved_simulation import SavedSimulation
from web_app.form_inputs import ALL_INPUTS, default_values, parse_form
from web_app.results import format_shortfall, format_usd
from web_app.routes.auth_routes import login_required
from web_app.routes.simulation_routes import run_from_inputs

saved_routes = Blueprint("saved_routes", __name__)

STORAGE_ERRORS = (GSpreadException, RequestException)
MAX_NAME_LENGTH = 80


@saved_routes.route("/simulations")
@login_required
def index():
    """List the logged in user's saved simulations."""
    try:
        simulations = SavedSimulation.for_user(session["current_user"]["email"])
    except STORAGE_ERRORS:
        current_app.logger.exception("Could not load simulations")
        flash("Your simulations couldn't be loaded. Please try again in a minute.", "danger")
        return redirect("/")

    rows = [
        {
            "id": sim.id,
            "name": sim.name,
            "saved_on": f"{sim.created_at:%b} {sim.created_at.day}, {sim.created_at.year}",
            "median": format_usd(sim.median),
            "var95": format_shortfall(sim.var95),
            "url": f"/simulate?{sim.inputs}",
        }
        for sim in simulations
    ]
    return render_template("saved.html", simulations=rows)


@saved_routes.route("/simulations", methods=["POST"])
@login_required
def create():
    """Save a simulation. The results are recalculated here rather than trusting the browser."""
    form = dict(parse_qsl(request.form.get("inputs", "")))
    inputs, errors = parse_form(form)
    if errors:
        flash("That simulation couldn't be saved because its inputs aren't valid.", "danger")
        return redirect("/")

    # store every input, so results stay the same even if the app's defaults change later:
    all_values = {**default_values(), **form}
    query = urlencode({field.name: all_values[field.name] for field in ALL_INPUTS})
    summary, _ = run_from_inputs(inputs)

    try:
        SavedSimulation.create({
            "user_email": session["current_user"]["email"],
            "name": request.form.get("name", "").strip()[:MAX_NAME_LENGTH] or "Untitled simulation",
            "inputs": query,
            "median": round(float(summary["median"]), 2),
            "var95": round(float(summary["var95_vs_base"]), 2),
        })
    except STORAGE_ERRORS:
        current_app.logger.exception("Could not save simulation")
        flash("Your simulation couldn't be saved. Please try again in a minute.", "danger")
        return redirect(f"/simulate?{query}")

    flash("Simulation saved.", "success")
    return redirect("/simulations")


@saved_routes.route("/simulations/<int:simulation_id>/delete", methods=["POST"])
@login_required
def delete(simulation_id):
    try:
        deleted = SavedSimulation.delete(simulation_id, session["current_user"]["email"])
    except STORAGE_ERRORS:
        current_app.logger.exception("Could not delete simulation")
        flash("That simulation couldn't be deleted. Please try again in a minute.", "danger")
    else:
        flash("Simulation deleted." if deleted else "That simulation was already gone.", "success" if deleted else "warning")
    return redirect("/simulations")
