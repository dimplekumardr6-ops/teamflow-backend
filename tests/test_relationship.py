
# =====================================================
# IMPORTS
# =====================================================

from app.models.user import User
from app.models.project import Project
from app.models.team import Team
from app.models.team_membership import TeamMembership

from app.core.security import hash_password

import pytest
from sqlalchemy.exc import IntegrityError


# =====================================================
# SECTION 1: TEAM - PROJECT RELATIONSHIP
# =====================================================

# Test 1: Verify that one team can have multiple projects
def test_team_has_multiple_projects(test_db,test_user):

    # Create a team
    team = Team(
        name="Testing Team",
        description="Team for pytest"
    )

    # Create two projects
    project1 = Project(name="Website",created_by=test_user.id)
    project2 = Project(name="Mobile App",created_by=test_user.id)

    # Associate both projects with the team
    team.projects.append(project1)
    team.projects.append(project2)

    # Save the team and projects
    test_db.add(team)
    test_db.commit()
    test_db.refresh(team)

    # Verify that the team has two projects
    assert len(team.projects) == 2


# =====================================================
# SECTION 2: TEAM DELETION TESTS
# =====================================================

# Test 2: Prevent deletion of a team containing projects
def test_delete_team_with_projects(
    client, test_db, test_user, auth_headers
):

    # Create a team
    team = Team(name="Backend Team")

    # Make the authenticated user the Manager of this team
    membership = TeamMembership(
        user=test_user,
        team=team,
        member_role="Manager"
    )

    # Create a project associated with the team
    project = Project(name="API Development",created_by=test_user.id)
    team.projects.append(project)

    # Save the team, membership and project
    test_db.add_all([team, membership])
    test_db.commit()
    test_db.refresh(team)

    # Send DELETE request with authentication headers
    response = client.delete(
        f"/teams/{team.id}",
        headers=auth_headers
    )

    # Verify that deletion is rejected because projects exist
    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Cannot delete team because it has existing projects"
    )


# Test 3: Successfully delete a team without projects
def test_delete_team_without_projects(
    client, test_db, test_user, auth_headers
):

    # Create a team without projects
    team = Team(name="Empty-team")

    # Make the authenticated user the Manager of this team
    membership = TeamMembership(
        user=test_user,
        team=team,
        member_role="Manager"
    )

    # Save the team and membership
    test_db.add_all([team, membership])
    test_db.commit()
    test_db.refresh(team)

    # Send DELETE request with authentication headers
    response = client.delete(
        f"/teams/{team.id}",
        headers=auth_headers
    )

    # Verify that the team is deleted successfully
    assert response.status_code == 204


# =====================================================
# SECTION 3: TEAM - USER RELATIONSHIP
# =====================================================

# Test 4: Verify multiple users with different team roles
def test_team_multiple_users_with_different_roles(test_db):

    # Create users with hashed passwords
    user1 = User(
        name="Dimple",
        email="dimple_test@gmail.com",
        hashed_password=hash_password("TestPassword@123")
    )

    user2 = User(
        name="Rahul",
        email="rahul_test@gmail.com",
        hashed_password=hash_password("TestPassword@123")
    )

    # Create a team
    team = Team(name="Backend Team")

    # Create memberships with different roles
    membership1 = TeamMembership(
        user=user1,
        team=team,
        member_role="Admin"
    )

    membership2 = TeamMembership(
        user=user2,
        team=team,
        member_role="Employee"
    )

    # Save users, team and memberships
    test_db.add_all([
        user1,
        user2,
        team,
        membership1,
        membership2
    ])
    test_db.commit()

    # Verify that the team has two memberships
    assert len(team.memberships) == 2

    # Verify the roles
    assert membership1.member_role == "Admin"
    assert membership2.member_role == "Employee"

    # Verify user-team relationship
    assert len(user1.memberships) == 1
    assert user1.memberships[0].team.name == "Backend Team"
    assert user1.memberships[0].member_role == "Admin"


# =====================================================
# SECTION 4: MEMBERSHIP - INVITER RELATIONSHIP
# =====================================================

# Test 5: Verify inviter and invited member relationship
def test_membership_inviter_relationship(test_db):

    # Create inviter
    inviter = User(
        name="Dimple",
        email="dimple_inviter@gmail.com",
        hashed_password=hash_password("TestPassword@123")
    )

    # Create invited member
    member = User(
        name="Rahul",
        email="rahul_member@gmail.com",
        hashed_password=hash_password("TestPassword@123")
    )

    # Create a team
    team = Team(name="Invitation Team")

    # Create membership and associate the inviter
    membership = TeamMembership(
        user=member,
        team=team,
        member_role="Employee",
        inviter=inviter
    )

    # Save all records
    test_db.add_all([
        inviter,
        member,
        team,
        membership
    ])
    test_db.commit()

    # Verify all relationships
    assert membership.user.name == "Rahul"
    assert membership.inviter.name == "Dimple"
    assert membership.team.name == "Invitation Team"


# =====================================================
# SECTION 5: DUPLICATE MEMBERSHIP VALIDATION
# =====================================================

# Test 6: Prevent duplicate membership for the same user and team
def test_duplicate_team_membership(test_db):

    # Create a user with a hashed password
    user = User(
        name="Dimple",
        email="dimple_duplicate@gmail.com",
        hashed_password=hash_password("TestPassword@123")
    )

    # Create a team
    team = Team(name="Duplicate Test Team")

    # Create the first membership
    membership1 = TeamMembership(
        user=user,
        team=team,
        member_role="Admin"
    )

    # Save the first membership
    test_db.add(membership1)
    test_db.commit()

    # Attempt to create another membership for the same user and team
    membership2 = TeamMembership(
        user=user,
        team=team,
        member_role="Employee"
    )

    test_db.add(membership2)

    # Database should reject duplicate user-team membership
    with pytest.raises(IntegrityError):
        test_db.commit()

    # Roll back the failed transaction
    test_db.rollback()
