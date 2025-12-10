# services.py
import os
import time
import requests
from decimal import Decimal
import datetime
import openai
from config import Config

# ------------------- AMADEUS (Flights + Hotels) -------------------
_amadeus_token = {"token": None, "expires_at": 0}

def get_amadeus_token():
    now = int(time.time())
    if _amadeus_token["token"] and _amadeus_token["expires_at"] > now + 30:
        return _amadeus_token["token"]

    url = f"{Config.AMADEUS_BASE}/v1/security/oauth2/token"
    data = {
        "grant_type": "client_credentials",
        "client_id": Config.AMADEUS_CLIENT_ID,
        "client_secret": Config.AMADEUS_CLIENT_SECRET,
    }
    r = requests.post(url, data=data, timeout=10)
    r.raise_for_status()
    j = r.json()
    _amadeus_token["token"] = j["access_token"]
    _amadeus_token["expires_at"] = now + int(j.get("expires_in", 1800))
    return _amadeus_token["token"]

def search_flights(origin_iata, destination_iata, departure_date, return_date=None, adults=1, currency="GBP"):
    try:
        token = get_amadeus_token()
        headers = {"Authorization": f"Bearer {token}"}
        params = {
            "originLocationCode": origin_iata,
            "destinationLocationCode": destination_iata,
            "departureDate": departure_date,
            "adults": adults,
            "currencyCode": currency
        }
        if return_date:
            params["returnDate"] = return_date
        url = f"{Config.AMADEUS_BASE}/v2/shopping/flight-offers"
        r = requests.get(url, headers=headers, params=params, timeout=10)
        r.raise_for_status()
        data = r.json().get("data", [])
        offers = []
        for item in data:
            price = item.get("price", {}).get("total", "0")
            offers.append({
                "raw": item,
                "total_price": Decimal(price),
                "currency": item.get("price", {}).get("currency"),
                "type": "flight"
            })
        if not offers:
            offers = [{"type": "flight", "total_price": Decimal("200"), "currency": currency, "provider":"DemoAir"}]
        return offers
    except Exception:
        # fallback
        return [{"type": "flight", "total_price": Decimal("200"), "currency": currency, "provider":"DemoAir"}]

def search_hotels(city_code_or_coords, check_in, check_out, adults=1, currency="GBP", star_min=None):
    try:
        token = get_amadeus_token()
        headers = {"Authorization": f"Bearer {token}"}
        params = {
            "cityCode": city_code_or_coords,
            "checkInDate": check_in,
            "checkOutDate": check_out,
            "adults": adults,
            "currency": currency
        }
        url = f"{Config.AMADEUS_BASE}/v1/shopping/hotel-offers"
        r = requests.get(url, headers=headers, params=params, timeout=10)
        r.raise_for_status()
        hotels = []
        for h in r.json().get("data", []):
            price = h.get("offers", [{}])[0].get("price", {}).get("total", "0")
            star = h.get("hotel", {}).get("rating")
            hotels.append({
                "hotel_name": h.get("hotel", {}).get("name"),
                "total_price": Decimal(price),
                "currency": currency,
                "star_rating": star or 0
            })
        if star_min is not None:
            hotels = [h for h in hotels if h["star_rating"] >= star_min]
        if not hotels:
            hotels = [{"hotel_name":"Demo Hotel","total_price":Decimal("150"),"currency":currency,"star_rating":3}]
        return hotels
    except Exception:
        return [{"hotel_name":"Demo Hotel","total_price":Decimal("150"),"currency":currency,"star_rating":3}]

# ------------------- Transport (Global Demo + UK API) -------------------
UK_CITIES = ["london", "bristol", "manchester", "edinburgh", "leeds"]

def search_uk_train(origin_station, destination_name, date):
    if origin_station.lower() not in UK_CITIES:
        return [{"type": "train", "provider": "DemoTrain", "origin": origin_station,
                 "destination": destination_name, "departure_time": date+"T09:00",
                 "total_price": Decimal("50"), "currency": "GBP"}]
    try:
        app_id = Config.TRANSPORTAPI_APP_ID
        app_key = Config.TRANSPORTAPI_APP_KEY
        url = f"https://transportapi.com/v3/uk/train/station/{origin_station}/live.json"
        params = {"app_id": app_id, "app_key": app_key, "darwin": "true", "train_status": "passenger"}
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        trains = []
        for s in r.json().get("departures", {}).get("all", []):
            if destination_name.lower() in s.get("destination_name", "").lower():
                trains.append({
                    "type": "train",
                    "provider": "TransportAPI",
                    "origin": origin_station,
                    "destination": destination_name,
                    "departure_time": s.get("expected_departure_time"),
                    "total_price": Decimal("0"),
                    "currency": "GBP"
                })
        if not trains:
            trains = [{"type": "train", "provider": "DemoTrain", "origin": origin_station,
                       "destination": destination_name, "departure_time": date+"T09:00",
                       "total_price": Decimal("50"), "currency": "GBP"}]
        return trains
    except Exception:
        return [{"type": "train", "provider": "DemoTrain", "origin": origin_station,
                 "destination": destination_name, "departure_time": date+"T09:00",
                 "total_price": Decimal("50"), "currency": "GBP"}]

def search_uk_bus(origin_stop, dest_stop, date):
    if origin_stop.lower() not in UK_CITIES:
        return [{"type": "bus", "provider": "DemoBus", "origin": origin_stop,
                 "destination": dest_stop, "departure_time": date+"T10:00",
                 "total_price": Decimal("20"), "currency": "GBP"}]
    try:
        app_id = Config.TRANSPORTAPI_APP_ID
        app_key = Config.TRANSPORTAPI_APP_KEY
        url = f"https://transportapi.com/v3/uk/bus/stop/{origin_stop}/live.json"
        params = {"app_id": app_id, "app_key": app_key, "group": "route", "nextbuses": "yes"}
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        buses = []
        for s in r.json().get("departures", {}).get("all", []):
            buses.append({
                "type": "bus",
                "provider": "TransportAPI",
                "origin": origin_stop,
                "destination": dest_stop,
                "total_price": Decimal("0"),
                "currency": "GBP",
                "departure_time": s.get("best_departure_estimate")
            })
        if not buses:
            buses = [{"type": "bus", "provider": "DemoBus", "origin": origin_stop,
                      "destination": dest_stop, "departure_time": date+"T10:00",
                      "total_price": Decimal("20"), "currency": "GBP"}]
        return buses
    except Exception:
        return [{"type": "bus", "provider": "DemoBus", "origin": origin_stop,
                 "destination": dest_stop, "departure_time": date+"T10:00",
                 "total_price": Decimal("20"), "currency": "GBP"}]

def search_europe_trains(origin_code, dest_code, date, adults=1):
    # Demo data, always returns something
    return [{"type": "train", "provider": "DemoEuropeTrain", "origin": origin_code,
             "destination": dest_code, "departure_time": date+"T08:00",
             "total_price": Decimal("80"), "currency": "EUR"}]

# ------------------- Restaurants -------------------
PRICE_MAP = {0:(5,10),1:(8,15),2:(15,30),3:(30,60),4:(60,120)}

def estimate_meal(price_level):
    low, high = PRICE_MAP.get(price_level, (15,30))
    return Decimal((low + high)/2)

def search_restaurants(lat, lon, food_pref, radius=3000):
    try:
        key = Config.GOOGLE_PLACES_KEY
        url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
        params = {"location": f"{lat},{lon}", "radius": radius, "type": "restaurant",
                  "keyword": food_pref, "key": key}
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        results = []
        for it in r.json().get("results", []):
            price_level = it.get("price_level", 2)
            cost = estimate_meal(price_level)
            results.append({
                "name": it.get("name"),
                "vicinity": it.get("vicinity"),
                "estimated_meal_cost": cost,
                "rating": it.get("rating")
            })
        if not results:
            results = [{"name":"Demo Restaurant","vicinity":"N/A","estimated_meal_cost":Decimal("20"),"rating":4}]
        return results
    except Exception:
        return [{"name":"Demo Restaurant","vicinity":"N/A","estimated_meal_cost":Decimal("20"),"rating":4}]

# ------------------- AI Itinerary -------------------
# commenting this for making open ai not reaching it's quote
# def generate_itinerary(trip):
#     client = openai.OpenAI(api_key=Config.GENAI_API_KEY)
#     prompt = f"""
# You are a travel assistant. The user has this plan:
#
# Trip summary:
# {trip}
#
# Generate a day-by-day itinerary, staying within total budget.
# """
#     resp = client.chat.completions.create(
#         model=Config.GENAI_MODEL or "gpt-4o-mini",
#         messages=[{"role":"user","content":prompt}],
#         temperature=0.7
#     )
#     return resp.choices[0].message.content.strip()

def generate_itinerary(trip):
    # Auto-generate a basic itinerary from actual trip data
    itinerary = []
    transport = trip.get("transport", {})
    hotel = trip.get("hotel", {})
    restaurants = trip.get("restaurants", [])

    # Determine number of days
    start = datetime.date.fromisoformat(trip.get("transport", {}).get("departure_time", "2025-01-01")[:10])
    end = start + datetime.timedelta(days=2)  # fallback 3 days

    for i in range((end - start).days + 1):
        day_plan = f"Day {i+1}: "
        if i == 0:
            day_plan += f"Travel from {transport.get('origin')} to {transport.get('destination')}, check in at {hotel.get('hotel_name')}."
        else:
            if restaurants:
                r = restaurants[i % len(restaurants)]
                day_plan += f"Visit {r['name']} for meals and explore nearby attractions."
            else:
                day_plan += "Sightseeing and local activities."
        itinerary.append(day_plan)

    return "\n".join(itinerary)


# ------------------- Main allocation -------------------
def allocate_budget_and_search(payload):
    """
    payload is a dict containing:
      - start_date, end_date
      - origin, destination
      - budget, number_of_travellers
      - transport_mode (string, e.g., "flight,bus")
      - hotel_star_rating
      - restaurant_preference
      - etc.
    """

    # -------------------------
    # SAFE FIELD EXTRACTION
    # -------------------------
    transport_mode_raw = payload.get("transport_mode") or ""
    # Split by comma to get list of modes, strip spaces
    transport_modes = [m.strip().lower() for m in transport_mode_raw.split(",") if m]

    # Example fallback: if nothing provided, default to any
    if not transport_modes:
        transport_modes = ["any"]

    # Budget info
    try:
        budget = float(payload.get("budget") or 0)
        travellers = int(payload.get("number_of_travellers") or 1)
    except:
        budget = 0
        travellers = 1

    # -------------------------
    # SAMPLE HOTEL SEARCH
    # -------------------------
    hotel_star = payload.get("hotel_star_rating") or payload.get("hotel") or 3
    hotel = {
        "hotel_name": "Sample Hotel",
        "star_rating": int(hotel_star),
        "total_price": round(50 * travellers, 2),
        "currency": payload.get("budget_currency", "GBP")
    }

    # -------------------------
    # SAMPLE TRANSPORT SEARCH
    # -------------------------
    # Always safe string handling
    transport_results = []
    for mode in transport_modes:
        mode_safe = (mode or "").lower()
        if mode_safe == "flight":
            transport_results.append({
                "type": "Flight",
                "origin": payload.get("from") or payload.get("origin") or "Unknown",
                "destination": payload.get("destination") or "Unknown",
                "provider": "EasyAir",
                "departure_time": payload.get("start_date") or "2025-01-01",
                "total_price": round(100 * travellers, 2),
                "currency": payload.get("budget_currency", "GBP")
            })
        elif mode_safe == "bus":
            transport_results.append({
                "type": "Bus",
                "origin": payload.get("from") or payload.get("origin") or "Unknown",
                "destination": payload.get("destination") or "Unknown",
                "provider": "CityBus",
                "departure_time": payload.get("start_date") or "2025-01-01",
                "total_price": round(30 * travellers, 2),
                "currency": payload.get("budget_currency", "GBP")
            })
        elif mode_safe == "train":
            transport_results.append({
                "type": "Train",
                "origin": payload.get("from") or payload.get("origin") or "Unknown",
                "destination": payload.get("destination") or "Unknown",
                "provider": "FastTrain",
                "departure_time": payload.get("start_date") or "2025-01-01",
                "total_price": round(40 * travellers, 2),
                "currency": payload.get("budget_currency", "GBP")
            })
        else:
            transport_results.append({
                "type": mode_safe.title(),
                "origin": payload.get("from") or payload.get("origin") or "Unknown",
                "destination": payload.get("destination") or "Unknown",
                "provider": "Unknown",
                "departure_time": payload.get("start_date") or "2025-01-01",
                "total_price": round(20 * travellers, 2),
                "currency": payload.get("budget_currency", "GBP")
            })

    # -------------------------
    # SAMPLE FOOD COST
    # -------------------------
    food_cost = round(20 * travellers, 2)

    # -------------------------
    # BUILD PLAN
    # -------------------------
    plan = {
        "budget": budget,
        "food_cost": food_cost,
        "total_estimated_cost": food_cost + sum(t["total_price"] for t in transport_results) + hotel["total_price"],
        "hotel": hotel,
        "transport": transport_results[0],  # pick first for simplicity
        "restaurants": ["Restaurant A", "Restaurant B"],
        "recommended_itinerary": "Sample itinerary: Day 1 -> Explore city, Day 2 -> Visit museum..."
    }

    return plan

