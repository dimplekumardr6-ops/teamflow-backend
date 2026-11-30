
# ============================================================
# IMPORTS
# ============================================================

from app.models import Team, Project,TeamMembership


# ============================================================
# 1. CREATE TEAM - POST
# ============================================================

# Test 1: Successfully create team and assign creator as Manager

def test_create_team(client, test_db, test_user, auth_headers):

    team_data = {
        "name": "Python Team",
        "description": "Backend developers"
    }

    # Step 1: Send POST request
    response = client.post(
        "/teams/",
        json=team_data,
        headers=auth_headers
    )

    # Step 2: Verify team creation
    assert response.status_code == 201
    assert response.json()["name"] == "Python Team"
    assert response.json()["description"] == "Backend developers"

    # Step 3: Check creator's membership
    membership = test_db.query(TeamMembership).filter(
        TeamMembership.user_id == test_user.id,
        TeamMembership.team_id == response.json()["id"]
    ).first()

    # Step 4: Verify creator became Manager
    assert membership is not None
    assert membership.member_role == "Manager"

# Test 2: Create team with duplicate name

def test_create_team_duplicate_name(client, test_user, auth_headers):

    team_data = {
        "name": "Python Team",
        "description": "Backend developers"
    }

    # Step 1: Create the team first
    response1 = client.post(
        "/teams/",
        json=team_data,
        headers=auth_headers
    )

    # Step 2: Try creating another team with the same name
    response2 = client.post(
        "/teams/",
        json=team_data,
        headers=auth_headers
    )

    # Step 3: Verify responses
    assert response1.status_code == 201
    assert response2.status_code == 409
    assert response2.json()["detail"] == "Team name already exists"

# ============================================================
# 2. GET ALL TEAMS - PAGINATION
# ============================================================

# Test 3: Get teams using skip and limit

def test_get_teams_pagination(client, test_db, auth_headers):

    # Step 1: Create sample teams
    teams = [
        Team(name="Python Team"),
        Team(name="Java Team"),
        Team(name="React Team"),
        Team(name="Django Team"),
        Team(name="FastAPI Team")
    ]

    test_db.add_all(teams)
    test_db.commit()

    # Step 2: Request only the first two teams
    response = client.get(
        "/teams/?skip=0&limit=2",
        headers=auth_headers
    )

    # Step 3: Verify response
    assert response.status_code == 200
    assert len(response.json()) == 2

# Test 4: Get teams using skip functionality
def test_get_teams_skip(client, test_db, auth_headers):
    teams = [
        Team(name="Python Team"),
        Team(name="Java Team"),
        Team(name="React Team"),
        Team(name="Django Team"),
        Team(name="FastAPI Team")
    ]

    test_db.add_all(teams)
    test_db.commit()

    response = client.get(
        "/teams/?skip=2&limit=2",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert response.json()[0]["name"] == "React Team"
    assert response.json()[1]["name"] == "Django Team"

# Test 5: Filter teams by name
def test_get_teams_filter_by_name(client, test_db, auth_headers):
    teams = [
        Team(name="Python Team"),
        Team(name="Java Team"),
        Team(name="React Team"),
        Team(name="Python Developers")
    ]

    test_db.add_all(teams)
    test_db.commit()

    response = client.get(
        "/teams/?search=Python",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2

    team_names = [team["name"] for team in response.json()]

    assert "Python Team" in team_names
    assert "Python Developers" in team_names

# Test 6: Get teams with no matching search results
def test_get_teams_filter_no_results(client, test_db, auth_headers):
    teams = [
        Team(name="Python Team"),
        Team(name="Java Team"),
        Team(name="React Team")
    ]

    test_db.add_all(teams)
    test_db.commit()

    response = client.get(
        "/teams/?search=Angular",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == []

# ============================================================
# 3. GET ALL TEAMS - SORTING
# ============================================================

# Test 7: Sort teams by name in ascending order
def test_get_teams_sort_ascending(client, test_db, auth_headers):
    teams = [
        Team(name="Python Team"),
        Team(name="Java Team"),
        Team(name="React Team")
    ]
    test_db.add_all(teams)
    test_db.commit()

    response = client.get(
        "/teams/?sort_by=name&order=asc",
        headers=auth_headers
    )

    assert response.status_code == 200
    names = [team["name"] for team in response.json()]
    assert names == ["Java Team", "Python Team", "React Team"]


# Test 8: Sort teams by name in descending order
def test_get_teams_sort_descending(client, test_db, auth_headers):
    teams = [
        Team(name="Python Team"),
        Team(name="Java Team"),
        Team(name="React Team")
    ]
    test_db.add_all(teams)
    test_db.commit()

    response = client.get(
        "/teams/?sort_by=name&order=desc",
        headers=auth_headers
    )

    assert response.status_code == 200
    names = [team["name"] for team in response.json()]
    assert names == ["React Team", "Python Team", "Java Team"]

# ============================================================
# 4. GET ALL TEAMS - INVALID PARAMETERS
# ============================================================

# Test 9: Invalid sort field
def test_get_teams_invalid_sort_field(client, auth_headers):
    response = client.get(
        "/teams/?sort_by=description",
        headers=auth_headers
    )

    assert response.status_code == 400


# Test 10: Invalid sort order
def test_get_teams_invalid_sort_order(client, auth_headers):
    response = client.get(
        "/teams/?sort_by=name&order=random",
        headers=auth_headers
    )

    assert response.status_code == 400


# Test 11: Invalid skip value
def test_get_teams_invalid_skip(client, auth_headers):
    response = client.get(
        "/teams/?skip=-1",
        headers=auth_headers
    )

    assert response.status_code == 422


# Test 12: Invalid limit value
def test_get_teams_invalid_limit(client, auth_headers):
    response = client.get(
        "/teams/?limit=0",
        headers=auth_headers
    )

    assert response.status_code == 422

    
# ============================================================
# 5. GET TEAM BY ID
# ============================================================

# Test 13: Successfully get a team as a member
def test_get_team_by_id_success(client, test_db, test_user, auth_headers):
    team = Team(name="Python Team")
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    )
    test_db.add(membership)
    test_db.commit()

    response = client.get(
        f"/teams/{team.id}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Python Team"


# Test 14: Non-member cannot get team details
def test_get_team_by_id_non_member(client, test_db, auth_headers):
    team = Team(name="Python Team")
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    response = client.get(
        f"/teams/{team.id}",
        headers=auth_headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "You are not a member of this team"


# Test 15: Get a team that does not exist
def test_get_team_by_id_not_found(client, auth_headers):
    response = client.get(
        "/teams/99999",
        headers=auth_headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Team not found"

# ============================================================
# 6. UPDATE TEAM - PUT
# ============================================================

# Test 16: Manager successfully updates a team
def test_update_team_manager_success(client, test_db, test_user, auth_headers):
    team = Team(name="Python Team", description="Old description")
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    )
    test_db.add(membership)
    test_db.commit()

    response = client.put(
        f"/teams/{team.id}",
        json={
            "name": "Advanced Python Team",
            "description": "Updated description"
        },
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Advanced Python Team"
    assert response.json()["description"] == "Updated description"


# Test 17: Admin cannot update a team
def test_update_team_admin_forbidden(client, test_db, test_user, auth_headers):
    team = Team(name="Python Team")
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    test_db.add(TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Admin"
    ))
    test_db.commit()

    response = client.put(
        f"/teams/{team.id}",
        json={"name": "Updated Team", "description": "Updated"},
        headers=auth_headers
    )

    assert response.status_code == 403


# Test 18: Employee cannot update a team
def test_update_team_employee_forbidden(client, test_db, test_user, auth_headers):
    team = Team(name="Python Team")
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    test_db.add(TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Employee"
    ))
    test_db.commit()

    response = client.put(
        f"/teams/{team.id}",
        json={"name": "Updated Team", "description": "Updated"},
        headers=auth_headers
    )

    assert response.status_code == 403


# Test 19: Non-member cannot update a team
def test_update_team_non_member_forbidden(client, test_db, auth_headers):
    team = Team(name="Python Team")
    test_db.add(team)
    test_db.commit()

    response = client.put(
        f"/teams/{team.id}",
        json={"name": "Updated Team", "description": "Updated"},
        headers=auth_headers
    )

    assert response.status_code == 403


# Test 20: Update a team that does not exist
def test_update_team_not_found(client, auth_headers):
    response = client.put(
        "/teams/99999",
        json={"name": "Updated Team", "description": "Updated"},
        headers=auth_headers
    )

    assert response.status_code == 404


# Test 21: Manager cannot update a team with a duplicate name
def test_update_team_duplicate_name(client, test_db, test_user, auth_headers):
    team1 = Team(name="Python Team")
    team2 = Team(name="Java Team")
    test_db.add_all([team1, team2])
    test_db.commit()
    test_db.refresh(team1)

    test_db.add(TeamMembership(
        user_id=test_user.id,
        team_id=team1.id,
        member_role="Manager"
    ))
    test_db.commit()

    response = client.put(
        f"/teams/{team1.id}",
        json={"name": "Java Team", "description": "Updated"},
        headers=auth_headers
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Team name already exists"

# ============================================================
# 7. PARTIAL UPDATE TEAM - PATCH
# ============================================================

# Test 22: Manager successfully updates only the team name
def test_patch_team_manager_success(client, test_db, test_user, auth_headers):
    team = Team(name="Python Team", description="Original description")
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    test_db.add(TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    ))
    test_db.commit()

    response = client.patch(
        f"/teams/{team.id}",
        json={"name": "Advanced Python Team"},
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Advanced Python Team"
    assert response.json()["description"] == "Original description"


# Test 23: Admin cannot partially update a team
def test_patch_team_admin_forbidden(client, test_db, test_user, auth_headers):
    team = Team(name="Python Team")
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    test_db.add(TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Admin"
    ))
    test_db.commit()

    response = client.patch(
        f"/teams/{team.id}",
        json={"name": "Updated Team"},
        headers=auth_headers
    )

    assert response.status_code == 403


# Test 24: Employee cannot partially update a team
def test_patch_team_employee_forbidden(client, test_db, test_user, auth_headers):
    team = Team(name="Python Team")
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    test_db.add(TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Employee"
    ))
    test_db.commit()

    response = client.patch(
        f"/teams/{team.id}",
        json={"name": "Updated Team"},
        headers=auth_headers
    )

    assert response.status_code == 403


# Test 25: Non-member cannot partially update a team
def test_patch_team_non_member_forbidden(client, test_db, auth_headers):
    team = Team(name="Python Team")
    test_db.add(team)
    test_db.commit()

    response = client.patch(
        f"/teams/{team.id}",
        json={"name": "Updated Team"},
        headers=auth_headers
    )

    assert response.status_code == 403


# Test 26: Partially update a team that does not exist
def test_patch_team_not_found(client, auth_headers):
    response = client.patch(
        "/teams/99999",
        json={"name": "Updated Team"},
        headers=auth_headers
    )

    assert response.status_code == 404


# Test 27: PATCH with an empty request body
def test_patch_team_empty_data(client, test_db, test_user, auth_headers):
    team = Team(name="Python Team")
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    test_db.add(TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    ))
    test_db.commit()

    response = client.patch(
        f"/teams/{team.id}",
        json={},
        headers=auth_headers
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "At least one field must be provided"


# Test 28: Manager cannot PATCH a team with a duplicate name
def test_patch_team_duplicate_name(client, test_db, test_user, auth_headers):
    team1 = Team(name="Python Team")
    team2 = Team(name="Java Team")
    test_db.add_all([team1, team2])
    test_db.commit()
    test_db.refresh(team1)

    test_db.add(TeamMembership(
        user_id=test_user.id,
        team_id=team1.id,
        member_role="Manager"
    ))
    test_db.commit()

    response = client.patch(
        f"/teams/{team1.id}",
        json={"name": "Java Team"},
        headers=auth_headers
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Team name already exists"

# ============================================================
# 8. DELETE TEAM
# ============================================================

# Test 29: Manager successfully deletes a team and its memberships
def test_delete_team_manager_success(client, test_db, test_user, auth_headers):
    team = Team(name="Python Team")
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    )
    test_db.add(membership)
    test_db.commit()

    response = client.delete(
        f"/teams/{team.id}",
        headers=auth_headers
    )

    assert response.status_code == 204

    deleted_team = test_db.query(Team).filter(
        Team.id == team.id
    ).first()

    deleted_membership = test_db.query(TeamMembership).filter(
        TeamMembership.team_id == team.id
    ).first()

    assert deleted_team is None
    assert deleted_membership is None


# Test 30: Admin cannot delete a team
def test_delete_team_admin_forbidden(client, test_db, test_user, auth_headers):
    team = Team(name="Python Team")
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    test_db.add(TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Admin"
    ))
    test_db.commit()

    response = client.delete(
        f"/teams/{team.id}",
        headers=auth_headers
    )

    assert response.status_code == 403


# Test 31: Employee cannot delete a team
def test_delete_team_employee_forbidden(client, test_db, test_user, auth_headers):
    team = Team(name="Python Team")
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    test_db.add(TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Employee"
    ))
    test_db.commit()

    response = client.delete(
        f"/teams/{team.id}",
        headers=auth_headers
    )

    assert response.status_code == 403


# Test 32: Non-member cannot delete a team
def test_delete_team_non_member_forbidden(client, test_db, auth_headers):
    team = Team(name="Python Team")
    test_db.add(team)
    test_db.commit()

    response = client.delete(
        f"/teams/{team.id}",
        headers=auth_headers
    )

    assert response.status_code == 403


# Test 33: Delete a team that does not exist
def test_delete_team_not_found(client, auth_headers):
    response = client.delete(
        "/teams/99999",
        headers=auth_headers
    )

    assert response.status_code == 404