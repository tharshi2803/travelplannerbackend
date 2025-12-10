# services/travel_input.py
from flask import Blueprint, request, jsonify
from datetime import datetime

from services.google_api import get_restaurants, get_attractions
from services.hotel import get_hotels_by_location
from services.generative_ai import generate_travel_plan

travel_input = Blueprint('travel_input', __name__)

@travel_input.route('/plan_trip', methods=['POST'])
def plan_trip():
    data = request.json
    destination = data.get("destination")
    start_date = data.get("start_date")
    end_date = data.get("end_date")
    travellers = data.get("travellers")
    budget = data.get("budget")
    food_pref = data.get("food_pref")

    if not all([destination, start_date, end_date, travellers, budget]):
        return jsonify({"error": "Missing required fields"}), 400

    dt_start = datetime.strptime(start_date, "%Y-%m-%d").date()
    dt_end = datetime.strptime(end_date, "%Y-%m-%d").date()
    num_days = (dt_end - dt_start).days + 1

    # Get data
    hotels = get_hotels_by_location(destination)
    restaurants = get_restaurants(destination, food_pref)
    attractions = get_attractions(destination)

    # AI plan
    ai_plan = generate_travel_plan(destination, budget, travellers, num_days, food_pref, hotels, restaurants, attractions)

    return jsonify({
        "num_days": num_days,
        "hotels": hotels,
        "restaurants": restaurants,
        "places_to_visit": attractions,
        "ai_plan": ai_plan
    })
