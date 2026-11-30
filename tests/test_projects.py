from app.models import Project,Team,TeamMembership
# ============================================================
# TEST 1: MANAGER CREATES A PROJECT SUCCESSFULLY
# Expected HTTP status: 201 Created
# ============================================================

def test_create_project_success(
    client,
    auth_headers,
    manager_membership,
    test_team
):
    # Arrange: Prepare project request data
    project_data = {
        "name": "TeamFlow Backend",
        "description": "Backend development project",
        "team_id": test_team.id
    }

    # Act: Send an authenticated POST request
    response = client.post(
        "/projects/",
        json=project_data,
        headers=auth_headers
    )

    # Assert: Verify successful project creation
    assert response.status_code == 201

    # Convert the JSON response into a Python dictionary
    data = response.json()

    # Verify the returned project details
    assert data["name"] == "TeamFlow Backend"
    assert data["description"] == "Backend development project"
    assert data["team_id"] == test_team.id

    # Verify the project belongs to the authenticated user
    assert data["created_by_name"] == "Rahul kumar"

    # Verify the new project is active
    assert data["active_status"] == "Active"

    # Verify the default progress status
    assert data["status"] == "Created"


# ============================================================
# TEST 2: CREATE PROJECT WITH NON-EXISTING TEAM
# Expected HTTP status: 404 Not Found
# ============================================================

def test_create_project_team_not_found(
    client,
    auth_headers,
):
    # Prepare project data with a non-existing team ID
    project_data = {
        "name": "TeamFlow Backend",
        "description": "Backend development project",
        "team_id": 99999
    }

    # Send POST request to create the project
    response = client.post(
        "/projects/",
        json=project_data,
        headers=auth_headers
    )

    # Verify that the API returns 404
    assert response.status_code == 404

    # Verify the error message
    assert response.json()["detail"] == "Team not found"



# ============================================================
# TEST 3: NON-MEMBER TRIES TO CREATE A PROJECT
# Expected HTTP status: 403 Forbidden
# ============================================================

def test_create_project_non_member(
    client,
    auth_headers,
    test_team
):
    # Prepare project data using an existing team ID
    project_data = {
        "name": "TeamFlow Backend",
        "description": "Backend development project",
        "team_id": test_team.id
    }

    # Send POST request without creating team membership
    response = client.post(
        "/projects/",
        json=project_data,
        headers=auth_headers
    )

    # Verify that the API rejects the request
    assert response.status_code == 403

    # Verify the error message
    assert response.json()["detail"] == "You are not a member of this team"


# ============================================================
# TEST 4: EMPLOYEE TRIES TO CREATE A PROJECT
# Expected HTTP status: 403 Forbidden
# ============================================================

def test_create_project_employee_forbidden(
    client,
    auth_headers,
    employee_membership
):
    # Prepare project request data
    project_data = {
        "name": "TeamFlow Backend",
        "description": "Backend development project",
        "team_id": employee_membership.team_id
    }

    # Send authenticated POST request
    response = client.post(
        "/projects/",
        json=project_data,
        headers=auth_headers
    )

    # Verify that the API rejects the Employee
    assert response.status_code == 403

    # Verify the authorization error message
    assert response.json()["detail"] == "Only Manager can create projects"


def test_create_project_admin_forbidden(
    client, auth_headers, admin_membership
):
    project_data = {
        "name": "TeamFlow Backend",
        "description": "Backend development project",
        "team_id": admin_membership.team_id
    }

    response = client.post(
        "/projects/",
        json=project_data,
        headers=auth_headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Only Manager can create projects"


def test_create_project_limit_exceeded(
    client, auth_headers, manager_membership, test_team, test_db
):
    # Create 5 existing active projects
    for i in range(1, 6):
        project = Project(
            name=f"Existing Project {i}",
            description="Test project",
            team_id=test_team.id,
            created_by=manager_membership.user_id,
            status="Created",
            is_archived=False
        )

        test_db.add(project)

    test_db.commit()

    # Try to create the sixth project
    project_data = {
        "name": "Sixth Project",
        "description": "This project should not be created",
        "team_id": test_team.id
    }

    response = client.post(
        "/projects/",
        json=project_data,
        headers=auth_headers
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Team has reached the maximum active project limit"


def test_create_project_duplicate_name(
    client, auth_headers, manager_membership, test_team, test_db
):
    # Create an existing project
    existing_project = Project(
        name="TeamFlow Backend",
        description="Existing project",
        team_id=test_team.id,
        created_by=manager_membership.user_id,
        status="Created",
        is_archived=False
    )

    test_db.add(existing_project)
    test_db.commit()

    # Try to create another project with the same name
    project_data = {
        "name": "TeamFlow Backend",
        "description": "Duplicate project",
        "team_id": test_team.id
    }

    response = client.post(
        "/projects/",
        json=project_data,
        headers=auth_headers
    )

    assert response.status_code == 400


#Test 8: Same project name in a different team
def test_create_project_same_name_different_team(
    client, auth_headers, test_db, test_user,
    test_team, manager_membership
):
    # Create a second team
    second_team = Team(
        name="QA Team",
        description="Quality Assurance Team"
    )
    test_db.add(second_team)
    test_db.commit()
    test_db.refresh(second_team)

    # Make the same user a Manager in the second team
    second_membership = TeamMembership(
        user_id=test_user.id,
        team_id=second_team.id,
        member_role="Manager",
        designation="Team Lead"
    )
    test_db.add(second_membership)

    # Create an existing project in the first team
    existing_project = Project(
        name="TeamFlow Backend",
        description="Existing project",
        team_id=test_team.id,
        created_by=test_user.id,
        status="Created",
        is_archived=False
    )
    test_db.add(existing_project)
    test_db.commit()

    # Create a project with the same name in the second team
    project_data = {
        "name": "TeamFlow Backend",
        "description": "Project for QA team",
        "team_id": second_team.id
    }

    response = client.post(
        "/projects/",
        json=project_data,
        headers=auth_headers
    )

    assert response.status_code == 201
    assert response.json()["name"] == "TeamFlow Backend"
    assert response.json()["team_id"] == second_team.id

#Test 9: Create project with a missing required field

def test_create_project_missing_name(
    client, auth_headers, manager_membership
):
    project_data = {
        "description": "Backend development project",
        "team_id": manager_membership.team_id
    }

    response = client.post(
        "/projects/",
        json=project_data,
        headers=auth_headers
    )

    assert response.status_code == 422

#Test 10: Create project with an invalid team_id

def test_create_project_invalid_team_id(client, auth_headers):
    project_data = {
        "name": "TeamFlow Backend",
        "description": "Backend development project",
        "team_id": "invalid"
    }

    response = client.post(
        "/projects/",
        json=project_data,
        headers=auth_headers
    )

    assert response.status_code == 422

# =====================================================
# SECTION 2: PROJECT - GET ALL PROJECTS
# =====================================================

#Test 11: Successfully get all projects

def test_get_all_projects_success(
    client,
    auth_headers,
    test_team,
    manager_membership,
    create_project
):
    # Create the first project
    create_project(
        "Python Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Create the second project
    create_project(
        "Java Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Send GET request
    response = client.get("/projects/", headers=auth_headers)

    # Verify response
    assert response.status_code == 200
    assert len(response.json()) == 2

#Test 12: Get projects when no projects exist

def test_get_all_projects_empty(
    client, auth_headers, manager_membership
):
    # No projects are created for this team

    # Send GET request
    response = client.get(
        "/projects/",
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Verify that an empty list is returned
    assert response.json() == []

#Test 13: Get only projects from teams where the user is a member

def test_get_all_projects_only_member_teams(
    client, auth_headers, test_db, test_team,
    manager_membership, create_project
):
    # Create another team
    second_team = Team(
        name="QA Team",
        description="Testing team"
    )

    test_db.add(second_team)
    test_db.commit()
    test_db.refresh(second_team)

    # Create a project in the user's team
    create_project(
        "Backend Project",
        test_team.id,
        manager_membership.user_id
    )

    # Create a project in the team where the user is not a member
    create_project(
        "QA Project",
        second_team.id,
        manager_membership.user_id
    )

    # Request all projects
    response = client.get(
        "/projects/",
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Verify only the member team's project is returned
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "Backend Project"

#Test 14: Filter projects using team_id

def test_get_projects_by_team_id(
    client, auth_headers, test_db, test_team,
    test_user, manager_membership, create_project
):
    # Create a second team
    second_team = Team(
        name="QA Team",
        description="Testing team"
    )

    test_db.add(second_team)
    test_db.commit()
    test_db.refresh(second_team)

    # Add the current user as Manager in the second team
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=second_team.id,
        member_role="Manager",
        designation="Team Lead"
    )

    test_db.add(membership)
    test_db.commit()

    # Create a project in the first team
    create_project(
        "Backend Project",
        test_team.id,
        test_user.id
    )

    # Create a project in the second team
    create_project(
        "QA Project",
        second_team.id,
        test_user.id
    )

    # Request projects belonging only to the second team
    response = client.get(
        f"/projects/?team_id={second_team.id}",
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Verify only the second team's project is returned
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "QA Project"
    assert data[0]["team_id"] == second_team.id

#Test 5: Filter projects using project_name

def test_get_projects_by_project_name(
    client, auth_headers, test_team,
    manager_membership, create_project
):
    # Create projects with different names
    create_project(
        "Python Backend",
        test_team.id,
        manager_membership.user_id
    )

    create_project(
        "Java Backend",
        test_team.id,
        manager_membership.user_id
    )

    create_project(
        "Frontend Application",
        test_team.id,
        manager_membership.user_id
    )

    # Search for projects containing 'Backend'
    response = client.get(
        "/projects/?project_name=Backend",
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Verify matching projects are returned
    data = response.json()
    assert len(data) == 2

    # Verify that every returned project name contains Backend
    assert all(
        "Backend" in project["name"]
        for project in data
    )

#Test 16: Pagination – First page

def test_get_projects_first_page(
    client, auth_headers, test_team,
    manager_membership, create_project
):
    # Create five projects
    for i in range(1, 6):
        create_project(
            f"Project {i}",
            test_team.id,
            manager_membership.user_id
        )

    # Request the first page with two projects
    response = client.get(
        "/projects/?page=1&limit=2",
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Verify that the first page contains two projects
    data = response.json()
    assert len(data) == 2

#Test 17: Pagination – Second page
def test_get_projects_second_page(
    client, auth_headers, test_team,
    manager_membership, create_project
):
    # Create five projects
    for i in range(1, 6):
        create_project(
            f"Project {i}",
            test_team.id,
            manager_membership.user_id
        )

    # Request the second page with two projects
    response = client.get(
        "/projects/?page=2&limit=2",
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Verify that the second page contains two projects
    data = response.json()
    assert len(data) == 2

#Test 18: Get all projects without authentication
def test_get_all_projects_unauthorized(client):
    # Send GET request without an Authorization header
    response = client.get("/projects/")

    # Verify that authentication is required
    assert response.status_code == 401

#Test 19: Filter by a team where the user is not a member
def test_get_projects_non_member_team(
    client, auth_headers, test_db, test_user,
    create_project
):
    # Create another team
    second_team = Team(
        name="QA Team",
        description="Testing team"
    )

    test_db.add(second_team)
    test_db.commit()
    test_db.refresh(second_team)

    # Create a project in that team
    create_project(
        "QA Project",
        second_team.id,
        test_user.id
    )

    # Request projects from a team where the user is not a member
    response = client.get(
        f"/projects/?team_id={second_team.id}",
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Verify that no projects are visible
    assert response.json() == []


# =====================================================
# SECTION 3: PROJECT - GET PROJECT BY ID
# =====================================================


# Test 20: Successfully get project by ID

def test_get_project_by_id_success(
    client,
    auth_headers,
    test_team,
    manager_membership,
    create_project
):
    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Send GET request using project ID
    response = client.get(
        f"/projects/{project.id}",
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Retrieve response data
    data = response.json()

    # Verify project details
    assert data["id"] == project.id
    assert data["name"] == "Python Backend"
    assert data["team_id"] == test_team.id


# Test 21: Get project with non-existing ID

def test_get_project_by_id_not_found(
    client,
    auth_headers
):
    # Request a project that does not exist
    response = client.get(
        "/projects/99999",
        headers=auth_headers
    )

    # Verify 404 response
    assert response.status_code == 404

    # Verify error message
    assert response.json()["detail"] == "Project not found"


# Test 22: Non-member tries to access a project

def test_get_project_by_id_non_member(
    client,
    auth_headers,
    test_db,
    test_user,
    create_project
):
    # Create another team
    second_team = Team(
        name="QA Team",
        description="Testing team"
    )

    test_db.add(second_team)
    test_db.commit()
    test_db.refresh(second_team)

    # Create a project in that team
    project = create_project(
        "QA Project",
        second_team.id,
        test_user.id
    )

    # Current user is not a member of this team
    response = client.get(
        f"/projects/{project.id}",
        headers=auth_headers
    )

    # Verify 404 response
    assert response.status_code == 404

    # Verify error message
    assert response.json()["detail"] == "Project not found"


# Test 23: Employee can view a project

def test_get_project_by_id_employee(
    client,
    auth_headers,
    test_db,
    test_user,
    test_team,
    create_project
):
    # Create Employee membership
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=test_team.id,
        member_role="Employee",
        designation="Python Developer"
    )

    test_db.add(membership)
    test_db.commit()

    # Create a project in the team
    project = create_project(
        "Python Backend",
        test_team.id,
        test_user.id
    )

    # Employee requests the project
    response = client.get(
        f"/projects/{project.id}",
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Verify project details
    assert response.json()["name"] == "Python Backend"


# Test 24: Admin can view a project

def test_get_project_by_id_admin(
    client,
    auth_headers,
    test_db,
    test_user,
    test_team,
    create_project
):
    # Create Admin membership
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=test_team.id,
        member_role="Admin",
        designation="Backend Developer"
    )

    test_db.add(membership)
    test_db.commit()

    # Create a project in the team
    project = create_project(
        "Python Backend",
        test_team.id,
        test_user.id
    )

    # Admin requests the project
    response = client.get(
        f"/projects/{project.id}",
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Verify project details
    assert response.json()["name"] == "Python Backend"


# Test 25: Get project without authentication

def test_get_project_by_id_unauthorized(client):

    # Send GET request without Authorization header
    response = client.get("/projects/1")

    # Verify authentication is required
    assert response.status_code == 401


# Test 26: Get project using invalid project ID

def test_get_project_by_id_invalid_id(
    client,
    auth_headers
):
    # Send GET request with a string instead of an integer ID
    response = client.get(
        "/projects/invalid",
        headers=auth_headers
    )

    # Verify Pydantic/FastAPI path parameter validation
    assert response.status_code == 422


# =====================================================
# SECTION 4: PROJECT - UPDATE PROJECT
# =====================================================


# Test 27: Successfully update project

def test_update_project_success(
    client,
    auth_headers,
    test_team,
    manager_membership,
    create_project
):
    # Create an existing project
    project = create_project(
        "Python Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Prepare updated project details
    updated_data = {
        "name": "Django Backend",
        "description": "Updated backend development project"
    }

    # Send PUT request to update the project
    response = client.put(
        f"/projects/{project.id}",
        json=updated_data,
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Retrieve response data
    data = response.json()

    # Verify updated project details
    assert data["id"] == project.id
    assert data["name"] == "Django Backend"
    assert data["description"] == "Updated backend development project"


# Test 28: Update project with non-existing ID

def test_update_project_not_found(
    client,
    auth_headers
):
    # Prepare project update data
    updated_data = {
        "name": "Django Backend",
        "description": "Updated project"
    }

    # Request update for a non-existing project
    response = client.put(
        "/projects/99999",
        json=updated_data,
        headers=auth_headers
    )

    # Verify 404 response
    assert response.status_code == 404

    # Verify error message
    assert response.json()["detail"] == "Project not found"


# Test 29: Non-member tries to update project

def test_update_project_non_member(
    client,
    auth_headers,
    test_db,
    test_user,
    create_project
):
    # Create another team
    second_team = Team(
        name="QA Team",
        description="Testing team"
    )

    test_db.add(second_team)
    test_db.commit()
    test_db.refresh(second_team)

    # Create a project in that team
    project = create_project(
        "QA Project",
        second_team.id,
        test_user.id
    )

    # Prepare updated project details
    updated_data = {
        "name": "Updated QA Project",
        "description": "Updated description"
    }

    # Send PUT request as a non-member
    response = client.put(
        f"/projects/{project.id}",
        json=updated_data,
        headers=auth_headers
    )

    # Verify forbidden response
    assert response.status_code == 403

    # Verify error message
    assert response.json()["detail"] == "You are not a member of this team"


# Test 30: Employee tries to update project

def test_update_project_employee_forbidden(
    client,
    auth_headers,
    test_db,
    test_user,
    test_team,
    create_project
):
    # Create Employee membership
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=test_team.id,
        member_role="Employee",
        designation="Python Developer"
    )

    test_db.add(membership)
    test_db.commit()

    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        test_user.id
    )

    # Prepare updated project details
    updated_data = {
        "name": "Updated Backend",
        "description": "Updated description"
    }

    # Employee tries to update the project
    response = client.put(
        f"/projects/{project.id}",
        json=updated_data,
        headers=auth_headers
    )

    # Verify forbidden response
    assert response.status_code == 403

    # Verify error message
    assert response.json()["detail"] == "Only Manager can update projects"


# Test 31: Admin tries to update project

def test_update_project_admin_forbidden(
    client,
    auth_headers,
    test_db,
    test_user,
    test_team,
    create_project
):
    # Create Admin membership
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=test_team.id,
        member_role="Admin",
        designation="Backend Developer"
    )

    test_db.add(membership)
    test_db.commit()

    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        test_user.id
    )

    # Prepare updated project details
    updated_data = {
        "name": "Updated Backend",
        "description": "Updated description"
    }

    # Admin tries to update the project
    response = client.put(
        f"/projects/{project.id}",
        json=updated_data,
        headers=auth_headers
    )

    # Verify forbidden response
    assert response.status_code == 403

    # Verify error message
    assert response.json()["detail"] == "Only Manager can update projects"


# Test 32: Try to update an archived project

def test_update_archived_project(
    client,
    auth_headers,
    test_db,
    test_team,
    manager_membership,
    create_project
):
    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Archive the project
    project.is_archived = True
    test_db.commit()

    # Prepare updated project details
    updated_data = {
        "name": "Updated Backend",
        "description": "Updated description"
    }

    # Try to update the archived project
    response = client.put(
        f"/projects/{project.id}",
        json=updated_data,
        headers=auth_headers
    )

    # Verify conflict response
    assert response.status_code == 409

    # Verify error message
    assert response.json()["detail"] == "Archived projects cannot be modified"


# Test 33: Update project with an already existing name

def test_update_project_duplicate_name(
    client,
    auth_headers,
    test_team,
    manager_membership,
    create_project
):
    # Create the first project
    existing_project = create_project(
        "Python Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Create the second project
    project_to_update = create_project(
        "Java Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Prepare update data using the first project's name
    updated_data = {
        "name": existing_project.name,
        "description": "Updated description"
    }

    # Try to update the second project with a duplicate name
    response = client.put(
        f"/projects/{project_to_update.id}",
        json=updated_data,
        headers=auth_headers
    )

    # Verify conflict response
    assert response.status_code == 409

    # Verify error message
    assert response.json()["detail"] == "A project with this name already exists in this team"


# Test 34: Update project without authentication

def test_update_project_unauthorized(client):

    # Prepare update data
    updated_data = {
        "name": "Updated Backend",
        "description": "Updated description"
    }

    # Send PUT request without Authorization header
    response = client.put(
        "/projects/1",
        json=updated_data
    )

    # Verify authentication is required
    assert response.status_code == 401


# Test 35: Update project using invalid project ID

def test_update_project_invalid_id(
    client,
    auth_headers
):
    # Prepare update data
    updated_data = {
        "name": "Updated Backend",
        "description": "Updated description"
    }

    # Send PUT request with an invalid project ID
    response = client.put(
        "/projects/invalid",
        json=updated_data,
        headers=auth_headers
    )

    # Verify path parameter validation error
    assert response.status_code == 422

# =====================================================
# SECTION 5: PROJECT - UPDATE PROJECT STATUS
# =====================================================


# Test 36: Successfully update project status

def test_update_project_status_success(
    client,
    auth_headers,
    test_team,
    manager_membership,
    create_project
):
    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Prepare new project status
    status_data = {
        "status": "In Progress"
    }

    # Send PATCH request to update project status
    response = client.patch(
        f"/projects/{project.id}/status",
        json=status_data,
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Retrieve response data
    data = response.json()

    # Verify project status is updated
    assert data["status"] == "In Progress"


# Test 37: Update project status with another valid status

def test_update_project_status_completed(
    client,
    auth_headers,
    test_team,
    manager_membership,
    create_project
):
    # Create a project
    project = create_project(
        "Django Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Prepare status update data
    status_data = {
        "status": "Completed"
    }

    # Update project status
    response = client.patch(
        f"/projects/{project.id}/status",
        json=status_data,
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Verify updated status
    assert response.json()["status"] == "Completed"


# Test 38: Update status of a non-existing project

def test_update_project_status_not_found(
    client,
    auth_headers
):
    # Prepare status update data
    status_data = {
        "status": "In Progress"
    }

    # Request status update for a non-existing project
    response = client.patch(
        "/projects/99999/status",
        json=status_data,
        headers=auth_headers
    )

    # Verify project not found response
    assert response.status_code == 404

    # Verify error message
    assert response.json()["detail"] == "Project not found"


# Test 39: Non-member tries to update project status

def test_update_project_status_non_member(
    client,
    auth_headers,
    test_db,
    test_user,
    create_project
):
    # Create another team
    second_team = Team(
        name="QA Team",
        description="Testing team"
    )

    test_db.add(second_team)
    test_db.commit()
    test_db.refresh(second_team)

    # Create a project in the second team
    project = create_project(
        "QA Project",
        second_team.id,
        test_user.id
    )

    # Prepare status update data
    status_data = {
        "status": "In Progress"
    }

    # Send request as a non-member
    response = client.patch(
        f"/projects/{project.id}/status",
        json=status_data,
        headers=auth_headers
    )

    # Verify forbidden response
    assert response.status_code == 403

    # Verify error message
    assert response.json()["detail"] == "You are not a member of this team"


# Test 40: Employee tries to update project status

def test_update_project_status_employee_forbidden(
    client,
    auth_headers,
    test_db,
    test_user,
    test_team,
    create_project
):
    # Create Employee membership
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=test_team.id,
        member_role="Employee",
        designation="Python Developer"
    )

    test_db.add(membership)
    test_db.commit()

    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        test_user.id
    )

    # Prepare status update data
    status_data = {
        "status": "In Progress"
    }

    # Employee tries to update project status
    response = client.patch(
        f"/projects/{project.id}/status",
        json=status_data,
        headers=auth_headers
    )

    # Verify forbidden response
    assert response.status_code == 403

    # Verify error message
    assert response.json()["detail"] == "Only Manager can update project status"


# Test 41: Admin tries to update project status

def test_update_project_status_admin_forbidden(
    client,
    auth_headers,
    test_db,
    test_user,
    test_team,
    create_project
):
    # Create Admin membership
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=test_team.id,
        member_role="Admin",
        designation="Backend Developer"
    )

    test_db.add(membership)
    test_db.commit()

    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        test_user.id
    )

    # Prepare status update data
    status_data = {
        "status": "Completed"
    }

    # Admin tries to update project status
    response = client.patch(
        f"/projects/{project.id}/status",
        json=status_data,
        headers=auth_headers
    )

    # Verify forbidden response
    assert response.status_code == 403

    # Verify error message
    assert response.json()["detail"] == "Only Manager can update project status"


# Test 42: Try to update status of an archived project

def test_update_archived_project_status(
    client,
    auth_headers,
    test_db,
    test_team,
    manager_membership,
    create_project
):
    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Archive the project
    project.is_archived = True
    test_db.commit()

    # Prepare status update data
    status_data = {
        "status": "In Progress"
    }

    # Try to update status of the archived project
    response = client.patch(
        f"/projects/{project.id}/status",
        json=status_data,
        headers=auth_headers
    )

    # Verify conflict response
    assert response.status_code == 409

    # Verify error message
    assert response.json()["detail"] == "Archived projects cannot be modified"


# Test 43: Update project status without authentication

def test_update_project_status_unauthorized(client):

    # Prepare status update data
    status_data = {
        "status": "In Progress"
    }

    # Send PATCH request without Authorization header
    response = client.patch(
        "/projects/1/status",
        json=status_data
    )

    # Verify authentication is required
    assert response.status_code == 401


# Test 44: Update project status using invalid project ID

def test_update_project_status_invalid_id(
    client,
    auth_headers
):
    # Prepare status update data
    status_data = {
        "status": "In Progress"
    }

    # Send PATCH request with an invalid project ID
    response = client.patch(
        "/projects/invalid/status",
        json=status_data,
        headers=auth_headers
    )

    # Verify path parameter validation error
    assert response.status_code == 422


# Test 45: Update project using an invalid status value

def test_update_project_status_invalid_value(
    client,
    auth_headers,
    test_team,
    manager_membership,
    create_project
):
    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Prepare an invalid status value
    status_data = {
        "status": "Started"
    }

    # Try to update project with an unsupported status
    response = client.patch(
        f"/projects/{project.id}/status",
        json=status_data,
        headers=auth_headers
    )

    # Verify Pydantic validation error
    assert response.status_code == 422


# =====================================================
# SECTION 6: PROJECT - ARCHIVE PROJECT
# =====================================================


# Test 46: Successfully archive a project

def test_archive_project_success(
    client,
    auth_headers,
    test_team,
    manager_membership,
    create_project
):
    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Send PATCH request to archive the project
    response = client.patch(
        f"/projects/{project.id}/archive",
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Retrieve response data
    data = response.json()

    # Verify the project is archived
    assert data["active_status"] == "Not Active"


# Test 47: Archive a non-existing project

def test_archive_project_not_found(
    client,
    auth_headers
):
    # Request archive for a non-existing project
    response = client.patch(
        "/projects/99999/archive",
        headers=auth_headers
    )

    # Verify project not found response
    assert response.status_code == 404

    # Verify error message
    assert response.json()["detail"] == "Project not found"


# Test 48: Non-member tries to archive a project

def test_archive_project_non_member(
    client,
    auth_headers,
    test_db,
    test_user,
    create_project
):
    # Create another team
    second_team = Team(
        name="QA Team",
        description="Testing team"
    )

    test_db.add(second_team)
    test_db.commit()
    test_db.refresh(second_team)

    # Create a project in the second team
    project = create_project(
        "QA Project",
        second_team.id,
        test_user.id
    )

    # Try to archive the project as a non-member
    response = client.patch(
        f"/projects/{project.id}/archive",
        headers=auth_headers
    )

    # Verify forbidden response
    assert response.status_code == 403

    # Verify error message
    assert response.json()["detail"] == "You are not a member of this team"


# Test 49: Employee tries to archive a project

def test_archive_project_employee_forbidden(
    client,
    auth_headers,
    test_db,
    test_user,
    test_team,
    create_project
):
    # Create Employee membership
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=test_team.id,
        member_role="Employee",
        designation="Python Developer"
    )

    test_db.add(membership)
    test_db.commit()

    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        test_user.id
    )

    # Employee tries to archive the project
    response = client.patch(
        f"/projects/{project.id}/archive",
        headers=auth_headers
    )

    # Verify forbidden response
    assert response.status_code == 403

    # Verify error message
    assert response.json()["detail"] == "Only Manager can archive projects"


# Test 50: Admin tries to archive a project

def test_archive_project_admin_forbidden(
    client,
    auth_headers,
    test_db,
    test_user,
    test_team,
    create_project
):
    # Create Admin membership
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=test_team.id,
        member_role="Admin",
        designation="Backend Developer"
    )

    test_db.add(membership)
    test_db.commit()

    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        test_user.id
    )

    # Admin tries to archive the project
    response = client.patch(
        f"/projects/{project.id}/archive",
        headers=auth_headers
    )

    # Verify forbidden response
    assert response.status_code == 403

    # Verify error message
    assert response.json()["detail"] == "Only Manager can archive projects"


# Test 51: Try to archive an already archived project

def test_archive_already_archived_project(
    client,
    auth_headers,
    test_db,
    test_team,
    manager_membership,
    create_project
):
    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Archive the project before sending the request
    project.is_archived = True
    test_db.commit()

    # Try to archive the project again
    response = client.patch(
        f"/projects/{project.id}/archive",
        headers=auth_headers
    )

    # Verify conflict response
    assert response.status_code == 409

    # Verify error message
    assert response.json()["detail"] == "Project is already archived"


# Test 52: Archive project without authentication

def test_archive_project_unauthorized(client):

    # Send PATCH request without Authorization header
    response = client.patch(
        "/projects/1/archive"
    )

    # Verify authentication is required
    assert response.status_code == 401


# Test 53: Archive project using invalid project ID

def test_archive_project_invalid_id(
    client,
    auth_headers
):
    # Send PATCH request with an invalid project ID
    response = client.patch(
        "/projects/invalid/archive",
        headers=auth_headers
    )

    # Verify path parameter validation error
    assert response.status_code == 422



# =====================================================
# SECTION 7: PROJECT - RESTORE PROJECT
# =====================================================


# Test 54: Successfully restore an archived project

def test_restore_project_success(
    client,
    auth_headers,
    test_team,
    manager_membership,
    create_project
):
    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Archive the project
    project.is_archived = True

    # Send PATCH request to restore the project
    response = client.patch(
        f"/projects/{project.id}/restore",
        headers=auth_headers
    )

    # Verify successful response
    assert response.status_code == 200

    # Retrieve response data
    data = response.json()

    # Verify project is active again
    assert data["active_status"] == "Active"


# Test 55: Restore a non-existing project

def test_restore_project_not_found(
    client,
    auth_headers
):
    # Request restoration of a non-existing project
    response = client.patch(
        "/projects/99999/restore",
        headers=auth_headers
    )

    # Verify project not found response
    assert response.status_code == 404

    # Verify error message
    assert response.json()["detail"] == "Project not found"


# Test 56: Non-member tries to restore a project

def test_restore_project_non_member(
    client,
    auth_headers,
    test_db,
    test_user,
    create_project
):
    # Create another team
    second_team = Team(
        name="QA Team",
        description="Testing team"
    )

    test_db.add(second_team)
    test_db.commit()
    test_db.refresh(second_team)

    # Create a project in the second team
    project = create_project(
        "QA Project",
        second_team.id,
        test_user.id
    )

    # Archive the project
    project.is_archived = True
    test_db.commit()

    # Try to restore the project as a non-member
    response = client.patch(
        f"/projects/{project.id}/restore",
        headers=auth_headers
    )

    # Verify forbidden response
    assert response.status_code == 403

    # Verify error message
    assert response.json()["detail"] == "You are not a member of this team"


# Test 57: Employee tries to restore a project

def test_restore_project_employee_forbidden(
    client,
    auth_headers,
    test_db,
    test_user,
    test_team,
    create_project
):
    # Create Employee membership
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=test_team.id,
        member_role="Employee",
        designation="Python Developer"
    )

    test_db.add(membership)
    test_db.commit()

    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        test_user.id
    )

    # Archive the project
    project.is_archived = True
    test_db.commit()

    # Employee tries to restore the project
    response = client.patch(
        f"/projects/{project.id}/restore",
        headers=auth_headers
    )

    # Verify forbidden response
    assert response.status_code == 403

    # Verify error message
    assert response.json()["detail"] == "Only Manager can restore projects"


# Test 58: Admin tries to restore a project

def test_restore_project_admin_forbidden(
    client,
    auth_headers,
    test_db,
    test_user,
    test_team,
    create_project
):
    # Create Admin membership
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=test_team.id,
        member_role="Admin",
        designation="Backend Developer"
    )

    test_db.add(membership)
    test_db.commit()

    # Create a project
    project = create_project(
        "Python Backend",
        test_team.id,
        test_user.id
    )

    # Archive the project
    project.is_archived = True
    test_db.commit()

    # Admin tries to restore the project
    response = client.patch(
        f"/projects/{project.id}/restore",
        headers=auth_headers
    )

    # Verify forbidden response
    assert response.status_code == 403

    # Verify error message
    assert response.json()["detail"] == "Only Manager can restore projects"


# Test 59: Try to restore a project that is already active

def test_restore_active_project(
    client,
    auth_headers,
    test_team,
    manager_membership,
    create_project
):
    # Create an active project
    project = create_project(
        "Python Backend",
        test_team.id,
        manager_membership.user_id
    )

    # Try to restore a project that is already active
    response = client.patch(
        f"/projects/{project.id}/restore",
        headers=auth_headers
    )

    # Verify conflict response
    assert response.status_code == 409

    # Verify error message
    assert response.json()["detail"] == "Project is already active"


# Test 60: Restore project when team has reached maximum active project limit

def test_restore_project_maximum_active_limit(
    client,
    auth_headers,
    test_db,
    test_team,
    manager_membership,
    create_project
):
    # Create five active projects in the team
    for number in range(1, 6):
        create_project(
            f"Active Project {number}",
            test_team.id,
            manager_membership.user_id
        )

    # Create another project that will be archived
    archived_project = create_project(
        "Archived Project",
        test_team.id,
        manager_membership.user_id
    )

    # Archive the additional project
    archived_project.is_archived = True
    test_db.commit()

    # Try to restore the archived project
    response = client.patch(
        f"/projects/{archived_project.id}/restore",
        headers=auth_headers
    )

    # Verify bad request response
    assert response.status_code == 400

    # Verify error message
    assert response.json()["detail"] == "Team has reached the maximum active project limit"


# Test 61: Restore project without authentication

def test_restore_project_unauthorized(client):

    # Send PATCH request without Authorization header
    response = client.patch(
        "/projects/1/restore"
    )

    # Verify authentication is required
    assert response.status_code == 401


# Test 62: Restore project using invalid project ID

def test_restore_project_invalid_id(
    client,
    auth_headers
):
    # Send PATCH request with an invalid project ID
    response = client.patch(
        "/projects/invalid/restore",
        headers=auth_headers
    )

    # Verify path parameter validation error
    assert response.status_code == 422
