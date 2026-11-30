from sqlalchemy import select
import pytest

from app.models.user import User
from app.core.security import verify_password


def test_register_user_success(client, test_db):

    # Request data
    payload = {
        "name": "John",
        "email": "john@example.com",
        "password": "Hello@123"
    }

    # Send POST request
    response = client.post("/auth/register", json=payload)

    # Check response status
    assert response.status_code == 201

    # Check response data
    data = response.json()

    assert data["name"] == "John"
    assert data["email"] == "john@example.com"
    assert "hashed_password" not in data

    # Verify user exists in database
    user = test_db.execute(
        select(User).where(User.email == "john@example.com")
    ).scalar_one_or_none()

    assert user is not None

    # Verify password was hashed correctly
    assert user.hashed_password != payload["password"]
    assert verify_password(payload["password"], user.hashed_password)


def test_register_duplicate_email(client):

    payload = {
        "name": "John",
        "email": "john@example.com",
        "password": "Hello@123"
    }

    # First registration
    response1 = client.post("/auth/register", json=payload)

    assert response1.status_code == 201

    # Second registration with the same email
    response2 = client.post("/auth/register", json=payload)

    assert response2.status_code == 400
    assert response2.json()["detail"] == "Email already registered"

def test_register_invalid_password(client):

    payload = {
        "name": "John",
        "email": "john@example.com",
        "password": "hello123"
    }

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 422



#This tells pytest to execute the same test function multiple times using different values.
@pytest.mark.parametrize("password", [
    "hello123",    # No uppercase or special character
    "HELLO@123",   # No lowercase
    "Hello@abc",   # No number
    "Hello1234"    # No special character
])
def test_register_invalid_passwords(client, password):

    payload = {
        "name": "John",
        "email": "john@example.com",
        "password": password
    }

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 422

def test_password_is_stored_as_hash(client, test_db):

    payload = {
        "name": "John",
        "email": "john@example.com",
        "password": "Hello@123"
    }

    # Register user
    response = client.post("/auth/register", json=payload)

    assert response.status_code == 201

    # Fetch user from test database
    user = test_db.execute(
        select(User).where(User.email == payload["email"])
    ).scalar_one_or_none()

    # Check that the password is not stored as plain text
    assert user.hashed_password != payload["password"]

    # Verify the original password matches the stored hash
    assert verify_password(
        payload["password"],
        user.hashed_password
    )
