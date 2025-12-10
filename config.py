import os

class Config:
    DEBUG = True

    # Amadeus API
    AMADEUS_BASE = "https://test.api.amadeus.com"
    AMADEUS_CLIENT_ID = os.environ.get("AMADEUS_CLIENT_ID", "")
    AMADEUS_CLIENT_SECRET = os.environ.get("AMADEUS_CLIENT_SECRET", "")

    # Google Places API
    GOOGLE_PLACES_KEY = os.environ.get("GOOGLE_PLACES_KEY", "")

    # Generative AI
    GENAI_API_KEY = os.environ.get("GENAI_API_KEY", "")
    GENAI_MODEL = "gpt-4o-mini"

    DEFAULT_CURRENCY = "GBP"

    TRANSPORTAPI_APP_ID = ""
    TRANSPORTAPI_APP_KEY = ""


