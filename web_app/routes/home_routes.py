# this is the "web_app/routes/home_routes.py" file...

from flask import Blueprint, render_template, request

from web_app.form_inputs import SECTIONS, default_values

home_routes = Blueprint("home_routes", __name__)


@home_routes.route("/")
def index():
    """Show the input form. Values in the URL (from "Change inputs") replace the defaults."""
    values = {**default_values(), **request.args.to_dict()}
    return render_template("form.html", sections=SECTIONS, values=values, errors=[])


@home_routes.route("/about")
def about():
    return render_template("about.html")
