# this is the "web_app/routes/auth_routes.py" file...
# adapted from: https://github.com/prof-rossetti/flask-sheets-template-2024

import functools

from authlib.integrations.base_client import OAuthError
from flask import Blueprint, current_app, flash, redirect, request, session, url_for

auth_routes = Blueprint("auth_routes", __name__)


def login_required(view):
    """Wrap a route with this decorator to keep logged-out users out."""
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if session.get("current_user"):
            return view(**kwargs)
        flash("Please log in first.", "warning")
        return redirect("/")
    return wrapped_view


def is_local_path(path):
    """Only redirect within this site, so a link can't use our login to send people elsewhere."""
    return path.startswith("/") and not path.startswith("//") and "\\" not in path


@auth_routes.route("/login")
def login():
    """Send the user to Google. The "next" URL param is the page to return to afterwards."""
    if not current_app.config["ACCOUNTS_ENABLED"]:
        flash("Login isn't set up on this server.", "warning")
        return redirect("/")

    next_path = request.args.get("next", "/")
    session["next"] = next_path if is_local_path(next_path) else "/"
    callback_url = url_for("auth_routes.google_callback", _external=True)
    return current_app.config["OAUTH"].google.authorize_redirect(callback_url)


@auth_routes.route("/auth/google/callback")
def google_callback():
    """Google sends the user back here after they log in."""
    next_path = session.pop("next", "/")
    try:
        token = current_app.config["OAUTH"].google.authorize_access_token()
    except OAuthError:  # for example, the user pressed cancel
        flash("Google login didn't finish. Please try again.", "warning")
        return redirect(next_path)

    user = token.get("userinfo") or {}
    if not user.get("email_verified"):
        flash("Google couldn't confirm your email address.", "warning")
        return redirect(next_path)

    # keep only what the app uses:
    session["current_user"] = {"email": user["email"], "name": user.get("name") or user["email"]}
    return redirect(next_path)


@auth_routes.route("/logout", methods=["POST"])
def logout():
    session.pop("current_user", None)
    return redirect("/")
