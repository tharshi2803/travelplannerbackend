import pytest
from app import app, db
from models import User
from unittest.mock import patch

# --------------------------
# FIXTURES
# --------------------------

@pytest.fixture
def client():
    # Use Flask test client
    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.drop_all()

@pytest.fixture
def test_user(client):
    # Create a test user
    user = User(username="testuser", email="test@example.com", password="pass123")
    db.session.add(user)
    db.session.commit()
    return user

# --------------------------
# TESTS
# --------------------------

def test_search_success(client, test_user):
    payload = {
        "user_id": test_user.user_id,
        "origin": "London",
        "destination": "Paris",
        "start_date": "2025-12-20",
        "end_date": "2025-12-25",
        "number_of_travellers": 2,
        "budget": 1000,
        "budget_currency": "GBP",
        "hotel_star_rating": 4,
        "restaurant_preference": "vegetarian",
        "travel_mode": ["bus", "train"]
    }

    # Patch the service function correctly
    with patch("services.allocate_budget_and_search") as mock_search:
        mock_search.return_value = {"flights": [], "hotels": [], "restaurants": []}
        response = client.post("/search", json=payload)

    assert response.status_code == 200
    data = response.get_json()
    assert "flights" in data
    assert "hotels" in data
    assert "restaurants" in data

def test_search_missing_optional(client, test_user):
    payload = {
        "user_id": test_user.user_id,
        "origin": "London",
        "destination": "Paris"
        # missing start_date, end_date, budget etc.
    }

    with patch("services.allocate_budget_and_search") as mock_search:
        mock_search.return_value = {"flights": [], "hotels": [], "restaurants": []}
        response = client.post("/search", json=payload)

    assert response.status_code == 200
    data = response.get_json()
    assert data["flights"] == []
    assert data["hotels"] == []
    assert data["restaurants"] == []

def test_search_invalid_user(client):
    # user_id does not exist
    payload = {
        "user_id": 9999,
        "origin": "London",
        "destination": "Paris"
    }

    with patch("services.allocate_budget_and_search") as mock_search:
        mock_search.return_value = {"flights": [], "hotels": [], "restaurants": []}
        response = client.post("/search", json=payload)

    # The endpoint should still return 200 and handle missing user gracefully
    assert response.status_code == 200
