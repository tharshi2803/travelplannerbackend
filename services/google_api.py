# services/places.py
import requests
from data import GOOGLE_MAPS_API_KEY

def get_restaurants(city_name, food_pref=None, max_results=5):
    query = f"{food_pref or 'restaurant'} in {city_name}"
    url = f"https://maps.googleapis.com/maps/api/place/textsearch/json?query={query}&key={GOOGLE_MAPS_API_KEY}"
    res = requests.get(url).json()

    results = []
    for place in res.get("results", [])[:max_results]:
        results.append({
            "name": place.get("name"),
            "address": place.get("formatted_address"),
            "rating": place.get("rating"),
            "place_id": place.get("place_id")
        })
    return results

def get_attractions(city_name, max_results=5):
    query = f"attractions in {city_name}"
    url = f"https://maps.googleapis.com/maps/api/place/textsearch/json?query={query}&key={GOOGLE_MAPS_API_KEY}"
    res = requests.get(url).json()

    results = []
    for place in res.get("results", [])[:max_results]:
        results.append({
            "name": place.get("name"),
            "address": place.get("formatted_address"),
            "rating": place.get("rating"),
            "place_id": place.get("place_id")
        })
    return results
