# services/generative_ai.py

from openai import OpenAI
import os
import json
from data import GENAI_API_KEY

client = OpenAI(api_key=os.getenv("GENAI_API_KEY", GENAI_API_KEY))

def generate_travel_plan(destination, budget, travellers, num_days, food_pref, hotels, restaurants, attractions):
    prompt = f"""
    You are a travel planner AI.

    Destination: {destination}
    Budget: {budget}
    Travellers: {travellers}
    Days: {num_days}
    Food preference: {food_pref}

    Hotels: {hotels}
    Restaurants: {restaurants}
    Attractions: {attractions}

    Generate a JSON travel plan with keys:
    daily_plan, recommended_hotels, recommended_restaurants, recommended_transport, recommended_places
    Only return JSON.
    """

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4
        )
        text = response.choices[0].message.content
        return json.loads(text)
    except Exception as e:
        print("AI Error:", e)
        return {
            "daily_plan": [],
            "recommended_hotels": hotels[:2] if isinstance(hotels, list) else [],
            "recommended_restaurants": restaurants[:2] if isinstance(restaurants, list) else [],
            "recommended_transport": ["Bus", "Taxi"],
            "recommended_places": attractions[:2] if isinstance(attractions, list) else []
        }
