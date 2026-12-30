from flask import Flask

from app.routes import register_routes
from app.services.data_store import load_flight_data


def create_app():
    """Application factory: registers the routes and loads the flight graph into memory."""
    app = Flask(__name__)
    register_routes(app)
    load_flight_data()
    return app
