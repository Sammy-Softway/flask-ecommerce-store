from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.auth.decorators import admin_required
from app.forms import ProductForm
from app.models import CartItem, Product, db
from app.shop import shop_bp


@shop_bp.route("/")
def index():
    products = db.session.scalars(db.select(Product)).all()
    return render_template("shop/index.html", products=products)


@shop_bp.route("/product/<int:product_id>")
def product_detail(product_id: int):
    product = db.get_or_404(Product, product_id)
    return render_template("shop/product_detail.html", product=product)


@shop_bp.route("/admin/product/new", methods=["GET", "POST"])
@login_required
@admin_required
def add_product():
    form = ProductForm()
    if form.validate_on_submit():
        name = form.name.data.strip()
        existing_product = db.session.scalar(db.select(Product).where(Product.name == name))
        if existing_product:
            flash("Product with this name already exists.", "danger")
            return redirect(url_for("shop.add_product"))

        new_product = Product(
            name=name,
            description=form.description.data.strip(),
            price_cents=round(form.price.data * 100),
            stock_quantity=form.stock_quantity.data,
            category=form.category.data.strip(),
            image_url=form.image_url.data.strip(),
        )
        db.session.add(new_product)
        db.session.commit()
        flash("Product added to catalog.", "success")
        return redirect(url_for("shop.index"))

    return render_template("shop/add_product.html", form=form, title="Add New Product")


@shop_bp.route("/admin/product/<int:product_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_product(product_id: int):
    product = db.get_or_404(Product, product_id)
    form = ProductForm(obj=product)

    if request.method == "GET":
        form.price.data = product.price_cents / 100

    if form.validate_on_submit():
        name = form.name.data.strip()
        duplicate = db.session.scalar(
            db.select(Product).where(Product.name == name, Product.id != product.id)
        )
        if duplicate:
            flash("Another product with this name already exists.", "danger")
            return redirect(url_for("shop.edit_product", product_id=product.id))

        product.name = name
        product.description = form.description.data.strip()
        product.price_cents = round(form.price.data * 100)
        product.stock_quantity = form.stock_quantity.data
        product.category = form.category.data.strip()
        product.image_url = form.image_url.data.strip()

        db.session.commit()
        flash("Product updated successfully.", "success")
        return redirect(url_for("shop.product_detail", product_id=product.id))

    return render_template("shop/add_product.html", form=form, title="Edit Product")


@shop_bp.route("/admin/product/<int:product_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_product(product_id: int):
    product = db.get_or_404(Product, product_id)
    if product.order_items:
        flash("Cannot delete a product with past orders. Set stock quantity to 0 instead.", "warning")
        return redirect(url_for("shop.product_detail", product_id=product.id))

    db.session.execute(db.delete(CartItem).where(CartItem.product_id == product.id))
    db.session.delete(product)
    db.session.commit()
    flash("Product deleted from catalog.", "info")
    return redirect(url_for("shop.index"))


@shop_bp.route("/cart")
@login_required
def cart():
    cart_items = db.session.scalars(
        db.select(CartItem).where(CartItem.user_id == current_user.id)
    ).all()
    total_cents = sum(item.product.price_cents * item.quantity for item in cart_items)
    return render_template("shop/cart.html", cart_items=cart_items, total_cents=total_cents)


@shop_bp.route("/cart/add/<int:product_id>", methods=["POST"])
@login_required
def add_to_cart(product_id: int):
    product = db.get_or_404(Product, product_id)
    if product.stock_quantity < 1:
        flash("This item is currently out of stock.", "warning")
        return redirect(url_for("shop.index"))

    cart_item = db.session.scalar(
        db.select(CartItem).where(
            CartItem.user_id == current_user.id,
            CartItem.product_id == product.id,
        )
    )
    if cart_item:
        if cart_item.quantity + 1 > product.stock_quantity:
            flash(f"Cannot add more. Only {product.stock_quantity} left in stock.", "warning")
            return redirect(request.referrer or url_for("shop.index"))
        cart_item.quantity += 1
    else:
        cart_item = CartItem(user_id=current_user.id, product_id=product.id, quantity=1)
        db.session.add(cart_item)

    db.session.commit()
    flash(f"Added {product.name} to your cart.", "success")
    return redirect(request.referrer or url_for("shop.index"))



@shop_bp.route("/cart/remove/<int:item_id>", methods=["POST"])
@login_required
def remove_from_cart(item_id: int):
    cart_item = db.get_or_404(CartItem, item_id)
    if cart_item.user_id != current_user.id:
        abort(403)

    db.session.delete(cart_item)
    db.session.commit()
    flash("Item removed from your cart.", "info")
    return redirect(url_for("shop.cart"))
