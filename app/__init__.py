from flask import Flask
from flask_login import LoginManager

from config import Config

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "info"


def create_app() -> Flask:
    """Create, configure, and return the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(Config)
    login_manager.init_app(app)

    from app.models import db, User
    from app.auth import auth_bp
    from app.shop import shop_bp

    db.init_app(app)
    with app.app_context():
        db.create_all()

    app.register_blueprint(auth_bp)
    app.register_blueprint(shop_bp)

    @login_manager.user_loader
    def load_user(user_id: str) -> User | None:
        return db.session.get(User, int(user_id))

    return app
