from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = "users"
    user_id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)   # <-- add this
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))                # don't forget password
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class TripSearchQuery(db.Model):
    __tablename__ = "trip_search_queries"
    trip_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    origin = db.Column(db.String(100))
    destination = db.Column(db.String(100))
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    number_of_travellers = db.Column(db.Integer)
    budget = db.Column(db.Numeric)
    budget_currency = db.Column(db.String(10))
    hotel_star_rating = db.Column(db.Integer)
    restaurant_preference = db.Column(db.String(50))
    transport_mode = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class SavedTrip(db.Model):
    __tablename__ = "saved_trips"
    saved_trip_id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer)
    chosen_flight_summary = db.Column(db.JSON)
    chosen_hotel_summary = db.Column(db.JSON)
    chosen_restaurants = db.Column(db.JSON)
    chosen_attractions = db.Column(db.JSON)
    total_estimated_cost = db.Column(db.Numeric)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
