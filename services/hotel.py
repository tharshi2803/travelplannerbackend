# services/hotel.py

from amadeus import Client, ResponseError
import requests
import os
from data import GOOGLE_MAPS_API_KEY, AMADEUS_API_KEY, AMADEUS_API_SECRET

amadeus = Client(
    client_id=os.getenv("AMADEUS_CLIENT_ID", AMADEUS_API_KEY),
    client_secret=os.getenv("AMADEUS_CLIENT_SECRET", AMADEUS_API_SECRET)
)

# Geocode city
def geocode_city(city_name):
    url = f"https://maps.googleapis.com/maps/api/geocode/json?address={city_name}&key={GOOGLE_MAPS_API_KEY}"
    res = requests.get(url).json()

    if res.get("status") != "OK" or not res.get("results"):
        print(f"❌ Geocoding failed: {res.get('status')} - {res.get('error_message')}")
        return None, None

    loc = res["results"][0]["geometry"]["location"]
    return loc["lat"], loc["lng"]

# Get hotels using v12 SDK
def get_hotels_by_location(city_name, max_hotels=5):
    lat, lng = geocode_city(city_name)
    if lat is None or lng is None:
        return []

    try:
        # Step 1: Get hotels near coordinates
        hotels_response = amadeus.reference_data.locations.hotels.by_geocode.get(
            latitude=lat,
            longitude=lng,
            radius=20
        )
        hotels_data = hotels_response.data

        results = []
        for hotel in hotels_data[:max_hotels]:
            hotel_id = hotel.get("hotelId")

            # Step 2: Get offers for each hotel
            offers_response = amadeus.shopping.hotel_offers_by_hotel.get(
                hotelId=hotel_id
            )
            offers = offers_response.data or []

            price_total = None
            if offers:
                price_total = offers[0].get("offers", [{}])[0].get("price", {}).get("total")

            results.append({
                "hotel_name": hotel.get("name"),
                "geo": hotel.get("geoCode"),
                "address": hotel.get("address", {}).get("lines", [""])[0],
                "city": hotel.get("address", {}).get("cityName"),
                "price_total": price_total,
                "offers": offers
            })

        return results

    except ResponseError as e:
        print("Amadeus error:", e)
        return []
