
# ==================================================
# IMPORTS
# ==================================================

from app.models import User, Team, TeamMembership
from app.core.security import hash_password,create_access_token

# ==================================================
# SECTION 1: CREATE - ADD TEAM MEMBERSHIP
# ==================================================

# Test 1: Manager adds an Employee to the team
def test_manager_adds_employee(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create a team
    team = Team(
        name="Development",
        description="Backend development team"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make the logged-in user a Manager
    manager_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    )
    test_db.add(manager_membership)

    # 3. Create another user (Priya)
    employee = User(
        name="Priya",
        email="priya_test@gmail.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(employee)
    test_db.commit()
    test_db.refresh(employee)

    # 4. Rahul adds Priya to the team
    response = client.post(
        "/team-memberships/",
        json={
            "user_id": employee.id,
            "team_id": team.id,
            "member_role": "Employee",
            "designation": "Python Developer"
        },
        headers=auth_headers
    )

    # 5. Verify the response
    assert response.status_code == 201
    assert response.json()["member_role"] == "Employee"
    assert response.json()["user_id"] == employee.id

    # 6. Verify the database record
    membership = test_db.query(TeamMembership).filter(
        TeamMembership.user_id == employee.id,
        TeamMembership.team_id == team.id
    ).first()

    assert membership is not None
    assert membership.member_role == "Employee"
    assert membership.invited_by == test_user.id


# Test2: Manager can add an Admin to the team
def test_manager_adds_admin(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create a team
    team = Team(
        name="Testing Team",
        description="Testing Manager permissions"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make Rahul a Manager
    manager_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    )
    test_db.add(manager_membership)

    # 3. Create another user (Priya)
    admin = User(
        name="Priya",
        email="priya_admin@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(admin)
    test_db.commit()
    test_db.refresh(admin)

    # 4. Rahul adds Priya as Admin
    response = client.post(
        "/team-memberships/",
        json={
            "user_id": admin.id,
            "team_id": team.id,
            "member_role": "Admin",
            "designation": "Team Lead"
        },
        headers=auth_headers
    )

    # 5. Verify response
    assert response.status_code == 201
    assert response.json()["member_role"] == "Admin"
    assert response.json()["user_id"] == admin.id

    # 6. Verify database record
    membership = test_db.query(TeamMembership).filter(
        TeamMembership.user_id == admin.id,
        TeamMembership.team_id == team.id
    ).first()

    assert membership is not None
    assert membership.member_role == "Admin"
    assert membership.invited_by == test_user.id

# Test 3: Admin can add an Employee to the team
def test_admin_adds_employee(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create a team
    team = Team(
        name="Admin Testing Team",
        description="Testing Admin permissions"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make Rahul an Admin
    admin_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Admin"
    )
    test_db.add(admin_membership)

    # 3. Create another user (Priya)
    employee = User(
        name="Priya",
        email="priya_admin_employee@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(employee)
    test_db.commit()
    test_db.refresh(employee)

    # 4. Rahul adds Priya as Employee
    response = client.post(
        "/team-memberships/",
        json={
            "user_id": employee.id,
            "team_id": team.id,
            "member_role": "Employee",
            "designation": "Python Developer"
        },
        headers=auth_headers
    )

    # 5. Verify response
    assert response.status_code == 201
    assert response.json()["member_role"] == "Employee"

    # 6. Verify database record
    membership = test_db.query(TeamMembership).filter(
        TeamMembership.user_id == employee.id,
        TeamMembership.team_id == team.id
    ).first()

    assert membership is not None
    assert membership.member_role == "Employee"
    assert membership.invited_by == test_user.id

# Test 4: Admin cannot add another Admin
def test_admin_cannot_add_admin(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create a team
    team = Team(
        name="Admin Restriction Team",
        description="Testing Admin role restriction"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make Rahul an Admin
    admin_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Admin"
    )
    test_db.add(admin_membership)

    # 3. Create another user (Priya)
    another_admin = User(
        name="Priya",
        email="priya_another_admin@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(another_admin)
    test_db.commit()
    test_db.refresh(another_admin)

    # 4. Rahul tries to add Priya as Admin
    response = client.post(
        "/team-memberships/",
        json={
            "user_id": another_admin.id,
            "team_id": team.id,
            "member_role": "Admin",
            "designation": "Team Lead"
        },
        headers=auth_headers
    )

    # 5. Verify response
    assert response.status_code == 403
    assert response.json()["detail"] == "Admin cannot assign Admin role"

    # 6. Verify membership was not created
    membership = test_db.query(TeamMembership).filter(
        TeamMembership.user_id == another_admin.id,
        TeamMembership.team_id == team.id
    ).first()

    assert membership is None

# Test 5: Employee cannot add a team member
def test_employee_cannot_add_member(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create a team
    team = Team(
        name="Employee Restriction Team",
        description="Testing Employee permissions"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make Rahul an Employee
    employee_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Employee"
    )
    test_db.add(employee_membership)

    # 3. Create another user (Priya)
    another_user = User(
        name="Priya",
        email="priya_employee_test@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(another_user)
    test_db.commit()
    test_db.refresh(another_user)

    # 4. Rahul tries to add Priya
    response = client.post(
        "/team-memberships/",
        json={
            "user_id": another_user.id,
            "team_id": team.id,
            "member_role": "Employee",
            "designation": "Python Developer"
        },
        headers=auth_headers
    )

    print("Status Code:", response.status_code)
    print("Error Message:", response.json())

    # 5. Verify response
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You don't have permission to add team members"
    )

    # 6. Verify membership was not created
    membership = test_db.query(TeamMembership).filter(
        TeamMembership.user_id == another_user.id,
        TeamMembership.team_id == team.id
    ).first()

    assert membership is None

# Test 6: Non-member cannot add a team member
def test_non_member_cannot_add_member(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create a team
    team = Team(
        name="Non Member Restriction Team",
        description="Testing non-member permissions"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Do NOT create a TeamMembership for Rahul.
    # Rahul is authenticated but is not a member of this team.

    # 3. Create another user (Priya)
    another_user = User(
        name="Priya",
        email="priya_non_member@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(another_user)
    test_db.commit()
    test_db.refresh(another_user)

    # 4. Rahul tries to add Priya
    response = client.post(
        "/team-memberships/",
        json={
            "user_id": another_user.id,
            "team_id": team.id,
            "member_role": "Employee",
            "designation": "Python Developer"
        },
        headers=auth_headers
    )

    # 5. Verify response
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You are not a member of this team"
    )

    # 6. Verify membership was not created
    membership = test_db.query(TeamMembership).filter(
        TeamMembership.user_id == another_user.id,
        TeamMembership.team_id == team.id
    ).first()

    assert membership is None

# Test 7: Manager cannot add an existing team member again
def test_duplicate_team_membership(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create a team
    team = Team(
        name="Duplicate Membership Team",
        description="Testing duplicate membership"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make Rahul a Manager
    manager_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    )
    test_db.add(manager_membership)

    # 3. Create Priya
    employee = User(
        name="Priya",
        email="priya_duplicate@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(employee)
    test_db.commit()
    test_db.refresh(employee)

    # 4. Add Priya to the team for the first time
    existing_membership = TeamMembership(
        user_id=employee.id,
        team_id=team.id,
        member_role="Employee",
        designation="Python Developer",
        invited_by=test_user.id
    )
    test_db.add(existing_membership)
    test_db.commit()

    # 5. Rahul tries to add Priya again
    response = client.post(
        "/team-memberships/",
        json={
            "user_id": employee.id,
            "team_id": team.id,
            "member_role": "Employee",
            "designation": "Python Developer"
        },
        headers=auth_headers
    )

    # 6. Verify response
    assert response.status_code == 409
    assert response.json()["detail"] == (
        "User is already a member of this team"
    )

    # 7. Verify only one membership exists
    memberships = test_db.query(TeamMembership).filter(
        TeamMembership.user_id == employee.id,
        TeamMembership.team_id == team.id
    ).all()

    assert len(memberships) == 1

# Test 8: Cannot add a user who does not exist
def test_add_non_existing_user(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create a team
    team = Team(
        name="User Not Found Team",
        description="Testing user existence"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make Rahul a Manager
    manager_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    )
    test_db.add(manager_membership)
    test_db.commit()

    # 3. Try adding a user who does not exist
    response = client.post(
        "/team-memberships/",
        json={
            "user_id": 9999,
            "team_id": team.id,
            "member_role": "Employee",
            "designation": "Python Developer"
        },
        headers=auth_headers
    )

    print("Status Code:", response.status_code)
    print("Error Message:", response.json())

    # 4. Verify response
    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"

# Test 9: Cannot add a member to a team that does not exist
def test_add_member_to_non_existing_team(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create another user (Priya)
    employee = User(
        name="Priya",
        email="priya_missing_team@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(employee)
    test_db.commit()
    test_db.refresh(employee)

    # 2. Try adding Priya to a team that does not exist
    response = client.post(
        "/team-memberships/",
        json={
            "user_id": employee.id,
            "team_id": 9999,
            "member_role": "Employee",
            "designation": "Python Developer"
        },
        headers=auth_headers
    )

    # print("Status Code:", response.status_code)
    # print("Error Message:", response.json())

    # 3. Verify response
    assert response.status_code == 404
    assert response.json()["detail"] == "Team not found"


# Test 10: Cannot assign Manager role through TeamMembership API
def test_cannot_assign_manager_role(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create a team
    team = Team(
        name="Manager Role Restriction Team",
        description="Testing Manager role assignment"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make Rahul a Manager
    manager_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    )
    test_db.add(manager_membership)
    test_db.commit()

    # 3. Create another user (Priya)
    another_user = User(
        name="Priya",
        email="priya_manager_test@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(another_user)
    test_db.commit()
    test_db.refresh(another_user)

    # 4. Rahul tries to add Priya as Manager
    response = client.post(
        "/team-memberships/",
        json={
            "user_id": another_user.id,
            "team_id": team.id,
            "member_role": "Manager",
            "designation": "Team Lead"
        },
        headers=auth_headers
    )

    # print("Status Code:", response.status_code)
    # print("Error Message:", response.json())

    # 5. Verify response
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid role assignment"

    # 6. Verify membership was not created
    membership = test_db.query(TeamMembership).filter(
        TeamMembership.user_id == another_user.id,
        TeamMembership.team_id == team.id
    ).first()

    assert membership is None

# ==================================================
# SECTION 2: GET - RETRIEVE ALL TEAM MEMBERSHIPS
# ==================================================

# Test 11: Retrieve all team memberships
def test_get_all_team_memberships(client, test_db,auth_headers):

    # Create users with hashed passwords
    user1 = User(
        name="Dimple",
        email="dimple@test.com",
        hashed_password=hash_password("TestPassword@123")
    )

    user2 = User(
        name="Rahul",
        email="rahul@test.com",
        hashed_password=hash_password("TestPassword@123")
    )

    # Create team
    team = Team(
        name="Backend Team",
        description="Backend development team"
    )

    test_db.add_all([user1, user2, team])
    test_db.commit()

    test_db.refresh(user1)
    test_db.refresh(user2)
    test_db.refresh(team)

    # Create memberships
    membership1 = TeamMembership(
        user_id=user1.id,
        team_id=team.id,
        member_role="Admin",
        designation="Backend Developer"
    )

    membership2 = TeamMembership(
        user_id=user2.id,
        team_id=team.id,
        member_role="Employee",
        designation="Tester"
    )

    test_db.add_all([membership1, membership2])
    test_db.commit()

    # Send GET request
    response = client.get("/team-memberships/",headers=auth_headers)

    # Verify response
    assert response.status_code == 200

    data = response.json()

    roles = [item["member_role"] for item in data]

    assert len(data) == 2
    assert "Admin" in roles
    assert "Employee" in roles


# ==================================================
# SECTION 3: GET - RETRIEVE TEAM MEMBERSHIP BY ID
# ==================================================

# Test 12: Retrieve membership using membership ID
def test_get_team_membership_by_id(client, test_db,auth_headers):

    # Create user with hashed password
    user = User(
        name="Dimple",
        email="dimple@test.com",
        hashed_password=hash_password("TestPassword@123")
    )

    # Create team
    team = Team(
        name="Backend Team",
        description="Backend development team"
    )

    test_db.add_all([user, team])
    test_db.commit()

    test_db.refresh(user)
    test_db.refresh(team)

    # Create membership
    membership = TeamMembership(
        user_id=user.id,
        team_id=team.id,
        member_role="Admin",
        designation="Backend Developer"
    )

    test_db.add(membership)
    test_db.commit()
    test_db.refresh(membership)

    # Send GET request using membership ID
    response = client.get(
        f"/team-memberships/{membership.id}",
        headers=auth_headers
    )

    # Verify response
    assert response.status_code == 200

    data = response.json()

    assert data["id"] == membership.id
    assert data["user_id"] == user.id
    assert data["team_id"] == team.id
    assert data["member_role"] == "Admin"
    assert data["designation"] == "Backend Developer"


# Test 13: Retrieve non-existing membership
def test_get_team_membership_not_found(client,auth_headers):

    response = client.get("/team-memberships/999",headers=auth_headers)

    # Verify membership not found response
    assert response.status_code == 404
    assert response.json()["detail"] == "Team membership not found"


#==================================================
# SECTION 4: UPDATE - MODIFY TEAM MEMBERSHIP
# ==================================================

# Test 14: Manager can update Employee designation
def test_manager_updates_employee_designation(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create a team
    team = Team(
        name="Update Membership Team",
        description="Testing membership update"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make Rahul a Manager
    manager_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    )
    test_db.add(manager_membership)

    # 3. Create Priya
    employee = User(
        name="Priya",
        email="priya_update@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(employee)
    test_db.commit()
    test_db.refresh(employee)

    # 4. Add Priya as an Employee
    employee_membership = TeamMembership(
        user_id=employee.id,
        team_id=team.id,
        member_role="Employee",
        designation="Python Developer",
        invited_by=test_user.id
    )
    test_db.add(employee_membership)
    test_db.commit()
    test_db.refresh(employee_membership)

    # 5. Rahul updates Priya's designation
    response = client.put(
        f"/team-memberships/{employee_membership.id}",
        json={
            "member_role": "Employee",
            "designation": "Senior Python Developer"
        },
        headers=auth_headers
    )

    print("Status Code:", response.status_code)
    print("Response:", response.json())

    # 6. Verify response
    assert response.status_code == 200
    assert response.json()["member_role"] == "Employee"
    assert response.json()["designation"] == "Senior Python Developer"

    # 7. Verify database record
    test_db.refresh(employee_membership)

    assert employee_membership.member_role == "Employee"
    assert employee_membership.designation == "Senior Python Developer"

# Test 15: Manager can promote Employee to Admin
def test_manager_promotes_employee_to_admin(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create team
    team = Team(
        name="Promotion Testing Team",
        description="Testing role promotion"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make Rahul Manager
    manager_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    )
    test_db.add(manager_membership)

    # 3. Create Priya
    employee = User(
        name="Priya",
        email="priya_promotion@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(employee)
    test_db.commit()
    test_db.refresh(employee)

    # 4. Add Priya as Employee
    employee_membership = TeamMembership(
        user_id=employee.id,
        team_id=team.id,
        member_role="Employee",
        designation="Python Developer",
        invited_by=test_user.id
    )
    test_db.add(employee_membership)
    test_db.commit()
    test_db.refresh(employee_membership)

    # 5. Rahul promotes Priya to Admin
    response = client.put(
        f"/team-memberships/{employee_membership.id}",
        json={
            "member_role": "Admin",
            "designation": "Team Lead"
        },
        headers=auth_headers
    )

    print("Status Code:", response.status_code)
    print("Response:", response.json())

    # 6. Verify response
    assert response.status_code == 200
    assert response.json()["member_role"] == "Admin"
    assert response.json()["designation"] == "Team Lead"

    # 7. Verify database
    test_db.refresh(employee_membership)

    assert employee_membership.member_role == "Admin"

# Test 16: Admin can update Employee designation
def test_admin_updates_employee_designation(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create a team
    team = Team(
        name="Admin Update Team",
        description="Testing Admin update permissions"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make Rahul an Admin
    admin_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Admin"
    )
    test_db.add(admin_membership)

    # 3. Create Priya
    employee = User(
        name="Priya",
        email="priya_admin_update@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(employee)
    test_db.commit()
    test_db.refresh(employee)

    # 4. Add Priya as Employee
    employee_membership = TeamMembership(
        user_id=employee.id,
        team_id=team.id,
        member_role="Employee",
        designation="Python Developer",
        invited_by=test_user.id
    )
    test_db.add(employee_membership)
    test_db.commit()
    test_db.refresh(employee_membership)

    # 5. Rahul updates Priya's designation
    response = client.put(
        f"/team-memberships/{employee_membership.id}",
        json={
            "member_role": "Employee",
            "designation": "Senior Python Developer"
        },
        headers=auth_headers
    )

    print("Status Code:", response.status_code)
    print("Response:", response.json())

    # 6. Verify response
    assert response.status_code == 200
    assert response.json()["member_role"] == "Employee"
    assert response.json()["designation"] == "Senior Python Developer"

    # 7. Verify database
    test_db.refresh(employee_membership)

    assert employee_membership.designation == "Senior Python Developer"
    assert employee_membership.member_role == "Employee"

# Test 17: Admin cannot change Employee role
def test_admin_cannot_change_employee_role(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create a team
    team = Team(
        name="Admin Role Restriction Team",
        description="Testing Admin role restrictions"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make Rahul an Admin
    admin_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Admin"
    )
    test_db.add(admin_membership)

    # 3. Create Priya
    employee = User(
        name="Priya",
        email="priya_role_restriction@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(employee)
    test_db.commit()
    test_db.refresh(employee)

    # 4. Add Priya as Employee
    employee_membership = TeamMembership(
        user_id=employee.id,
        team_id=team.id,
        member_role="Employee",
        designation="Python Developer",
        invited_by=test_user.id
    )
    test_db.add(employee_membership)
    test_db.commit()
    test_db.refresh(employee_membership)

    # 5. Rahul tries to promote Priya to Admin
    response = client.put(
        f"/team-memberships/{employee_membership.id}",
        json={
            "member_role": "Admin",
            "designation": "Team Lead"
        },
        headers=auth_headers
    )

    print("Status Code:", response.status_code)
    print("Error Message:", response.json())

    # 6. Verify response
    assert response.status_code == 403
    assert response.json()["detail"] == "Admin cannot change member roles"

    # 7. Verify database was not modified
    test_db.refresh(employee_membership)

    assert employee_membership.member_role == "Employee"
    assert employee_membership.designation == "Python Developer"

# Test 18: Employee cannot update team membership
def test_employee_cannot_update_membership(
    client,
    test_db,
    test_user,
    auth_headers
):
    # 1. Create a team
    team = Team(
        name="Employee Update Restriction Team",
        description="Testing Employee permissions"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Rahul is Manager (team creator)
    manager_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    )
    test_db.add(manager_membership)

    # 3. Create Priya (target member)
    target_user = User(
        name="Priya",
        email="priya_target@test.com",
        hashed_password=hash_password("TestPassword@123")
    )

    # 4. Create Amit (Employee who will make request)
    employee = User(
        name="Amit",
        email="amit_employee@test.com",
        hashed_password=hash_password("TestPassword@123")
    )

    test_db.add_all([target_user, employee])
    test_db.commit()
    test_db.refresh(target_user)
    test_db.refresh(employee)

    # 5. Add Priya as Employee
    target_membership = TeamMembership(
        user_id=target_user.id,
        team_id=team.id,
        member_role="Employee",
        designation="Python Developer",
        invited_by=test_user.id
    )

    # 6. Add Amit as Employee
    employee_membership = TeamMembership(
        user_id=employee.id,
        team_id=team.id,
        member_role="Employee",
        invited_by=test_user.id
    )

    test_db.add_all([target_membership, employee_membership])
    test_db.commit()
    test_db.refresh(target_membership)

    # 7. Generate Amit's JWT
    employee_token = create_access_token(employee.id)
    employee_headers = {
        "Authorization": f"Bearer {employee_token}"
    }

    # 8. Amit tries to update Priya's membership
    response = client.put(
        f"/team-memberships/{target_membership.id}",
        json={
            "member_role": "Employee",
            "designation": "Senior Python Developer"
        },
        headers=employee_headers
    )

    print("Status Code:", response.status_code)
    print("Error Message:", response.json())

    # 9. Verify response
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You don't have permission to update team membership"
    )

    # 10. Verify database was not modified
    test_db.refresh(target_membership)

    assert target_membership.designation == "Python Developer"

# Test 19: Update a membership that does not exist
def test_update_membership_not_found(client, auth_headers):

    # Send PUT request using a non-existing membership ID
    response = client.put(
        "/team-memberships/9999",
        json={
            "member_role": "Employee",
            "designation": "Python Developer"
        },
        headers=auth_headers
    )

    # Verify that the API returns 404 Not Found
    assert response.status_code == 404

    # Verify the error message
    assert response.json()["detail"] == "Team membership not found"

# ==================================================
# SECTION 5: PATCH - PARTIALLY UPDATE TEAM MEMBERSHIP
# ==================================================

# Test 20: Partially update an existing membership
def test_patch_team_membership(
    client, test_db, test_user, auth_headers
):
    # 1. Create user
    user = User(
        name="Dimple",
        email="dimple@test.com",
        hashed_password=hash_password("TestPassword@123")
    )

    # 2. Create team
    team = Team(
        name="Backend Team",
        description="Backend development team"
    )

    test_db.add_all([user, team])
    test_db.commit()

    test_db.refresh(user)
    test_db.refresh(team)

    # 3. Make authenticated user a Manager
    manager_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    )

    # 4. Create target membership
    membership = TeamMembership(
        user_id=user.id,
        team_id=team.id,
        member_role="Admin",
        designation="Backend Developer"
    )

    test_db.add_all([manager_membership, membership])
    test_db.commit()
    test_db.refresh(membership)

    # 5. Send PATCH request
    response = client.patch(
        f"/team-memberships/{membership.id}",
        json={"designation": "Team Lead"},
        headers=auth_headers
    )

    # 6. Verify response
    assert response.status_code == 200

    data = response.json()

    assert data["designation"] == "Team Lead"
    assert data["member_role"] == "Admin"


# Test 21: Partially update non-existing membership
def test_patch_team_membership_not_found(client, auth_headers):

    response = client.patch(
        "/team-memberships/999",
        json={"designation": "Team Lead"},
        headers=auth_headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Team membership not found"


# Test 22: Employee cannot update team membership
def test_employee_cannot_update_membership(
    client, test_db, test_user, auth_headers
):
    # 1. Create team
    team = Team(
        name="Employee Patch Team",
        description="Testing Employee permissions"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make Rahul an Employee
    employee_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Employee"
    )

    # 3. Create target user
    target_user = User(
        name="Priya",
        email="priya_patch_employee@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(target_user)
    test_db.commit()
    test_db.refresh(target_user)

    # 4. Create target membership
    target_membership = TeamMembership(
        user_id=target_user.id,
        team_id=team.id,
        member_role="Employee",
        designation="Python Developer"
    )

    test_db.add_all([employee_membership, target_membership])
    test_db.commit()

    # 5. Rahul tries to update Priya's membership
    response = client.patch(
        f"/team-memberships/{target_membership.id}",
        json={"designation": "Team Lead"},
        headers=auth_headers
    )

    # 6. Verify response
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You don't have permission to update team membership"
    )


# Test 23: Non-member cannot update team membership
def test_non_member_cannot_update_membership(
    client, test_db, test_user, auth_headers
):
    # 1. Create team
    team = Team(
        name="Non Member Patch Team",
        description="Testing non-member permissions"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Create target user
    target_user = User(
        name="Priya",
        email="priya_patch_nonmember@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(target_user)
    test_db.commit()
    test_db.refresh(target_user)

    # 3. Create target membership
    target_membership = TeamMembership(
        user_id=target_user.id,
        team_id=team.id,
        member_role="Employee",
        designation="Python Developer"
    )
    test_db.add(target_membership)
    test_db.commit()

    # Rahul is authenticated but is not a member of this team.

    # 4. Rahul tries to update Priya's membership
    response = client.patch(
        f"/team-memberships/{target_membership.id}",
        json={"designation": "Team Lead"},
        headers=auth_headers
    )

    # 5. Verify response
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You are not a member of this team"
    )



# Test 24: User cannot update their own membership
def test_user_cannot_update_own_membership(
    client, test_db, test_user, auth_headers
):
    # 1. Create team
    team = Team(
        name="Self Update Patch Team",
        description="Testing self-update restriction"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make Rahul a Manager
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager",
        designation="Backend Developer"
    )
    test_db.add(membership)
    test_db.commit()
    test_db.refresh(membership)

    # 3. Rahul tries to update his own membership
    response = client.patch(
        f"/team-memberships/{membership.id}",
        json={"designation": "Team Lead"},
        headers=auth_headers
    )

    # 4. Verify response
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You cannot update your own membership"
    )



# Test 25: Admin can update Employee designation
def test_admin_updates_employee_designation(
    client, test_db, test_user, auth_headers
):
    # 1. Create team
    team = Team(
        name="Admin Patch Team",
        description="Testing Admin permissions"
    )
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # 2. Make Rahul an Admin
    admin_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Admin"
    )

    # 3. Create target user
    employee = User(
        name="Priya",
        email="priya_patch_admin@test.com",
        hashed_password=hash_password("TestPassword@123")
    )
    test_db.add(employee)
    test_db.commit()
    test_db.refresh(employee)

    # 4. Add Priya as Employee
    employee_membership = TeamMembership(
        user_id=employee.id,
        team_id=team.id,
        member_role="Employee",
        designation="Python Developer"
    )

    test_db.add_all([admin_membership, employee_membership])
    test_db.commit()
    test_db.refresh(employee_membership)

    # 5. Rahul updates Priya's designation
    response = client.patch(
        f"/team-memberships/{employee_membership.id}",
        json={"designation": "Senior Python Developer"},
        headers=auth_headers
    )

    # 6. Verify response
    assert response.status_code == 200
    assert response.json()["designation"] == "Senior Python Developer"
    assert response.json()["member_role"] == "Employee"

    # 7. Verify database
    test_db.refresh(employee_membership)

    assert employee_membership.designation == "Senior Python Developer"
    assert employee_membership.member_role == "Employee"
# ==================================================
# SECTION 6: DELETE - REMOVE TEAM MEMBERSHIP
# ==================================================

# ==================================================
# DELETE - REMOVE TEAM MEMBERSHIP
# ==================================================

# Test 26: Manager successfully deletes Employee membership
def test_delete_team_membership(client, test_db, test_user, auth_headers):

    # Create team
    team = Team(
        name="Backend Team",
        description="Backend development team"
    )

    # Create Employee
    employee = User(
        name="Rahul",
        email="rahul_delete@test.com",
        hashed_password=hash_password("TestPassword@123")
    )

    test_db.add_all([team, employee])
    test_db.commit()

    test_db.refresh(team)
    test_db.refresh(employee)

    # Create Manager membership for test_user
    manager_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    )

    # Create Employee membership
    membership = TeamMembership(
        user_id=employee.id,
        team_id=team.id,
        member_role="Employee",
        designation="Backend Developer"
    )

    test_db.add_all([manager_membership, membership])
    test_db.commit()
    test_db.refresh(membership)

    # Send DELETE request
    response = client.delete(
        f"/team-memberships/{membership.id}",
        headers=auth_headers
    )

    # Verify successful deletion
    assert response.status_code == 204

    # Check whether membership still exists
    deleted_membership = test_db.get(
        TeamMembership,
        membership.id
    )

    assert deleted_membership is None


# Test 27: Admin cannot delete membership
def test_admin_cannot_delete_membership(client, test_db, test_user, auth_headers):

    # Create team
    team = Team(
        name="Admin Test Team",
        description="Testing Admin permissions"
    )

    # Create Employee
    employee = User(
        name="Employee",
        email="employee_delete@test.com",
        hashed_password=hash_password("TestPassword@123")
    )

    test_db.add_all([team, employee])
    test_db.commit()

    test_db.refresh(team)
    test_db.refresh(employee)

    # Create Admin membership for test_user
    admin_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Admin"
    )

    # Create Employee membership
    membership = TeamMembership(
        user_id=employee.id,
        team_id=team.id,
        member_role="Employee"
    )

    test_db.add_all([admin_membership, membership])
    test_db.commit()
    test_db.refresh(membership)

    # Send DELETE request
    response = client.delete(
        f"/team-memberships/{membership.id}",
        headers=auth_headers
    )

    assert response.status_code == 403

    # Verify membership was not deleted
    existing_membership = test_db.get(
        TeamMembership,
        membership.id
    )

    assert existing_membership is not None


# Test 28: Employee cannot delete membership
def test_employee_cannot_delete_membership(client, test_db, test_user, auth_headers):

    # Create team
    team = Team(
        name="Employee Test Team",
        description="Testing Employee permissions"
    )

    # Create another Employee
    employee = User(
        name="Another Employee",
        email="another_employee_delete@test.com",
        hashed_password=hash_password("TestPassword@123")
    )

    test_db.add_all([team, employee])
    test_db.commit()

    test_db.refresh(team)
    test_db.refresh(employee)

    # Create Employee membership for test_user
    requester_membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Employee"
    )

    # Create target Employee membership
    membership = TeamMembership(
        user_id=employee.id,
        team_id=team.id,
        member_role="Employee"
    )

    test_db.add_all([requester_membership, membership])
    test_db.commit()
    test_db.refresh(membership)

    # Send DELETE request
    response = client.delete(
        f"/team-memberships/{membership.id}",
        headers=auth_headers
    )

    assert response.status_code == 403

    # Verify membership was not deleted
    existing_membership = test_db.get(
        TeamMembership,
        membership.id
    )

    assert existing_membership is not None


# Test 29: Non-member cannot delete membership
def test_non_member_cannot_delete_membership(client, test_db, test_user, auth_headers):

    # Create team
    team = Team(
        name="Non Member Test Team",
        description="Testing non-member permissions"
    )

    # Create Employee
    employee = User(
        name="Employee",
        email="nonmember_employee@test.com",
        hashed_password=hash_password("TestPassword@123")
    )

    test_db.add_all([team, employee])
    test_db.commit()

    test_db.refresh(team)
    test_db.refresh(employee)

    # Create only the target Employee membership
    membership = TeamMembership(
        user_id=employee.id,
        team_id=team.id,
        member_role="Employee"
    )

    test_db.add(membership)
    test_db.commit()
    test_db.refresh(membership)

    # test_user is not a member of this team
    response = client.delete(
        f"/team-memberships/{membership.id}",
        headers=auth_headers
    )

    assert response.status_code == 403

    # Verify membership was not deleted
    existing_membership = test_db.get(
        TeamMembership,
        membership.id
    )

    assert existing_membership is not None


# Test 30: Manager cannot delete their own membership
def test_manager_cannot_delete_own_membership(client, test_db, test_user, auth_headers):

    # Create team
    team = Team(
        name="Manager Test Team",
        description="Testing Manager permissions"
    )

    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # Create Manager membership for test_user
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=team.id,
        member_role="Manager"
    )

    test_db.add(membership)
    test_db.commit()
    test_db.refresh(membership)

    # Send DELETE request for own membership
    response = client.delete(
        f"/team-memberships/{membership.id}",
        headers=auth_headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Manager cannot delete their own membership"

    # Verify membership still exists
    existing_membership = test_db.get(
        TeamMembership,
        membership.id
    )

    assert existing_membership is not None


# Test 31: Delete non-existing membership
def test_delete_team_membership_not_found(client, test_user, auth_headers):

    response = client.delete(
        "/team-memberships/999",
        headers=auth_headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Team membership not found"
