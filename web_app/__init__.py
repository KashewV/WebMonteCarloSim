# this is the "web_app/__init__.py" file...

from flask import Flask

from web_app.routes.home_routes import home_routes
from web_app.routes.simulation_routes import simulation_routes


def create_app():
    """Build the Flask app. Render starts it with: gunicorn "web_app:create_app()" """
    app = Flask(__name__)
    app.register_blueprint(home_routes)
    app.register_blueprint(simulation_routes)
    return app
