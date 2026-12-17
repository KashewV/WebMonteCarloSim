# this is the "web_app/__init__.py" file...

import os
import secrets

from authlib.integrations.flask_client import OAuth
from dotenv import load_dotenv
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from app.db import STORAGE_READY
from web_app.routes.auth_routes import auth_routes
from web_app.routes.home_routes import home_routes
from web_app.routes.saved_routes import saved_routes
from web_app.routes.simulation_routes import simulation_routes

load_dotenv()


def create_app():
    """Build the Flask app. Render starts it with: gunicorn "web_app:create_app()" """
    app = Flask(__name__)

    # signs the session cookie. Without one set, a random key means users are logged out on restart:
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY") or secrets.token_hex()
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"  # other sites can't submit forms as our users
    app.config["SESSION_COOKIE_SECURE"] = bool(os.getenv("RENDER"))  # HTTPS only, when on Render

    # Render handles HTTPS in front of the app. This keeps the Google callback URL as https://
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1)

    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    app.config["ACCOUNTS_ENABLED"] = bool(client_id and client_secret) and STORAGE_READY

    oauth = OAuth(app)
    oauth.register(
        name="google",
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
        client_id=client_id,
        client_secret=client_secret,
    )
    app.config["OAUTH"] = oauth

    app.register_blueprint(home_routes)
    app.register_blueprint(simulation_routes)
    app.register_blueprint(auth_routes)
    app.register_blueprint(saved_routes)
    return app
