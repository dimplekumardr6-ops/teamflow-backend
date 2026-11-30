import pytest

from app.models.user import User
from app.core.security import hash_password, verify_password
# ============================================================
# 1. GET ALL USERS
# ============================================================

# Test 1: Get authenticated user's own record
def test_get_all_users(client, test_user, auth_headers):
    response = client.get(
        "/users/",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == test_user.id


# Test 2: Get all users without authentication
def test_get_all_users_no_token(client):
    response = client.get("/users/")
    assert response.status_code == 401


# Test 3: Get all users with invalid token
def test_get_all_users_invalid_token(client):
    response = client.get(
        "/users/",
        headers={"Authorization": "Bearer invalid_token"}
    )
    assert response.status_code == 401

# ============================================================
# 2. GET USER BY ID
# ============================================================

# Test 4: Get own user details
def test_get_user_by_id(client, test_user, auth_headers):
    response = client.get(
        f"/users/{test_user.id}",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == test_user.id
    assert data["name"] == "Rahul kumar"
    assert data["email"] == "rahul_test@gmail.com"


# Test 5: Cannot access another user's profile
def test_get_other_user_forbidden(client, test_db, test_user, auth_headers):
    other_user = User(
        name="Another User",
        email="another@example.com",
        hashed_password=hash_password("OtherPassword123")
    )
    test_db.add(other_user)
    test_db.commit()
    test_db.refresh(other_user)

    response = client.get(
        f"/users/{other_user.id}",
        headers=auth_headers
    )

    assert response.status_code == 403


# Test 6: Get user without authentication
def test_get_user_no_token(client, test_user):
    response = client.get(f"/users/{test_user.id}")
    assert response.status_code == 401


# Test 7: Get user with invalid token
def test_get_user_invalid_token(client, test_user):
    response = client.get(
        f"/users/{test_user.id}",
        headers={"Authorization": "Bearer invalid_token"}
    )
    assert response.status_code == 401

# ============================================================
# 3. PUT - UPDATE COMPLETE USER
# ============================================================

# Test 8: Successfully update own profile
def test_update_user(client, test_user, auth_headers):
    response = client.put(
        f"/users/{test_user.id}",
        json={
            "name": "Rahul Kumar",
            "email": "rahulkumar@gmail.com"
        },
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == test_user.id
    assert data["name"] == "Rahul Kumar"
    assert data["email"] == "rahulkumar@gmail.com"


# Test 9: Cannot update another user's profile
def test_update_other_user_forbidden(client, test_db, auth_headers):
    other_user = User(
        name="Another User",
        email="another@example.com",
        hashed_password=hash_password("OtherPassword123")
    )
    test_db.add(other_user)
    test_db.commit()
    test_db.refresh(other_user)

    response = client.put(
        f"/users/{other_user.id}",
        json={
            "name": "Changed Name",
            "email": "changed@example.com"
        },
        headers=auth_headers
    )

    assert response.status_code == 403


# Test 10: Update using duplicate email
def test_update_user_duplicate_email(client, test_db, test_user, auth_headers):
    other_user = User(
        name="Another User",
        email="existing@example.com",
        hashed_password=hash_password("OtherPassword123")
    )
    test_db.add(other_user)
    test_db.commit()

    response = client.put(
        f"/users/{test_user.id}",
        json={
            "name": "Rahul Kumar",
            "email": "existing@example.com"
        },
        headers=auth_headers
    )

    assert response.status_code == 409


# Test 11: Update user without authentication
def test_update_user_no_token(client, test_user):
    response = client.put(
        f"/users/{test_user.id}",
        json={
            "name": "Rahul Kumar",
            "email": "updated@example.com"
        }
    )

    assert response.status_code == 401

# ============================================================
# 4. PATCH - PARTIAL USER UPDATE
# ============================================================

# Test 12: Successfully update one field
def test_patch_user(client, test_user, auth_headers):
    response = client.patch(
        f"/users/{test_user.id}",
        json={"email": "rahul_updated@gmail.com"},
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == test_user.id
    assert data["name"] == "Rahul kumar"
    assert data["email"] == "rahul_updated@gmail.com"


# Test 13: PATCH with empty data
def test_patch_user_empty_data(client, test_user, auth_headers):
    response = client.patch(
        f"/users/{test_user.id}",
        json={},
        headers=auth_headers
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "No fields provided for update"


# Test 14: Cannot PATCH another user's profile
def test_patch_other_user_forbidden(client, test_db, auth_headers):
    other_user = User(
        name="Another User",
        email="another@example.com",
        hashed_password=hash_password("OtherPassword123")
    )
    test_db.add(other_user)
    test_db.commit()
    test_db.refresh(other_user)

    response = client.patch(
        f"/users/{other_user.id}",
        json={"name": "Changed Name"},
        headers=auth_headers
    )

    assert response.status_code == 403


# Test 15: PATCH with duplicate email
def test_patch_user_duplicate_email(client, test_db, test_user, auth_headers):
    other_user = User(
        name="Another User",
        email="existing@example.com",
        hashed_password=hash_password("OtherPassword123")
    )
    test_db.add(other_user)
    test_db.commit()

    response = client.patch(
        f"/users/{test_user.id}",
        json={"email": "existing@example.com"},
        headers=auth_headers
    )

    assert response.status_code == 409


# Test 16: PATCH without authentication
def test_patch_user_no_token(client, test_user):
    response = client.patch(
        f"/users/{test_user.id}",
        json={"name": "Changed Name"}
    )

    assert response.status_code == 401

# ============================================================
# 5. DELETE USER
# ============================================================

# Test 17: Successfully delete own account
def test_delete_user(client, test_db, test_user, auth_headers):
    user_id = test_user.id

    response = client.delete(
        f"/users/{user_id}",
        headers=auth_headers
    )

    assert response.status_code == 204
    assert response.content == b""

    deleted_user = test_db.query(User).filter(
        User.id == user_id
    ).first()

    assert deleted_user is None


# Test 18: Cannot delete another user's account
def test_delete_other_user_forbidden(client, test_db, auth_headers):
    other_user = User(
        name="Another User",
        email="another@example.com",
        hashed_password=hash_password("OtherPassword123")
    )
    test_db.add(other_user)
    test_db.commit()
    test_db.refresh(other_user)

    response = client.delete(
        f"/users/{other_user.id}",
        headers=auth_headers
    )

    assert response.status_code == 403


# Test 19: Delete user without authentication
def test_delete_user_no_token(client, test_user):
    response = client.delete(f"/users/{test_user.id}")
    assert response.status_code == 401

# ============================================================
# 6. PAGINATION, FILTERING AND SORTING
# ============================================================

# Test 20: Get own user using default pagination
def test_user_pagination_default(client, test_user, auth_headers):
    response = client.get(
        "/users/pagination",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == test_user.id


# Test 21: Filter own user by name
def test_user_pagination_name_filter(client, test_user, auth_headers):
    response = client.get(
        "/users/pagination?name=Rahul",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == test_user.id


# Test 22: Filter own user by email
def test_user_pagination_email_filter(client, test_user, auth_headers):
    response = client.get(
        "/users/pagination?email=rahul_test",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


# Test 23: Pagination with no matching name
def test_user_pagination_no_matching_name(client, auth_headers):
    response = client.get(
        "/users/pagination?name=UnknownName",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == []


# Test 24: Invalid page number
def test_user_pagination_invalid_page(client, auth_headers):
    response = client.get(
        "/users/pagination?page=0",
        headers=auth_headers
    )

    assert response.status_code == 422


# Test 25: Invalid limit
def test_user_pagination_invalid_limit(client, auth_headers):
    response = client.get(
        "/users/pagination?limit=0",
        headers=auth_headers
    )

    assert response.status_code == 422

# ============================================================
# 7. SEARCH USERS
# ============================================================

# Test 26: Search own user by name
def test_search_user_success(client, test_user, auth_headers):
    response = client.get(
        "/users/search?name=Rahul",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == test_user.id


# Test 27: Search with no matching name
def test_search_user_no_results(client, auth_headers):
    response = client.get(
        "/users/search?name=UnknownName",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == []


# Test 28: Search without authentication
def test_search_user_no_token(client):
    response = client.get("/users/search?name=Rahul")
    assert response.status_code == 401

# ============================================================
# 8. CHANGE PASSWORD
# ============================================================

# Test 29: Successfully change password
def test_change_password(
    client,
    test_db,
    test_user,
    auth_headers,
    current_test_password,
    new_test_password
):
    response = client.patch(
        "/users/me/password",
        json={
            "current_password": current_test_password,
            "new_password": new_test_password
        },
        headers=auth_headers
    )
    print("Status:", response.status_code)
    print("Response:", response.json())

    assert response.status_code == 200
    assert response.json()["message"] == "Password updated successfully"

    test_db.refresh(test_user)

    assert verify_password(
        new_test_password,
        test_user.hashed_password
    )


# Test 30: Change password with incorrect current password
def test_change_password_wrong_current_password(
    client,
    auth_headers,
    new_test_password
):
    response = client.patch(
        "/users/me/password",
        json={
            "current_password": "WrongPassword123",
            "new_password": new_test_password
        },
        headers=auth_headers
    )
    print("Status:", response.status_code)
    print("Response:", response.json())

    assert response.status_code == 400
    assert response.json()["detail"] == "Current password is incorrect"


# Test 31: New password cannot be the same as current password
def test_change_password_same_password(
    client,
    auth_headers,
    current_test_password
):
    response = client.patch(
        "/users/me/password",
        json={
            "current_password": current_test_password,
            "new_password": current_test_password
        },
        headers=auth_headers
    )
    
    assert response.status_code == 400
    assert response.json()["detail"] == "New password must be different"


# Test 32: Change password without authentication
def test_change_password_no_token(
    client,
    current_test_password,
    new_test_password
):
    response = client.patch(
        "/users/me/password",
        json={
            "current_password": current_test_password,
            "new_password": new_test_password
        }
    )

    assert response.status_code == 401