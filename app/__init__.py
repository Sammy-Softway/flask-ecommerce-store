from flask import Flask
from flask_login import LoginManager
from config import Config

login_manager = LoginManager()


def create_app() -> Flask:
    """Create, configure, and return the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(Config)
    login_manager.init_app(app)

    from app.models import db
    db.init_app(app)
    with app.app_context():
        db.create_all()

    return app
