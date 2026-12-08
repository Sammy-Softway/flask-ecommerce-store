from flask import current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
import stripe

from app.checkout import checkout_bp
from app.models import CartItem, Order, OrderItem, db


@checkout_bp.route("/create-session", methods=["POST"])
@login_required
def create_session():
    cart_items = db.session.scalars(db.select(CartItem).where(CartItem.user_id == current_user.id)).all()
    if not cart_items:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("shop.cart"))

    for item in cart_items:
        if item.quantity > item.product.stock_quantity:
            flash(f"Only {item.product.stock_quantity} left in stock for {item.product.name}.", "warning")
            return redirect(url_for("shop.cart"))

    total_cents = sum(item.product.price_cents * item.quantity for item in cart_items)
    order = Order(
        user_id=current_user.id,
        total_amount_cents=total_cents,
        status="pending",
    )
    db.session.add(order)
    db.session.flush()

    line_items = []
    for item in cart_items:
        order_item = OrderItem(
            order_id=order.id,
            product_id=item.product.id,
            quantity=item.quantity,
            unit_price_cents=item.product.price_cents,
        )
        db.session.add(order_item)
        line_items.append(
            {
                "price_data": {
                    "currency": "usd",
                    "unit_amount": item.product.price_cents,
                    "product_data": {"name": item.product.name},
                },
                "quantity": item.quantity,
            }
        )

    client = stripe.StripeClient(current_app.config["STRIPE_SECRET_KEY"])
    try:
        checkout_session = client.v1.checkout.sessions.create(
            params={
                "mode": "payment",
                "line_items": line_items,
                "success_url": url_for("checkout.success", _external=True) + "?session_id={CHECKOUT_SESSION_ID}",
                "cancel_url": url_for("checkout.cancel", _external=True),
            }
        )
    except stripe.StripeError:
        db.session.rollback()
        flash("Payment gateway error. Please try again.", "danger")
        return redirect(url_for("shop.cart"))

    order.stripe_session_id = checkout_session.id
    db.session.commit()
    return redirect(checkout_session.url, code=303)


@checkout_bp.route("/success")
@login_required
def success():
    session_id = request.args.get("session_id")
    if not session_id:
        flash("Missing payment session.", "warning")
        return redirect(url_for("shop.index"))

    order = db.session.scalar(
        db.select(Order).where(
            Order.stripe_session_id == session_id,
            Order.user_id == current_user.id,
        )
    )
    if not order:
        flash("Order not found.", "danger")
        return redirect(url_for("shop.index"))

    client = stripe.StripeClient(current_app.config["STRIPE_SECRET_KEY"])
    try:
        checkout_session = client.v1.checkout.sessions.retrieve(session_id)
    except stripe.StripeError:
        flash("Could not verify payment status with Stripe.", "danger")
        return redirect(url_for("shop.index"))

    if checkout_session.payment_status != "paid":
        flash("Payment has not been completed.", "warning")
        return redirect(url_for("shop.cart"))

    # Idempotency guard: only deduct stock and clear cart once even if the user refreshes /success
    if order.status != "paid":
        order.status = "paid"
        for order_item in order.items:
            order_item.product.stock_quantity = max(
                0, order_item.product.stock_quantity - order_item.quantity
            )
        db.session.execute(db.delete(CartItem).where(CartItem.user_id == current_user.id))
        db.session.commit()

    return render_template("checkout/success.html", order=order)


@checkout_bp.route("/cancel")
@login_required
def cancel():
    flash("Checkout was canceled. Your cart items are still saved.", "info")
    return render_template("checkout/cancel.html")


@checkout_bp.route("/orders")
@login_required
def orders():
    user_orders = db.session.scalars(
        db.select(Order)
        .where(Order.user_id == current_user.id, Order.status == "paid")
        .order_by(Order.created_at.desc())
    ).all()
    return render_template("checkout/orders.html", orders=user_orders)
