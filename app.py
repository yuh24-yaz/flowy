import os
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import func

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-this-before-deployment")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///flowy.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["WTF_CSRF_TIME_LIMIT"] = None

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
csrf = CSRFProtect(app)


# ------------------------------ DATABASE MODELS ------------------------------

class Business(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    currency = db.Column(db.String(8), default="INR", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    business_id = db.Column(db.Integer, db.ForeignKey("business.id"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    business = db.relationship("Business")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("business.id"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180))
    phone = db.Column(db.String(40))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("business.id"), nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    sku = db.Column(db.String(60))
    selling_price = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    description = db.Column(db.Text)
    active = db.Column(db.Boolean, default=True)


class Material(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("business.id"), nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    unit = db.Column(db.String(30), default="units")
    quantity = db.Column(db.Numeric(12, 3), nullable=False, default=0)
    reorder_level = db.Column(db.Numeric(12, 3), nullable=False, default=0)
    unit_cost = db.Column(db.Numeric(12, 2), nullable=False, default=0)


class Recipe(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("business.id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    material_id = db.Column(db.Integer, db.ForeignKey("material.id"), nullable=False)
    quantity_required = db.Column(db.Numeric(12, 3), nullable=False)
    product = db.relationship("Product")
    material = db.relationship("Material")


class CustomerOrder(db.Model):
    __tablename__ = "customer_order"
    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("business.id"), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"), nullable=False)
    order_number = db.Column(db.String(30), nullable=False)
    due_date = db.Column(db.Date)
    status = db.Column(db.String(30), default="New", nullable=False)
    completed_at = db.Column(db.DateTime)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    customer = db.relationship("Customer")
    items = db.relationship("OrderItem", cascade="all, delete-orphan", backref="order")
    payments = db.relationship("Payment", cascade="all, delete-orphan", backref="order")

    @property
    def total(self):
        return sum((Decimal(str(i.quantity)) * Decimal(str(i.unit_price)) for i in self.items), Decimal("0"))

    @property
    def paid(self):
        return sum((Decimal(str(p.amount)) for p in self.payments), Decimal("0"))

    @property
    def balance(self):
        return self.total - self.paid


class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("customer_order.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Numeric(12, 2), nullable=False)
    product = db.relationship("Product")


class StockMovement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("business.id"), nullable=False, index=True)
    material_id = db.Column(db.Integer, db.ForeignKey("material.id"), nullable=False)
    movement_type = db.Column(db.String(30), nullable=False)
    quantity = db.Column(db.Numeric(12, 3), nullable=False)
    note = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    material = db.relationship("Material")


class ProductionTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("business.id"), nullable=False, index=True)
    order_id = db.Column(db.Integer, db.ForeignKey("customer_order.id"), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    status = db.Column(db.String(30), default="Queued")
    due_date = db.Column(db.Date)
    order = db.relationship("CustomerOrder")


class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("business.id"), nullable=False, index=True)
    order_id = db.Column(db.Integer, db.ForeignKey("customer_order.id"), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    method = db.Column(db.String(40), default="Other")
    paid_on = db.Column(db.Date, default=date.today)
    note = db.Column(db.String(255))


class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("business.id"), nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False)
    description = db.Column(db.String(180), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    spent_on = db.Column(db.Date, default=date.today)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# --------------------------------- UTILITIES ----------------------------------

def tenant_query(model):
    return model.query.filter_by(business_id=current_user.business_id)

def money(value):
    return Decimal(str(value or 0)).quantize(Decimal("0.01"))

def parse_decimal(value, field="amount", minimum=Decimal("0")):
    try:
        result = Decimal(value)
        if not result.is_finite() or result < minimum:
            raise ValueError
        return result
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"Enter a valid {field} (minimum {minimum}).")

def owned_or_404(model, object_id):
    item = tenant_query(model).filter_by(id=object_id).first()
    if not item:
        abort(404)
    return item

def safe_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("Enter a valid date.")

@app.context_processor
def inject_globals():
    return {"today": date.today(), "currency": current_user.business.currency if current_user.is_authenticated else "INR"}


# -------------------------------- AUTHENTICATION ------------------------------

@app.route("/")
def index():
    return redirect(url_for("dashboard") if current_user.is_authenticated else url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        business_name = request.form.get("business_name", "").strip()
        if not email or "@" not in email or len(password) < 8 or not business_name:
            flash("Enter a business name, valid email and password of at least 8 characters.", "error")
        elif User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "error")
        else:
            business = Business(name=business_name)
            db.session.add(business)
            db.session.flush()
            user = User(email=email, business_id=business.id)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Your Flowy workspace is ready.", "success")
            return redirect(url_for("dashboard"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(request.form.get("password", "")):
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("Email or password was incorrect.", "error")
    return render_template("login.html")

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


# ---------------------------------- DASHBOARD ---------------------------------

@app.route("/dashboard")
@login_required
def dashboard():
    orders = tenant_query(CustomerOrder).all()
    total_revenue = sum((o.paid for o in orders), Decimal("0"))
    outstanding = sum((max(o.balance, Decimal("0")) for o in orders), Decimal("0"))
    expenses = sum((Decimal(str(e.amount)) for e in tenant_query(Expense).all()), Decimal("0"))
    low_stock = tenant_query(Material).filter(Material.quantity <= Material.reorder_level).all()
    overdue = [o for o in orders if o.due_date and o.due_date < date.today() and o.status != "Completed"]
    recent = tenant_query(CustomerOrder).order_by(CustomerOrder.created_at.desc()).limit(6).all()
    return render_template("dashboard.html", order_count=len(orders), revenue=total_revenue,
                           outstanding=outstanding, expenses=expenses, low_stock=low_stock,
                           overdue=overdue, recent=recent)


# ---------------------------------- CUSTOMERS ---------------------------------

@app.route("/customers", methods=["GET", "POST"])
@login_required
def customers():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Customer name is required.", "error")
        else:
            db.session.add(Customer(business_id=current_user.business_id, name=name,
                email=request.form.get("email", "").strip() or None,
                phone=request.form.get("phone", "").strip() or None,
                notes=request.form.get("notes", "").strip() or None))
            db.session.commit()
            flash("Customer added.", "success")
            return redirect(url_for("customers"))
    rows = tenant_query(Customer).order_by(Customer.name.asc()).all()
    return render_template("customers.html", customers=rows)

@app.route("/customers/<int:customer_id>")
@login_required
def customer_detail(customer_id):
    customer = owned_or_404(Customer, customer_id)
    orders = tenant_query(CustomerOrder).filter_by(customer_id=customer.id).order_by(CustomerOrder.created_at.desc()).all()
    return render_template("customer_detail.html", customer=customer, orders=orders)


# ----------------------------------- PRODUCTS ---------------------------------

@app.route("/products", methods=["GET", "POST"])
@login_required
def products():
    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            if not name:
                raise ValueError("Product name is required.")
            price = parse_decimal(request.form.get("selling_price"), "selling price")
            db.session.add(Product(business_id=current_user.business_id, name=name,
                sku=request.form.get("sku", "").strip() or None, selling_price=price,
                description=request.form.get("description", "").strip() or None))
            db.session.commit()
            flash("Product added.", "success")
            return redirect(url_for("products"))
        except ValueError as e:
            flash(str(e), "error")
    return render_template("products.html", products=tenant_query(Product).order_by(Product.name).all())

@app.route("/products/<int:product_id>/recipe", methods=["GET", "POST"])
@login_required
def recipe(product_id):
    product = owned_or_404(Product, product_id)
    if request.method == "POST":
        try:
            material = owned_or_404(Material, int(request.form.get("material_id", "0")))
            qty = parse_decimal(request.form.get("quantity_required"), "recipe quantity", Decimal("0.001"))
            existing = tenant_query(Recipe).filter_by(product_id=product.id, material_id=material.id).first()
            if existing:
                existing.quantity_required = qty
            else:
                db.session.add(Recipe(business_id=current_user.business_id, product_id=product.id,
                                      material_id=material.id, quantity_required=qty))
            db.session.commit()
            flash("Recipe saved.", "success")
            return redirect(url_for("recipe", product_id=product.id))
        except (ValueError, TypeError) as e:
            flash(str(e) or "Invalid recipe details.", "error")
    recipes = tenant_query(Recipe).filter_by(product_id=product.id).all()
    return render_template("recipe.html", product=product, recipes=recipes,
                           materials=tenant_query(Material).order_by(Material.name).all())


# ---------------------------------- INVENTORY ---------------------------------

@app.route("/inventory", methods=["GET", "POST"])
@login_required
def inventory():
    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            unit = request.form.get("unit", "units").strip() or "units"
            qty = parse_decimal(request.form.get("quantity"), "quantity")
            reorder = parse_decimal(request.form.get("reorder_level", "0"), "reorder level")
            cost = parse_decimal(request.form.get("unit_cost", "0"), "unit cost")
            if not name:
                raise ValueError("Material name is required.")
            material = Material(business_id=current_user.business_id, name=name, unit=unit,
                                quantity=qty, reorder_level=reorder, unit_cost=cost)
            db.session.add(material)
            db.session.flush()
            db.session.add(StockMovement(business_id=current_user.business_id, material_id=material.id,
                                         movement_type="Initial stock", quantity=qty, note="Initial stock entry"))
            db.session.commit()
            flash("Material added.", "success")
            return redirect(url_for("inventory"))
        except ValueError as e:
            flash(str(e), "error")
    materials = tenant_query(Material).order_by(Material.name).all()
    return render_template("inventory.html", materials=materials)

@app.route("/inventory/<int:material_id>/movement", methods=["POST"])
@login_required
def stock_movement(material_id):
    material = owned_or_404(Material, material_id)
    try:
        qty = parse_decimal(request.form.get("quantity"), "quantity", Decimal("0.001"))
        kind = request.form.get("movement_type")
        if kind not in ("Purchase", "Adjustment +", "Adjustment -"):
            raise ValueError("Choose a valid stock movement.")
        delta = qty if kind in ("Purchase", "Adjustment +") else -qty
        if material.quantity + delta < 0:
            raise ValueError("This movement would make stock negative.")
        material.quantity += delta
        db.session.add(StockMovement(business_id=current_user.business_id, material_id=material.id,
                                     movement_type=kind, quantity=delta,
                                     note=request.form.get("note", "").strip() or None))
        db.session.commit()
        flash("Stock updated.", "success")
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("inventory"))


# ------------------------------------ ORDERS ----------------------------------

ORDER_STATUSES = ["New", "Confirmed", "In production", "Ready", "Dispatched", "Completed", "Cancelled"]

@app.route("/orders", methods=["GET", "POST"])
@login_required
def orders():
    if request.method == "POST":
        try:
            customer = owned_or_404(Customer, int(request.form.get("customer_id", "0")))
            product = owned_or_404(Product, int(request.form.get("product_id", "0")))
            quantity = int(request.form.get("quantity", "1"))
            if quantity < 1:
                raise ValueError("Quantity must be at least 1.")
            due = safe_date(request.form.get("due_date"))
            order = CustomerOrder(business_id=current_user.business_id, customer_id=customer.id,
                order_number=f"CF-{datetime.utcnow().strftime('%y%m%d%H%M%S')}",
                due_date=due, notes=request.form.get("notes", "").strip() or None, status="New")
            order.items.append(OrderItem(product_id=product.id, quantity=quantity, unit_price=product.selling_price))
            db.session.add(order)
            db.session.flush()
            db.session.add(ProductionTask(business_id=current_user.business_id, order_id=order.id,
                title=f"Produce {quantity} × {product.name}", due_date=due))
            db.session.commit()
            flash(f"Order {order.order_number} created.", "success")
            return redirect(url_for("order_detail", order_id=order.id))
        except (ValueError, TypeError) as e:
            flash(str(e) or "Please check the order details.", "error")
    return render_template("orders.html", orders=tenant_query(CustomerOrder).order_by(CustomerOrder.created_at.desc()).all(),
        customers=tenant_query(Customer).order_by(Customer.name).all(),
        products=tenant_query(Product).filter_by(active=True).order_by(Product.name).all())

@app.route("/orders/<int:order_id>")
@login_required
def order_detail(order_id):
    order = owned_or_404(CustomerOrder, order_id)
    tasks = tenant_query(ProductionTask).filter_by(order_id=order.id).all()
    return render_template("order_detail.html", order=order, tasks=tasks, statuses=ORDER_STATUSES)

@app.route("/orders/<int:order_id>/status", methods=["POST"])
@login_required
def order_status(order_id):
    order = owned_or_404(CustomerOrder, order_id)
    status = request.form.get("status")
    if status not in ORDER_STATUSES:
        abort(400)
    order.status = status
    order.completed_at = datetime.utcnow() if status == "Completed" else None
    for task in tenant_query(ProductionTask).filter_by(order_id=order.id).all():
        if status == "Completed":
            task.status = "Completed"
        elif status == "In production":
            task.status = "In progress"
        elif status == "Cancelled":
            task.status = "Cancelled"
    db.session.commit()
    flash("Order status updated.", "success")
    return redirect(url_for("order_detail", order_id=order.id))


# ---------------------------------- PRODUCTION --------------------------------

@app.route("/production")
@login_required
def production():
    tasks = tenant_query(ProductionTask).join(CustomerOrder).order_by(
        ProductionTask.due_date.asc().nullslast(), ProductionTask.id.desc()).all()
    return render_template("production.html", tasks=tasks)

@app.route("/production/<int:task_id>/status", methods=["POST"])
@login_required
def production_status(task_id):
    task = owned_or_404(ProductionTask, task_id)
    status = request.form.get("status")
    if status not in ("Queued", "In progress", "Completed", "Cancelled"):
        abort(400)
    task.status = status
    if status == "Completed":
        task.order.status = "Ready"
    elif status == "In progress":
        task.order.status = "In production"
    db.session.commit()
    flash("Production task updated.", "success")
    return redirect(url_for("production"))


# ----------------------------------- PAYMENTS ---------------------------------

@app.route("/orders/<int:order_id>/payments", methods=["POST"])
@login_required
def add_payment(order_id):
    order = owned_or_404(CustomerOrder, order_id)
    try:
        amount = parse_decimal(request.form.get("amount"), "payment", Decimal("0.01"))
        if amount > order.balance:
            raise ValueError("Payment cannot exceed the outstanding balance.")
        method = request.form.get("method", "Other")
        if method not in ("Cash", "UPI", "Bank transfer", "Card", "Other"):
            method = "Other"
        db.session.add(Payment(business_id=current_user.business_id, order_id=order.id, amount=amount,
                               method=method, paid_on=safe_date(request.form.get("paid_on")) or date.today(),
                               note=request.form.get("note", "").strip() or None))
        db.session.commit()
        flash("Payment recorded.", "success")
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("order_detail", order_id=order.id))


# ----------------------------------- EXPENSES ---------------------------------

@app.route("/expenses", methods=["GET", "POST"])
@login_required
def expenses():
    if request.method == "POST":
        try:
            category = request.form.get("category", "").strip()
            description = request.form.get("description", "").strip()
            amount = parse_decimal(request.form.get("amount"), "expense", Decimal("0.01"))
            spent_on = safe_date(request.form.get("spent_on")) or date.today()
            if not category or not description:
                raise ValueError("Category and description are required.")
            db.session.add(Expense(business_id=current_user.business_id, category=category,
                                   description=description, amount=amount, spent_on=spent_on))
            db.session.commit()
            flash("Expense recorded.", "success")
            return redirect(url_for("expenses"))
        except ValueError as e:
            flash(str(e), "error")
    rows = tenant_query(Expense).order_by(Expense.spent_on.desc()).all()
    total = sum((Decimal(str(e.amount)) for e in rows), Decimal("0"))
    return render_template("expenses.html", expenses=rows, total=total)


# ----------------------------------- ANALYTICS --------------------------------

@app.route("/analytics")
@login_required
def analytics():
    orders = tenant_query(CustomerOrder).filter(CustomerOrder.status != "Cancelled").all()
    expenses = tenant_query(Expense).all()
    revenue = sum((o.paid for o in orders), Decimal("0"))
    order_value = sum((o.total for o in orders), Decimal("0"))
    expense_total = sum((Decimal(str(e.amount)) for e in expenses), Decimal("0"))
    completed = sum(1 for o in orders if o.status == "Completed")
    on_time = sum(1 for o in orders if o.status == "Completed" and o.completed_at and (not o.due_date or o.completed_at.date() <= o.due_date))
    product_counts = {}
    for order in orders:
        for item in order.items:
            product_counts[item.product.name] = product_counts.get(item.product.name, 0) + item.quantity
    top_products = sorted(product_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    return render_template("analytics.html", revenue=revenue, order_value=order_value,
        expenses=expense_total, estimated_net=revenue-expense_total, completed=completed,
        total_orders=len(orders), on_time=on_time, top_products=top_products)


# ----------------------------------- SETTINGS ---------------------------------

@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        name = request.form.get("business_name", "").strip()
        currency_code = request.form.get("currency", "INR").strip().upper()
        if name and len(currency_code) <= 8:
            current_user.business.name = name
            current_user.business.currency = currency_code
            db.session.commit()
            flash("Workspace settings saved.", "success")
        else:
            flash("Enter a business name and valid currency code.", "error")
        return redirect(url_for("settings"))
    return render_template("settings.html")


# -------------------------------- ERROR HANDLERS ------------------------------

@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, message="That record could not be found in this workspace."), 404

@app.errorhandler(400)
def bad_request(_):
    return render_template("error.html", code=400, message="The request could not be processed."), 400


# -------------------------------- INITIALIZATION ------------------------------

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "0") == "1")
