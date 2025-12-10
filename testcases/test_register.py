def test_register_success(client):
    payload = {
        "username": "testuser",
        "email": "testuser@example.com",
        "password": "password123"
    }
    response = client.post("/register", json=payload)
    assert response.status_code == 201
    data = response.get_json()
    assert data["message"] == "User registered successfully"


def test_register_missing_fields(client):
    payload = {"username": "user2"}
    response = client.post("/register", json=payload)
    assert response.status_code == 400
    data = response.get_json()
    assert "error" in data


def test_register_duplicate_username(client):
    # First user
    client.post("/register", json={
        "username": "dupuser",
        "email": "dup@example.com",
        "password": "pass"
    })
    # Try registering again with same username
    response = client.post("/register", json={
        "username": "dupuser",
        "email": "dup2@example.com",
        "password": "pass"
    })
    assert response.status_code == 400
    data = response.get_json()
    assert data["error"] == "Username already exists"
