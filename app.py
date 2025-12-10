# # app.py
#
# from flask import Flask
# from models import db
# from services.travel_input import travel_input
# from services.user import user
#
# app = Flask(__name__)
# app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///travelapp.db'
# app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
#
#
# db.init_app(app)
#
# with app.app_context():
#     db.create_all()
#
# # Register blueprints
# app.register_blueprint(user, url_prefix='/user')
# app.register_blueprint(travel_input, url_prefix='/travel')
#
# if __name__ == '__main__':
#     app.run(debug=True)

from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date
from decimal import Decimal
from config import Config
from models import db, User, TripSearchQuery, SavedTrip
from services import allocate_budget_and_search
from flask_cors import CORS


app = Flask(__name__)
CORS(app)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///travelapp.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

with app.app_context():
    db.create_all()

@app.route("/")
def index():
    return jsonify({"message": "Travel Planner API is running"}), 200

@app.route("/health")
def health():
    return jsonify({"status": "ok"}), 200

@app.route("/register", methods=["POST"])
def register():
    data = request.json
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if not all([username, email, password]):
        return jsonify({"error": "Missing fields"}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Username already exists"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already exists"}), 400

    new_user = User(username=username, email=email, password=password)
    db.session.add(new_user)
    db.session.commit()

    return jsonify({"message": "User registered successfully"}), 201


@app.route("/login", methods=["POST"])
def login():
    data = request.json
    username = data.get("username")
    password = data.get("password")

    if not all([username, password]):
        return jsonify({"error": "Missing fields"}), 400

    user = User.query.filter_by(username=username, password=password).first()
    if user:
        return jsonify({"message": "Login successful", "user_id": user.user_id}), 200
    else:
        return jsonify({"error": "Invalid credentials"}), 401



@app.route("/search", methods=["POST"])
def search():
    payload = request.get_json() or {}

    # -------------------------
    # NORMALIZE FIELD NAMES
    # -------------------------
    start_date_raw = (
        payload.get("start_date")
        or payload.get("from_date")
        or payload.get("date_from")  # frontend field
    )

    end_date_raw = (
        payload.get("end_date")
        or payload.get("to_date")
        or payload.get("date_to")  # frontend field
    )

    def safe_date(x):
        """Convert any input to a date object or None"""
        if x is None:
            return None
        if isinstance(x, date):
            return x
        if isinstance(x, datetime):
            return x.date()
        if isinstance(x, dict):
            try:
                return date(x.get("year"), x.get("month"), x.get("day"))
            except:
                return None
        try:
            return datetime.fromisoformat(str(x)).date()
        except:
            return None

    start_date = safe_date(start_date_raw)
    end_date = safe_date(end_date_raw)

    # -------------------------
    # RESTAURANT PREFERENCE
    # -------------------------
    restaurant_pref = (
        payload.get("restaurant_preference")
        or payload.get("food_preferences")
        or ""
    )
    restaurant_pref = str(restaurant_pref).lower() if restaurant_pref else ""

    # -------------------------
    # TRANSPORT MODE NORMALIZATION
    # -------------------------
    raw_modes = payload.get("travel_mode") or payload.get("transport_mode")

    if isinstance(raw_modes, list):
        transport_mode_list = [str(m).lower() for m in raw_modes if m]
        transport_mode = ",".join(transport_mode_list) if transport_mode_list else "any"
    elif raw_modes:
        transport_mode = str(raw_modes).lower()
    else:
        transport_mode = "any"

    # -------------------------
    # SAFE DB SAVE
    # -------------------------
    try:
        query = TripSearchQuery(
            user_id=payload.get("user_id"),
            origin=payload.get("origin") or payload.get("from"),
            destination=payload.get("destination"),
            start_date=start_date,
            end_date=end_date,
            number_of_travellers=int(payload.get("number_of_travellers", 1)),
            budget=Decimal(str(payload.get("budget", 0))),
            budget_currency=payload.get("budget_currency", Config.DEFAULT_CURRENCY),
            hotel_star_rating=payload.get("hotel_star_rating") or payload.get("hotel"),
            restaurant_preference=restaurant_pref,
            transport_mode=transport_mode
        )
        db.session.add(query)
        db.session.commit()
    except Exception as e:
        print("\nDB save search error:", e, "\n")

    # -------------------------
    # CALL SEARCH LOGIC
    # -------------------------
    try:
        safe_payload = {
            **payload,
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
            "restaurant_preference": restaurant_pref,
            "transport_mode": transport_mode,
        }

        print("Payload to search logic:", safe_payload)

        result = allocate_budget_and_search(safe_payload)
        return jsonify(result), 200

    except Exception as e:
        print("\nSearch error:", e, "\n")
        return jsonify({"error": "Search failed: " + str(e)}), 500




@app.route("/save_trip", methods=["POST"])
def save_trip():
    """
    Save a finalized trip.
    Expects JSON payload:
    {
        "trip_id": 1,
        "chosen_flight_summary": {...},
        "chosen_hotel_summary": {...},
        "chosen_restaurants": [...],
        "total_estimated_cost": 750
    }
    """
    payload = request.get_json()
    if not payload:
        return jsonify({"error": "Missing JSON payload"}), 400

    try:
        trip = SavedTrip(
            trip_id=payload.get("trip_id"),
            chosen_flight_summary=payload.get("chosen_flight_summary"),
            chosen_hotel_summary=payload.get("chosen_hotel_summary"),
            chosen_restaurants=payload.get("chosen_restaurants"),
            total_estimated_cost=Decimal(str(payload.get("total_estimated_cost", 0)))
        )
        db.session.add(trip)
        db.session.commit()
        return jsonify({"message": "Trip saved successfully"}), 201
    except Exception as e:
        print("Save trip error:", e)
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True)
