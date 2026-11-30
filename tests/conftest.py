import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.dependencies.database import get_db
from app.database.connection import Base,test_engine,TestSessionLocal
from app.models import User,Team,TeamMembership,Project,Task
from app.core.security import create_access_token,hash_password


@pytest.fixture
def test_db():
     ## SETUP
     # Remove old test tables
     Base.metadata.drop_all(bind=test_engine)
     #create fresh test tables
     Base.metadata.create_all(bind=test_engine)
      # Create a test database session
     db = TestSessionLocal()

     try:
          yield db
     finally:
          ## TEARDOWN
          db.close()
          Base.metadata.drop_all(bind=test_engine)

@pytest.fixture
def client(test_db):
    def override_get_db():
         yield test_db
    app.dependency_overrides[get_db]=override_get_db
    try:
        with TestClient(app) as test_client:
             yield test_client
    finally:
        app.dependency_overrides.clear()

@pytest.fixture
def test_user(test_db,current_test_password):
    user = User(
        name="Rahul kumar",
        email="rahul_test@gmail.com",
        hashed_password=hash_password(current_test_password)
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture
def auth_headers(test_user):
    token = create_access_token(test_user.id)

    return {
        "Authorization": f"Bearer {token}"
    }


@pytest.fixture
def current_test_password():
    return "OldPassword123!"


@pytest.fixture
def new_test_password():
    return "NewPassword456!"

# ============================================================
# PROJECT TEST FIXTURES
# ============================================================

# Create a test team
@pytest.fixture
def test_team(test_db):
    team = Team(
        name="Development Team",
        description="Backend development team"
    )

    # Insert the team into the test database
    test_db.add(team)
    test_db.commit()

    # Retrieve the generated team ID
    test_db.refresh(team)

    return team


# Create Manager membership for the existing test user
@pytest.fixture
def manager_membership(test_db, test_user, test_team):
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=test_team.id,
        member_role="Manager",
        designation="Team Lead"
    )

    # Save the membership in the test database
    test_db.add(membership)
    test_db.commit()
    test_db.refresh(membership)

    return membership


# Create Employee membership for the test user
@pytest.fixture
def employee_membership(test_db, test_user, test_team):

    membership = TeamMembership(
        user_id=test_user.id,
        team_id=test_team.id,
        member_role="Employee",
        designation="Python Developer"
    )

    # Save Employee membership
    test_db.add(membership)
    test_db.commit()
    test_db.refresh(membership)

    return membership

@pytest.fixture
def admin_membership(test_db, test_user, test_team):
    membership = TeamMembership(
        user_id=test_user.id,
        team_id=test_team.id,
        member_role="Admin",
        designation="Backend Developer"
    )

    test_db.add(membership)
    test_db.commit()
    test_db.refresh(membership)

    return membership

@pytest.fixture
def create_project(test_db):

    def _create_project(name, team_id, user_id):

        project = Project(
            name=name,
            description="Test project",
            team_id=team_id,
            created_by=user_id,
            status="Created",
            is_archived=False
        )

        test_db.add(project)
        test_db.commit()
        test_db.refresh(project)

        return project

    return _create_project

# ============================================================
# ADDITIONAL TASK TEST FIXTURES
# ============================================================

# Create a second user for task assignment tests
@pytest.fixture
def second_test_user(test_db):
    user = User(
        name="Priya Sharma",
        email="priya_test@gmail.com",
        hashed_password=hash_password("PriyaPassword123!")
    )

    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)

    return user


# Add the second user to the team as an Employee
@pytest.fixture
def second_employee_membership(test_db, second_test_user, test_team):
    membership = TeamMembership(
        user_id=second_test_user.id,
        team_id=test_team.id,
        member_role="Employee",
        designation="QA Engineer"
    )

    test_db.add(membership)
    test_db.commit()
    test_db.refresh(membership)

    return membership

# Create a task directly in the test database
@pytest.fixture
def create_task(test_db):

    def _create_task(
        project_id,
        created_by,
        assigned_to=None,
        title="Write test cases",
        status="Created"
    ):

        task = Task(
            title=title,
            description="Task created for testing",
            status=status,
            project_id=project_id,
            assigned_to=assigned_to,
            created_by=created_by
        )

        # Save task
        test_db.add(task)
        test_db.commit()

        # Retrieve generated task ID
        test_db.refresh(task)

        return task

    return _create_task