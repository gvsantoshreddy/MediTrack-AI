
import os
from datetime import datetime, timedelta

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user,
    login_required, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

SECRET_KEY = os.getenv("SECRET_KEY")
DATABASE_URL = os.getenv("DATABASE_URL")

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is missing in .env")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing in .env")

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgres://", "postgresql://", 1
    )

app.config["SECRET_KEY"] = SECRET_KEY
app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_pre_ping": True
}

db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


# ==========================================
# DATABASE MODELS
# ==========================================

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Medicine(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(100))
    description = db.Column(db.String(300))


class Pharmacy(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    address = db.Column(db.String(300))
    city = db.Column(db.String(100))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)


class Stock(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    medicine_id = db.Column(
        db.Integer, db.ForeignKey("medicine.id"), nullable=False
    )
    pharmacy_id = db.Column(
        db.Integer, db.ForeignKey("pharmacy.id"), nullable=False
    )
    quantity = db.Column(db.Integer, default=0)
    price = db.Column(db.Float, default=0)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)

    medicine = db.relationship("Medicine")
    pharmacy = db.relationship("Pharmacy")


class SearchHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False
    )
    medicine_id = db.Column(
        db.Integer, db.ForeignKey("medicine.id"), nullable=True
    )
    search_text = db.Column(db.String(150), nullable=False)
    searched_at = db.Column(db.DateTime, default=datetime.utcnow)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ==========================================
# DASHBOARD DATA
# ==========================================

def get_dashboard_data():

    medicine_data = db.session.query(
        Medicine.name,
        db.func.coalesce(db.func.sum(Stock.quantity), 0)
    ).outerjoin(
        Stock, Medicine.id == Stock.medicine_id
    ).group_by(
        Medicine.id, Medicine.name
    ).all()

    pharmacy_data = db.session.query(
        Pharmacy.name,
        db.func.coalesce(db.func.sum(Stock.quantity), 0)
    ).outerjoin(
        Stock, Pharmacy.id == Stock.pharmacy_id
    ).group_by(
        Pharmacy.id, Pharmacy.name
    ).all()

    search_labels = []
    search_counts = []

    today = datetime.now().date()

    for days_ago in range(6, -1, -1):

        day = today - timedelta(days=days_ago)
        search_labels.append(day.strftime("%d %b"))

        count = 0

        if current_user.is_authenticated:
            count = SearchHistory.query.filter(
                SearchHistory.user_id == current_user.id,
                db.func.date(SearchHistory.searched_at) == day.isoformat()
            ).count()

        search_counts.append(count)

    recent_searches = []

    if current_user.is_authenticated:
        recent_searches = SearchHistory.query.filter_by(
            user_id=current_user.id
        ).order_by(
            SearchHistory.searched_at.desc()
        ).limit(10).all()

    return {
        "total_medicines": Medicine.query.count(),
        "total_pharmacies": Pharmacy.query.count(),
        "total_stock_records": Stock.query.count(),
        "medicine_labels": [x[0] for x in medicine_data],
        "medicine_quantities": [int(x[1]) for x in medicine_data],
        "pharmacy_labels": [
            x[0].replace("MediTrack Demo Pharmacy - ", "")
            for x in pharmacy_data
        ],
        "pharmacy_quantities": [
            int(x[1]) for x in pharmacy_data
        ],
        "search_labels": search_labels,
        "search_counts": search_counts,
        "recent_searches": recent_searches
    }


# ==========================================
# PHARMACY FINDER DATA
# ==========================================

def get_finder_data():

    pharmacy_query = request.args.get("pharmacy", "").strip()
    city_query = request.args.get("city", "").strip()
    medicine_query = request.args.get("medicine", "").strip()
    category_query = request.args.get("category", "").strip()

    query = Stock.query.join(Pharmacy).join(Medicine)

    if pharmacy_query:
        query = query.filter(
            Pharmacy.name.ilike(f"%{pharmacy_query}%")
        )

    if city_query:
        query = query.filter(
            Pharmacy.city.ilike(f"%{city_query}%")
        )

    if medicine_query:
        query = query.filter(
            Medicine.name.ilike(f"%{medicine_query}%")
        )

    if category_query:
        query = query.filter(
            Medicine.category.ilike(f"%{category_query}%")
        )

    cities = [
        row[0] for row in db.session.query(Pharmacy.city)
        .filter(
            Pharmacy.city.isnot(None),
            Pharmacy.city != ""
        )
        .distinct()
        .order_by(Pharmacy.city)
        .all()
    ]

    categories = [
        row[0] for row in db.session.query(Medicine.category)
        .filter(
            Medicine.category.isnot(None),
            Medicine.category != "",
            Medicine.category != "Not specified"
        )
        .distinct()
        .order_by(Medicine.category)
        .all()
    ]

    return {
        "finder_inventory": query.order_by(
            Pharmacy.name, Medicine.name
        ).all(),

        "medicines": Medicine.query.order_by(
            Medicine.name
        ).all(),

        "cities": cities,
        "categories": categories,
        "pharmacy_query": pharmacy_query,
        "city_query": city_query,
        "medicine_query": medicine_query,
        "category_query": category_query
    }


# ==========================================
# HOMEPAGE
# ==========================================

@app.route("/")
def home():

    page_data = get_dashboard_data()
    page_data.update(get_finder_data())

    page_data["inventory"] = Stock.query.order_by(
        Stock.updated_at.desc()
    ).all()

    return render_template("index.html", **page_data)


# ==========================================
# REGISTER
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not password:
            flash("Please complete all required fields.", "error")
            return redirect(url_for("register"))

        if len(name) > 100 or len(email) > 120:
            flash("Name or email is too long.", "error")
            return redirect(url_for("register"))

        if "@" not in email or "." not in email.split("@")[-1]:
            flash("Please enter a valid email address.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("This email is already registered.", "error")
            return redirect(url_for("register"))

        user = User(name=name, email=email)
        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        flash("Registration successful! Please log in.", "success")

        return redirect(url_for("login"))

    return render_template("register.html")


# ==========================================
# LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):

            login_user(user)

            flash("Welcome back to MediTrack AI!", "success")

            return redirect(url_for("home"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
@login_required
def logout():

    logout_user()

    flash("You have logged out successfully.", "success")

    return redirect(url_for("home"))


@app.route("/dashboard")
@login_required
def dashboard():
    return redirect(url_for("home", _anchor="dashboard"))


# ==========================================
# ADD / UPDATE INVENTORY
# ==========================================

@app.route("/pharmacy", methods=["GET", "POST"])
@login_required
def pharmacy_management():

    if request.method == "GET":
        return redirect(url_for("home", _anchor="inventory"))

    medicine_name = request.form.get(
        "medicine_name", ""
    ).strip()

    pharmacy_name = request.form.get(
        "pharmacy_name", ""
    ).strip()

    if not medicine_name or not pharmacy_name:
        flash("Please enter the medicine and pharmacy names.", "error")
        return redirect(url_for("home", _anchor="inventory"))

    if len(medicine_name) > 150 or len(pharmacy_name) > 150:
        flash("Medicine or pharmacy name is too long.", "error")
        return redirect(url_for("home", _anchor="inventory"))

    try:
        quantity = int(request.form.get("quantity", ""))
        price = float(request.form.get("price", ""))

        if quantity < 0 or price < 0:
            raise ValueError

    except (ValueError, TypeError):
        flash("Enter a valid non-negative quantity and price.", "error")
        return redirect(url_for("home", _anchor="inventory"))

    medicine = Medicine.query.filter(
        db.func.lower(Medicine.name) == medicine_name.lower()
    ).first()

    if not medicine:

        medicine = Medicine(
            name=medicine_name,
            category="Not specified",
            description="Demo inventory record"
        )

        db.session.add(medicine)
        db.session.flush()

    pharmacy = Pharmacy.query.filter(
        db.func.lower(Pharmacy.name) == pharmacy_name.lower()
    ).first()

    if not pharmacy:

        pharmacy = Pharmacy(
            name=pharmacy_name,
            address="Address not provided",
            city="Not specified"
        )

        db.session.add(pharmacy)
        db.session.flush()

    stock = Stock.query.filter_by(
        medicine_id=medicine.id,
        pharmacy_id=pharmacy.id
    ).first()

    if stock:

        stock.quantity = quantity
        stock.price = price
        stock.updated_at = datetime.utcnow()

        message = "Existing inventory updated successfully!"

    else:

        db.session.add(Stock(
            medicine_id=medicine.id,
            pharmacy_id=pharmacy.id,
            quantity=quantity,
            price=price,
            updated_at=datetime.utcnow()
        ))

        message = "Medicine added to inventory successfully!"

    db.session.commit()

    flash(message, "success")

    return redirect(url_for("home", _anchor="inventory"))


# ==========================================
# EDIT INVENTORY
# ==========================================

@app.route("/pharmacy/edit/<int:stock_id>", methods=["GET", "POST"])
@login_required
def edit_inventory(stock_id):

    stock = db.session.get(Stock, stock_id)

    if not stock:
        flash("Inventory record not found.", "error")
        return redirect(url_for("home", _anchor="inventory"))

    if request.method == "POST":

        try:
            quantity = int(request.form.get("quantity", ""))
            price = float(request.form.get("price", ""))

            if quantity < 0 or price < 0:
                raise ValueError

        except (ValueError, TypeError):
            flash("Please enter a valid quantity and price.", "error")
            return redirect(
                url_for("edit_inventory", stock_id=stock_id)
            )

        stock.quantity = quantity
        stock.price = price
        stock.updated_at = datetime.utcnow()

        db.session.commit()

        flash("Inventory updated successfully!", "success")

        return redirect(url_for("home", _anchor="inventory"))

    return render_template("edit_inventory.html", stock=stock)


# ==========================================
# DELETE INVENTORY
# ==========================================

@app.route("/pharmacy/delete/<int:stock_id>", methods=["POST"])
@login_required
def delete_inventory(stock_id):

    stock = db.session.get(Stock, stock_id)

    if not stock:
        flash("Inventory record not found.", "error")

    else:
        db.session.delete(stock)
        db.session.commit()

        flash("Inventory record deleted successfully!", "success")

    return redirect(url_for("home", _anchor="inventory"))


# ==========================================
# PHARMACY DETAILS
# ==========================================

@app.route("/pharmacy-details/<int:pharmacy_id>")
def pharmacy_details(pharmacy_id):

    pharmacy = db.session.get(Pharmacy, pharmacy_id)

    if not pharmacy:
        abort(404)

    inventory = Stock.query.filter_by(
        pharmacy_id=pharmacy.id
    ).join(Medicine).order_by(Medicine.name).all()

    return render_template(
        "pharmacy_detail.html",
        pharmacy=pharmacy,
        inventory=inventory,
        total_medicines=len(inventory),
        total_units=sum(item.quantity or 0 for item in inventory)
    )


@app.route("/find-pharmacies")
def find_pharmacies():
    return redirect(
        url_for("home", **request.args, _anchor="pharmacy-finder")
    )


# ==========================================
# MEDICINE SEARCH API
# ==========================================

@app.route("/api/medicines")
def search_medicines():

    query = request.args.get("q", "").strip()

    if not query:
        return jsonify({
            "status": "success",
            "count": 0,
            "medicines": []
        })

    medicines = Medicine.query.filter(
        Medicine.name.ilike(f"%{query}%")
    ).order_by(Medicine.name).limit(30).all()

    results = [{
        "id": medicine.id,
        "name": medicine.name,
        "category": medicine.category,
        "description": medicine.description,
        "data_type": "Demo data"
    } for medicine in medicines]

    if current_user.is_authenticated:

        db.session.add(SearchHistory(
            user_id=current_user.id,
            medicine_id=medicines[0].id if medicines else None,
            search_text=query
        ))

        db.session.commit()

    return jsonify({
        "status": "success",
        "count": len(results),
        "medicines": results
    })


# ==========================================
# MEDICINE AVAILABILITY
# ==========================================

@app.route("/api/availability")
def medicine_availability():

    medicine_id = request.args.get("medicine_id", type=int)

    if not medicine_id:
        return jsonify({
            "status": "error",
            "message": "Medicine ID is required."
        }), 400

    medicine = db.session.get(Medicine, medicine_id)

    if not medicine:
        return jsonify({
            "status": "error",
            "message": "Medicine not found."
        }), 404

    stock_records = Stock.query.filter_by(
        medicine_id=medicine_id
    ).all()

    results = [{
        "pharmacy_name": stock.pharmacy.name,
        "address": stock.pharmacy.address,
        "city": stock.pharmacy.city,
        "latitude": stock.pharmacy.latitude,
        "longitude": stock.pharmacy.longitude,
        "quantity": stock.quantity,
        "price": stock.price,
        "available": stock.quantity > 0,
        "data_type": "Demo inventory"
    } for stock in stock_records]

    return jsonify({
        "status": "success",
        "medicine": medicine.name,
        "count": len(results),
        "pharmacies": results
    })


# ==========================================
# HEALTH CHECK
# ==========================================

@app.route("/api/health")
def health():

    try:
        db.session.execute(db.text("SELECT 1"))

        return jsonify({
            "status": "success",
            "message": "MediTrack AI backend is running!",
            "database": "Supabase PostgreSQL connected"
        })

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Database connection failed"
        }), 500


# ==========================================
# CREATE TABLES AND DEMO DATA
# ==========================================

with app.app_context():

    db.create_all()

    if Medicine.query.count() == 0:

        db.session.add_all([
            Medicine(
                name="Paracetamol",
                category="Pain relief",
                description="Demo medicine record"
            ),
            Medicine(
                name="Cetirizine",
                category="Antihistamine",
                description="Demo medicine record"
            ),
            Medicine(
                name="ORS",
                category="Oral rehydration",
                description="Demo medicine record"
            ),
            Medicine(
                name="Antacid",
                category="Antacid",
                description="Demo medicine record"
            ),
            Medicine(
                name="Vitamin C",
                category="Vitamin supplement",
                description="Demo medicine record"
            )
        ])

        db.session.commit()

    if Pharmacy.query.count() == 0:

        db.session.add_all([
            Pharmacy(
                name="MediTrack Demo Pharmacy - Anna Nagar",
                address="Demo location, Anna Nagar",
                city="Chennai",
                latitude=13.0850,
                longitude=80.2101
            ),
            Pharmacy(
                name="MediTrack Demo Pharmacy - T Nagar",
                address="Demo location, T Nagar",
                city="Chennai",
                latitude=13.0418,
                longitude=80.2341
            ),
            Pharmacy(
                name="MediTrack Demo Pharmacy - Velachery",
                address="Demo location, Velachery",
                city="Chennai",
                latitude=12.9750,
                longitude=80.2210
            )
        ])

        db.session.commit()

    if Stock.query.count() == 0:

        demo_stock = [
            ("Anna Nagar", "Paracetamol", 50, 25.00),
            ("Anna Nagar", "Cetirizine", 20, 18.00),
            ("Anna Nagar", "ORS", 30, 22.00),
            ("T Nagar", "Paracetamol", 35, 24.00),
            ("T Nagar", "Antacid", 25, 30.00),
            ("T Nagar", "Vitamin C", 40, 45.00),
            ("Velachery", "Cetirizine", 15, 20.00),
            ("Velachery", "ORS", 45, 21.00),
            ("Velachery", "Vitamin C", 25, 42.00)
        ]

        for area, medicine_name, quantity, price in demo_stock:

            pharmacy = Pharmacy.query.filter(
                Pharmacy.name.contains(area)
            ).first()

            medicine = Medicine.query.filter_by(
                name=medicine_name
            ).first()

            if pharmacy and medicine:

                db.session.add(Stock(
                    pharmacy_id=pharmacy.id,
                    medicine_id=medicine.id,
                    quantity=quantity,
                    price=price
                ))

        db.session.commit()


if __name__ == "__main__":
    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )
