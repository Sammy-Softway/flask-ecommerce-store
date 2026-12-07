from flask import flash, redirect, render_template, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from app.auth import auth_bp
from app.forms import LoginForm, RegisterForm
from app.models import User, db


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("shop.index"))

    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        existing_user = db.session.scalar(db.select(User).where(User.email == email))
        if existing_user:
            flash("Email already registered.", "warning")
            return redirect(url_for("auth.login"))

        new_user = User(
            name=form.name.data.strip(),
            email=email,
            password_hash=generate_password_hash(form.password.data),
        )
        db.session.add(new_user)
        db.session.commit()

        login_user(new_user)
        flash("Welcome! Your account has been created.", "success")
        return redirect(url_for("shop.index"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("shop.index"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        user = db.session.scalar(db.select(User).where(User.email == email))
        if not user or not check_password_hash(user.password_hash, form.password.data):
            flash("Invalid email or password.", "danger")
            return redirect(url_for("auth.login"))

        login_user(user)
        flash("Logged in successfully.", "success")
        return redirect(url_for("shop.index"))

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("shop.index"))
