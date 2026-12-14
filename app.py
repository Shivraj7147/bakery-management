"""Online Bakery Management System - Flask application.

Sections
    1. Setup & helpers
    2. Authentication (register / login / logout)
    3. Customer storefront (home, products, product detail, reviews)
    4. Shopping cart & checkout
    5. Customer orders
    6. Admin panel (dashboard, products, categories, orders, inventory, customers)
"""
from datetime import date, timedelta
from decimal import Decimal
from functools import wraps

from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, abort)
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from db import query_all, query_one, execute, get_connection

app = Flask(__name__)
app.config.from_object(Config)

ORDER_STATUSES = ["Pending", "Confirmed", "Baking", "Out for Delivery",
                  "Delivered", "Cancelled"]


# ---------------------------------------------------------------------------
# 1. SETUP & HELPERS
# ---------------------------------------------------------------------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("role") != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def get_cart():
    """Cart is stored in the session as {product_id(str): quantity(int)}."""
    return session.setdefault("cart", {})


def cart_details():
    """Return (items, subtotal) with product rows joined to quantities."""
    cart = get_cart()
    items, subtotal = [], Decimal("0")
    for pid, qty in cart.items():
        p = query_one("SELECT * FROM products WHERE product_id=%s AND is_available=1",
                      (int(pid),))
        if not p:
            continue
        line_total = p["price"] * qty
        subtotal += line_total
        items.append({"product": p, "qty": qty, "line_total": line_total})
    return items, subtotal


def delivery_charge(subtotal):
    if subtotal == 0 or subtotal >= Decimal(str(Config.FREE_DELIVERY_ABOVE)):
        return Decimal("0")
    return Decimal(str(Config.DELIVERY_CHARGE))


@app.context_processor
def inject_globals():
    cart_count = sum(get_cart().values()) if "user_id" in session or "cart" in session else 0
    return {"cart_count": cart_count, "today": date.today()}


@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403,
                           message="You do not have permission to view this page."), 403


@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404,
                           message="The page you are looking for does not exist."), 404


# ---------------------------------------------------------------------------
# 2. AUTHENTICATION
# ---------------------------------------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["full_name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not name or not email or len(password) < 6:
            flash("Name, email and a password of at least 6 characters are required.", "danger")
        elif query_one("SELECT user_id FROM users WHERE email=%s", (email,)):
            flash("An account with this email already exists.", "danger")
        else:
            execute("INSERT INTO users (full_name,email,password_hash,phone,address) "
                    "VALUES (%s,%s,%s,%s,%s)",
                    (name, email, generate_password_hash(password), phone, address))
            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        user = query_one("SELECT * FROM users WHERE email=%s", (email,))
        if user and check_password_hash(user["password_hash"], request.form["password"]):
            cart = session.get("cart", {})
            session.clear()
            session["cart"] = cart
            session["user_id"] = user["user_id"]
            session["name"] = user["full_name"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['full_name']}!", "success")
            nxt = request.args.get("next")
            if nxt and nxt.startswith("/") and not nxt.startswith("//"):
                return redirect(nxt)
            return redirect(url_for("admin_dashboard" if user["role"] == "admin" else "home"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))


# ---------------------------------------------------------------------------
# 3. STOREFRONT
# ---------------------------------------------------------------------------
@app.route("/")
def home():
    featured = query_all(
        "SELECT p.*, c.name AS category FROM products p "
        "JOIN categories c ON c.category_id=p.category_id "
        "WHERE p.is_available=1 ORDER BY p.created_at DESC, p.product_id DESC LIMIT 6")
    categories = query_all("SELECT * FROM categories ORDER BY name")
    return render_template("home.html", featured=featured, categories=categories)


@app.route("/products")
def products():
    cat = request.args.get("category", type=int)
    q = request.args.get("q", "").strip()
    sql = ("SELECT p.*, c.name AS category, "
           "(SELECT ROUND(AVG(rating),1) FROM reviews r WHERE r.product_id=p.product_id) AS avg_rating "
           "FROM products p JOIN categories c ON c.category_id=p.category_id "
           "WHERE p.is_available=1")
    params = []
    if cat:
        sql += " AND p.category_id=%s"
        params.append(cat)
    if q:
        sql += " AND (p.name LIKE %s OR p.description LIKE %s)"
        params += [f"%{q}%", f"%{q}%"]
    sql += " ORDER BY p.name"
    items = query_all(sql, params)
    categories = query_all("SELECT * FROM categories ORDER BY name")
    return render_template("products.html", items=items, categories=categories,
                           selected=cat, q=q)


@app.route("/product/<int:product_id>")
def product_detail(product_id):
    p = query_one("SELECT p.*, c.name AS category FROM products p "
                  "JOIN categories c ON c.category_id=p.category_id "
                  "WHERE p.product_id=%s", (product_id,))
    if not p:
        abort(404)
    reviews = query_all("SELECT r.*, u.full_name FROM reviews r "
                        "JOIN users u ON u.user_id=r.user_id "
                        "WHERE r.product_id=%s ORDER BY r.created_at DESC", (product_id,))
    avg = round(sum(r["rating"] for r in reviews) / len(reviews), 1) if reviews else None

    can_review = False
    if "user_id" in session:
        bought = query_one(
            "SELECT 1 FROM order_items oi JOIN orders o ON o.order_id=oi.order_id "
            "WHERE o.user_id=%s AND oi.product_id=%s AND o.status='Delivered' LIMIT 1",
            (session["user_id"], product_id))
        can_review = bool(bought)
    return render_template("product_detail.html", p=p, reviews=reviews,
                           avg=avg, can_review=can_review)


@app.route("/product/<int:product_id>/review", methods=["POST"])
@login_required
def add_review(product_id):
    bought = query_one(
        "SELECT 1 FROM order_items oi JOIN orders o ON o.order_id=oi.order_id "
        "WHERE o.user_id=%s AND oi.product_id=%s AND o.status='Delivered' LIMIT 1",
        (session["user_id"], product_id))
    if not bought:
        flash("You can review only products you have received.", "warning")
        return redirect(url_for("product_detail", product_id=product_id))
    rating = request.form.get("rating", type=int)
    if rating is None or not 1 <= rating <= 5:
        flash("Please choose a rating between 1 and 5.", "danger")
    else:
        execute("INSERT INTO reviews (product_id,user_id,rating,comment) VALUES (%s,%s,%s,%s) "
                "ON DUPLICATE KEY UPDATE rating=VALUES(rating), comment=VALUES(comment)",
                (product_id, session["user_id"], rating,
                 request.form.get("comment", "").strip()[:500]))
        flash("Thanks for your review!", "success")
    return redirect(url_for("product_detail", product_id=product_id))


# ---------------------------------------------------------------------------
# 4. CART & CHECKOUT
# ---------------------------------------------------------------------------
@app.route("/cart")
def cart():
    items, subtotal = cart_details()
    fee = delivery_charge(subtotal)
    return render_template("cart.html", items=items, subtotal=subtotal,
                           fee=fee, total=subtotal + fee,
                           free_above=Config.FREE_DELIVERY_ABOVE)


@app.route("/cart/add/<int:product_id>", methods=["POST"])
def cart_add(product_id):
    p = query_one("SELECT * FROM products WHERE product_id=%s AND is_available=1", (product_id,))
    if not p:
        abort(404)
    qty = max(1, request.form.get("qty", 1, type=int))
    c = get_cart()
    new_qty = c.get(str(product_id), 0) + qty
    if new_qty > p["stock_qty"]:
        flash(f"Only {p['stock_qty']} of {p['name']} in stock.", "warning")
        new_qty = p["stock_qty"]
    if new_qty > 0:
        c[str(product_id)] = new_qty
        flash(f"{p['name']} added to cart.", "success")
    session.modified = True
    return redirect(request.referrer or url_for("products"))


@app.route("/cart/update/<int:product_id>", methods=["POST"])
def cart_update(product_id):
    qty = request.form.get("qty", 0, type=int)
    c = get_cart()
    if qty <= 0:
        c.pop(str(product_id), None)
    else:
        p = query_one("SELECT stock_qty FROM products WHERE product_id=%s", (product_id,))
        c[str(product_id)] = min(qty, p["stock_qty"]) if p else qty
    session.modified = True
    return redirect(url_for("cart"))


@app.route("/cart/remove/<int:product_id>", methods=["POST"])
def cart_remove(product_id):
    get_cart().pop(str(product_id), None)
    session.modified = True
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    items, subtotal = cart_details()
    if not items:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("products"))
    fee = delivery_charge(subtotal)
    total = subtotal + fee
    user = query_one("SELECT * FROM users WHERE user_id=%s", (session["user_id"],))
    min_date = date.today() + timedelta(days=1)

    if request.method == "POST":
        address = request.form["address"].strip()
        method = request.form["payment_method"]
        notes = request.form.get("notes", "").strip()[:255]
        try:
            delivery_date = date.fromisoformat(request.form["delivery_date"])
        except ValueError:
            delivery_date = None

        if not address:
            flash("Delivery address is required.", "danger")
        elif method not in ("Cash on Delivery", "UPI", "Card"):
            flash("Choose a valid payment method.", "danger")
        elif not delivery_date or delivery_date < min_date:
            flash("Choose a delivery date from tomorrow onwards.", "danger")
        else:
            conn = get_connection()
            try:
                conn.start_transaction()
                cur = conn.cursor(dictionary=True)

                # Lock rows and re-check stock inside the transaction
                for it in items:
                    cur.execute("SELECT stock_qty FROM products "
                                "WHERE product_id=%s FOR UPDATE",
                                (it["product"]["product_id"],))
                    row = cur.fetchone()
                    if row["stock_qty"] < it["qty"]:
                        raise ValueError(f"Not enough stock for {it['product']['name']}.")

                cur.execute("INSERT INTO orders (user_id,delivery_address,delivery_date,"
                            "total_amount,notes) VALUES (%s,%s,%s,%s,%s)",
                            (session["user_id"], address, delivery_date, total, notes))
                order_id = cur.lastrowid

                for it in items:
                    cur.execute("INSERT INTO order_items (order_id,product_id,quantity,unit_price) "
                                "VALUES (%s,%s,%s,%s)",
                                (order_id, it["product"]["product_id"], it["qty"],
                                 it["product"]["price"]))
                    cur.execute("UPDATE products SET stock_qty=stock_qty-%s WHERE product_id=%s",
                                (it["qty"], it["product"]["product_id"]))

                paid = "Paid" if method in ("UPI", "Card") else "Pending"
                cur.execute("INSERT INTO payments (order_id,method,amount,status,paid_at) "
                            "VALUES (%s,%s,%s,%s,IF(%s='Paid',NOW(),NULL))",
                            (order_id, method, total, paid, paid))
                conn.commit()
            except Exception as exc:  # roll back everything on any failure
                conn.rollback()
                flash(str(exc) if isinstance(exc, ValueError)
                      else "Could not place the order. Please try again.", "danger")
                return redirect(url_for("cart"))
            finally:
                conn.close()

            session["cart"] = {}
            flash("Order placed successfully!", "success")
            return redirect(url_for("order_detail", order_id=order_id))

    return render_template("checkout.html", items=items, subtotal=subtotal,
                           fee=fee, total=total, user=user,
                           min_date=min_date.isoformat())


# ---------------------------------------------------------------------------
# 5. CUSTOMER ORDERS
# ---------------------------------------------------------------------------
@app.route("/orders")
@login_required
def my_orders():
    orders = query_all("SELECT o.*, p.method, p.status AS pay_status FROM orders o "
                       "LEFT JOIN payments p ON p.order_id=o.order_id "
                       "WHERE o.user_id=%s ORDER BY o.order_date DESC", (session["user_id"],))
    return render_template("orders.html", orders=orders)


def _load_order(order_id):
    order = query_one("SELECT o.*, u.full_name, u.email, u.phone, "
                      "p.method, p.status AS pay_status FROM orders o "
                      "JOIN users u ON u.user_id=o.user_id "
                      "LEFT JOIN payments p ON p.order_id=o.order_id "
                      "WHERE o.order_id=%s", (order_id,))
    if not order:
        abort(404)
    if session.get("role") != "admin" and order["user_id"] != session["user_id"]:
        abort(403)
    lines = query_all("SELECT oi.*, pr.name, pr.image_url FROM order_items oi "
                      "JOIN products pr ON pr.product_id=oi.product_id "
                      "WHERE oi.order_id=%s", (order_id,))
    return order, lines


@app.route("/orders/<int:order_id>")
@login_required
def order_detail(order_id):
    order, lines = _load_order(order_id)
    return render_template("order_detail.html", order=order, lines=lines,
                           statuses=ORDER_STATUSES)


def _restock(order_id):
    execute("UPDATE products p JOIN order_items oi ON oi.product_id=p.product_id "
            "SET p.stock_qty = p.stock_qty + oi.quantity WHERE oi.order_id=%s", (order_id,))


@app.route("/orders/<int:order_id>/cancel", methods=["POST"])
@login_required
def cancel_order(order_id):
    order, _ = _load_order(order_id)
    if order["status"] != "Pending":
        flash("Only pending orders can be cancelled.", "warning")
    else:
        execute("UPDATE orders SET status='Cancelled' WHERE order_id=%s", (order_id,))
        execute("UPDATE payments SET status=IF(status='Paid','Refunded',status) "
                "WHERE order_id=%s", (order_id,))
        _restock(order_id)
        flash("Order cancelled.", "info")
    return redirect(url_for("order_detail", order_id=order_id))


# ---------------------------------------------------------------------------
# 6. ADMIN PANEL
# ---------------------------------------------------------------------------
@app.route("/admin")
@login_required
@admin_required
def admin_dashboard():
    stats = query_one(
        "SELECT (SELECT COUNT(*) FROM orders) AS orders_total, "
        "(SELECT COUNT(*) FROM orders WHERE status='Pending') AS orders_pending, "
        "(SELECT COALESCE(SUM(total_amount),0) FROM orders WHERE status<>'Cancelled') AS revenue, "
        "(SELECT COUNT(*) FROM users WHERE role='customer') AS customers, "
        "(SELECT COUNT(*) FROM products) AS products")
    recent = query_all("SELECT o.order_id, o.order_date, o.total_amount, o.status, u.full_name "
                       "FROM orders o JOIN users u ON u.user_id=o.user_id "
                       "ORDER BY o.order_date DESC LIMIT 8")
    top = query_all("SELECT * FROM v_top_products LIMIT 5")
    daily = query_all("SELECT * FROM v_daily_sales ORDER BY sale_date DESC LIMIT 7")
    low_products = query_all("SELECT name, stock_qty FROM products "
                             "WHERE stock_qty <= 5 ORDER BY stock_qty LIMIT 8")
    low_ingredients = query_all("SELECT name, unit, stock_qty, reorder_level FROM ingredients "
                                "WHERE stock_qty <= reorder_level ORDER BY stock_qty")
    return render_template("admin/dashboard.html", stats=stats, recent=recent, top=top,
                           daily=list(reversed(daily)), low_products=low_products,
                           low_ingredients=low_ingredients)


# ---- products -------------------------------------------------------------
@app.route("/admin/products")
@login_required
@admin_required
def admin_products():
    items = query_all("SELECT p.*, c.name AS category FROM products p "
                      "JOIN categories c ON c.category_id=p.category_id ORDER BY p.product_id DESC")
    return render_template("admin/products.html", items=items)


def _product_form_values():
    return (request.form["category_id"], request.form["name"].strip(),
            request.form.get("description", "").strip(), request.form["price"],
            request.form["stock_qty"], request.form.get("image_url", "").strip(),
            1 if request.form.get("is_available") else 0)


@app.route("/admin/products/new", methods=["GET", "POST"])
@login_required
@admin_required
def admin_product_new():
    categories = query_all("SELECT * FROM categories ORDER BY name")
    if request.method == "POST":
        try:
            execute("INSERT INTO products (category_id,name,description,price,stock_qty,"
                    "image_url,is_available) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    _product_form_values())
            flash("Product added.", "success")
            return redirect(url_for("admin_products"))
        except Exception:
            flash("Invalid product data. Check price and stock values.", "danger")
    return render_template("admin/product_form.html", p=None, categories=categories)


@app.route("/admin/products/<int:product_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def admin_product_edit(product_id):
    p = query_one("SELECT * FROM products WHERE product_id=%s", (product_id,))
    if not p:
        abort(404)
    categories = query_all("SELECT * FROM categories ORDER BY name")
    if request.method == "POST":
        try:
            execute("UPDATE products SET category_id=%s,name=%s,description=%s,price=%s,"
                    "stock_qty=%s,image_url=%s,is_available=%s WHERE product_id=%s",
                    _product_form_values() + (product_id,))
            flash("Product updated.", "success")
            return redirect(url_for("admin_products"))
        except Exception:
            flash("Invalid product data. Check price and stock values.", "danger")
    return render_template("admin/product_form.html", p=p, categories=categories)


@app.route("/admin/products/<int:product_id>/delete", methods=["POST"])
@login_required
@admin_required
def admin_product_delete(product_id):
    try:
        execute("DELETE FROM products WHERE product_id=%s", (product_id,))
        flash("Product deleted.", "info")
    except Exception:
        # Product is referenced by past orders: hide it instead of deleting
        execute("UPDATE products SET is_available=0 WHERE product_id=%s", (product_id,))
        flash("Product has order history, so it was hidden instead of deleted.", "warning")
    return redirect(url_for("admin_products"))


# ---- categories -----------------------------------------------------------
@app.route("/admin/categories", methods=["GET", "POST"])
@login_required
@admin_required
def admin_categories():
    if request.method == "POST":
        name = request.form["name"].strip()
        if name:
            try:
                execute("INSERT INTO categories (name,description) VALUES (%s,%s)",
                        (name, request.form.get("description", "").strip()))
                flash("Category added.", "success")
            except Exception:
                flash("That category already exists.", "danger")
        return redirect(url_for("admin_categories"))
    cats = query_all("SELECT c.*, (SELECT COUNT(*) FROM products p "
                     "WHERE p.category_id=c.category_id) AS product_count "
                     "FROM categories c ORDER BY c.name")
    return render_template("admin/categories.html", cats=cats)


@app.route("/admin/categories/<int:category_id>/delete", methods=["POST"])
@login_required
@admin_required
def admin_category_delete(category_id):
    try:
        execute("DELETE FROM categories WHERE category_id=%s", (category_id,))
        flash("Category deleted.", "info")
    except Exception:
        flash("Cannot delete a category that still has products.", "danger")
    return redirect(url_for("admin_categories"))


# ---- orders ---------------------------------------------------------------
@app.route("/admin/orders")
@login_required
@admin_required
def admin_orders():
    status = request.args.get("status", "")
    sql = ("SELECT o.*, u.full_name, p.method, p.status AS pay_status FROM orders o "
           "JOIN users u ON u.user_id=o.user_id "
           "LEFT JOIN payments p ON p.order_id=o.order_id")
    params = []
    if status in ORDER_STATUSES:
        sql += " WHERE o.status=%s"
        params.append(status)
    sql += " ORDER BY o.order_date DESC"
    return render_template("admin/orders.html", orders=query_all(sql, params),
                           statuses=ORDER_STATUSES, selected=status)


@app.route("/admin/orders/<int:order_id>/status", methods=["POST"])
@login_required
@admin_required
def admin_order_status(order_id):
    new = request.form["status"]
    order = query_one("SELECT status FROM orders WHERE order_id=%s", (order_id,))
    if not order or new not in ORDER_STATUSES:
        abort(400)
    old = order["status"]
    if old == "Cancelled":
        flash("A cancelled order cannot be changed.", "warning")
    elif new != old:
        execute("UPDATE orders SET status=%s WHERE order_id=%s", (new, order_id))
        if new == "Cancelled":
            _restock(order_id)
            execute("UPDATE payments SET status=IF(status='Paid','Refunded',status) "
                    "WHERE order_id=%s", (order_id,))
        if new == "Delivered":  # cash is collected on delivery
            execute("UPDATE payments SET status='Paid', paid_at=NOW() "
                    "WHERE order_id=%s AND status='Pending'", (order_id,))
        flash(f"Order #{order_id} marked as {new}.", "success")
    return redirect(request.referrer or url_for("admin_orders"))


# ---- ingredient inventory -------------------------------------------------
@app.route("/admin/inventory", methods=["GET", "POST"])
@login_required
@admin_required
def admin_inventory():
    if request.method == "POST":
        action = request.form["action"]
        if action == "add":
            try:
                execute("INSERT INTO ingredients (name,unit,stock_qty,reorder_level) "
                        "VALUES (%s,%s,%s,%s)",
                        (request.form["name"].strip(), request.form["unit"].strip(),
                         request.form["stock_qty"], request.form["reorder_level"]))
                flash("Ingredient added.", "success")
            except Exception:
                flash("Could not add ingredient (duplicate name or bad values).", "danger")
        elif action == "restock":
            try:
                execute("UPDATE ingredients SET stock_qty=stock_qty+%s WHERE ingredient_id=%s",
                        (request.form["amount"], request.form["ingredient_id"]))
                flash("Stock updated.", "success")
            except Exception:
                flash("Invalid quantity.", "danger")
        return redirect(url_for("admin_inventory"))
    items = query_all("SELECT * FROM ingredients ORDER BY name")
    return render_template("admin/inventory.html", items=items)


# ---- customers ------------------------------------------------------------
@app.route("/admin/customers")
@login_required
@admin_required
def admin_customers():
    rows = query_all("SELECT u.user_id,u.full_name,u.email,u.phone,u.created_at,"
                     "COUNT(o.order_id) AS orders_count,"
                     "COALESCE(SUM(CASE WHEN o.status<>'Cancelled' THEN o.total_amount END),0) AS spent "
                     "FROM users u LEFT JOIN orders o ON o.user_id=u.user_id "
                     "WHERE u.role='customer' GROUP BY u.user_id ORDER BY spent DESC")
    return render_template("admin/customers.html", rows=rows)


if __name__ == "__main__":
    app.run(debug=True)
