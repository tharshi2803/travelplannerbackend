def test_login_success(client):
    # First, register a user
    client.post("/register", json={
        "username": "loginuser",
        "email": "loginuser@example.com",
        "password": "password123"
    })

    response = client.post("/login", json={
        "username": "loginuser",
        "password": "password123"
    })
    assert response.status_code == 200
    data = response.get_json()
    assert data["message"] == "Login successful"
    assert "user_id" in data


def test_login_invalid_password(client):
    # Register user
    client.post("/register", json={
        "username": "user2",
        "email": "user2@example.com",
        "password": "correctpass"
    })
    # Attempt login with wrong password
    response = client.post("/login", json={
        "username": "user2",
        "password": "wrongpass"
    })
    assert response.status_code == 401
    data = response.get_json()
    assert data["error"] == "Invalid credentials"


def test_login_missing_fields(client):
    response = client.post("/login", json={"username": "abc"})
    assert response.status_code == 400
    data = response.get_json()
    assert "error" in data
