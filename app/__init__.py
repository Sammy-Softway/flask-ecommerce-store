from flask import Flask, render_template
from flask_login import LoginManager, current_user
from flask_wtf.csrf import CSRFProtect
import click

from config import Config

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "info"

csrf = CSRFProtect()


def create_app() -> Flask:
    """Create, configure, and return the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(Config)
    login_manager.init_app(app)

    from app.models import db, User, Product
    from app.auth import auth_bp
    from app.shop import shop_bp
    from app.checkout import checkout_bp

    db.init_app(app)
    with app.app_context():
        db.create_all()

    app.register_blueprint(auth_bp)
    app.register_blueprint(shop_bp)
    app.register_blueprint(checkout_bp)

    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id: str) -> User | None:
        return db.session.get(User, int(user_id))

    @app.context_processor
    def inject_cart_count() -> dict[str, int]:
        if current_user.is_authenticated:
            count = sum(item.quantity for item in current_user.cart_items)
            return {"cart_count": count}
        return {"cart_count": 0}

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_server_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500


    @app.cli.command("make-admin")
    @click.argument("email")
    def make_admin(email: str) -> None:
        """Promote an existing user to admin by email."""
        user = db.session.scalar(db.select(User).where(User.email == email.lower().strip()))
        if not user:
            click.echo(f"User with email '{email}' not found.")
            return
        user.is_admin = True
        db.session.commit()
        click.echo(f"Success: {user.email} is now an admin.")

    @app.cli.command("seed-products")
    def seed_products() -> None:
        """Populate the catalog with sample developer desk setup gear."""
        sample_products = [
            {
                "name": "Keychron Q1 Pro Mechanical Keyboard",
                "category": "Keyboards",
                "price_cents": 19900,
                "stock_quantity": 15,
                "image_url": "https://images.unsplash.com/photo-1616836417940-8898b8ef794d?w=600&auto=format&fit=crop&q=60&ixlib=rb-4.1.0&ixid=NHwxMjA3fDA%3D",
                "description": "75% wireless custom mechanical keyboard with CNC aluminum body, hot-swappable tactile switches, and QMK/VIA programmability.",
            },
            {
                "name": "BenQ ScreenBar Halo Monitor Light",
                "category": "Lighting",
                "price_cents": 17900,
                "stock_quantity": 10,
                "image_url": "https://images.unsplash.com/photo-1781157075034-2f767f00c869?w=600&auto=format&fit=crop&q=60&ixlib=rb-4.1.0&ixid=NHwxMjA3fDA%3D",
                "description": "Asymmetric optical desk lamp with wireless controller and rear bias lighting to eliminate screen glare during late-night coding.",
            },
            {
                "name": "Ergonomic Vertical Wireless Mouse",
                "category": "Peripherals",
                "price_cents": 7999,
                "stock_quantity": 25,
                "image_url": "https://images.unsplash.com/photo-1543729318-4fb8e144c28b?w=600&auto=format&fit=crop&q=60&ixlib=rb-4.1.0&ixid=NHwxMjA3fDA%3D",
                "description": "57-degree vertical grip ergonomic mouse designed to reduce wrist strain, featuring multi-device Bluetooth and USB-C fast charging.",
            },
            {
                "name": "Minimalist Merino Wool Desk Mat",
                "category": "Desk Mats",
                "price_cents": 4500,
                "stock_quantity": 30,
                "image_url": "https://images.unsplash.com/photo-1723233387132-ea5071192ac0?w=600&auto=format&fit=crop&q=60&ixlib=rb-4.1.0&ixid=NHwxMjA3fDA%3D",
                "description": "900x400mm charcoal wool felt desk pad with anti-slip natural rubber base to organize your keyboard, mouse, and notebook.",
            },
            {
                "name": "Aluminum Laptop & Monitor Riser Stand",
                "category": "Stands",
                "price_cents": 6450,
                "stock_quantity": 12,
                "image_url": "https://images.unsplash.com/flagged/photo-1576697010739-6373b63f3204?w=600&auto=format&fit=crop&q=60&ixlib=rb-4.1.0&ixid=NHwxMjA3fDA%3D",
                "description": "Anodized space-gray aluminum stand that elevates monitors to eye level with under-stand storage for docks and external SSDs.",
            },
            {
                "name": "Braided USB-C Coiled Aviator Cable",
                "category": "Accessories",
                "price_cents": 3200,
                "stock_quantity": 20,
                "image_url": "https://images.unsplash.com/photo-1680614781360-253b4a16823b?w=600&auto=format&fit=crop&q=60&ixlib=rb-4.1.0&ixid=NHwxMjA3fDA%3D",
                "description": "Double-sleeved paracord coiled mechanical keyboard cable with detachable 5-pin metal aviator connector.",
            },
        ]

        added = 0
        for item in sample_products:
            exists = db.session.scalar(db.select(Product).where(Product.name == item["name"]))
            if not exists:
                db.session.add(Product(**item))
                added += 1

        db.session.commit()
        click.echo(f"Seeded {added} new products.")


    return app
