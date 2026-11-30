

from app.models import Task, Team


# ============================================================
# 1. CREATE TASK API - POST /tasks/
# Only Manager and Admin can create tasks.
# Assigned user must belong to the same team.
# ============================================================

# Test successful task creation by Manager
def test_create_task_success(
    client, auth_headers, manager_membership,
    test_team, test_user, create_project
):
    project = create_project(
        "TeamFlow Project",
        test_team.id,
        test_user.id
    )

    response = client.post(
        "/tasks/",
        headers=auth_headers,
        json={
            "title": "Create login API",
            "description": "Implement login functionality",
            "project_id": project.id
        }
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Create login API"
    assert response.json()["status"] == "Created"
    assert response.json()["project_id"] == project.id
    assert response.json()["created_by"] == test_user.id


# Test successful task creation by Admin
def test_create_task_as_admin(
    client, auth_headers, admin_membership,
    test_team, test_user, create_project
):
    project = create_project(
        "Admin Project",
        test_team.id,
        test_user.id
    )

    response = client.post(
        "/tasks/",
        headers=auth_headers,
        json={
            "title": "Create database API",
            "description": "Database implementation",
            "project_id": project.id
        }
    )

    assert response.status_code == 201


# Employee should not be allowed to create tasks
def test_employee_cannot_create_task(
    client, auth_headers, employee_membership,
    test_team, test_user, create_project
):
    project = create_project(
        "Employee Project",
        test_team.id,
        test_user.id
    )

    response = client.post(
        "/tasks/",
        headers=auth_headers,
        json={
            "title": "Create API",
            "description": "API development",
            "project_id": project.id
        }
    )

    assert response.status_code == 403


# User who is not a member of the project's team cannot create tasks
def test_create_task_without_team_membership(
    client, auth_headers, test_db, test_user, create_project
):
    another_team = Team(
        name="Another Team",
        description="Another development team"
    )

    test_db.add(another_team)
    test_db.commit()
    test_db.refresh(another_team)

    project = create_project(
        "Another Team Project",
        another_team.id,
        test_user.id
    )

    response = client.post(
        "/tasks/",
        headers=auth_headers,
        json={
            "title": "Create API",
            "description": "API development",
            "project_id": project.id
        }
    )

    assert response.status_code == 403


# Project ID must refer to an existing project
def test_create_task_with_invalid_project(
    client, auth_headers, manager_membership
):
    response = client.post(
        "/tasks/",
        headers=auth_headers,
        json={
            "title": "Create API",
            "description": "API development",
            "project_id": 9999
        }
    )

    assert response.status_code == 404


# Manager can assign a task to another member of the same team
def test_create_task_assigned_to_team_member(
    client, auth_headers, manager_membership,
    second_employee_membership, test_team,
    test_user, second_test_user, create_project
):
    project = create_project(
        "Assignment Project",
        test_team.id,
        test_user.id
    )

    response = client.post(
        "/tasks/",
        headers=auth_headers,
        json={
            "title": "Test login API",
            "description": "Test login functionality",
            "project_id": project.id,
            "assigned_to": second_test_user.id
        }
    )

    assert response.status_code == 201
    assert response.json()["assigned_to"] == second_test_user.id


# Manager cannot assign a task to a user outside the team
def test_create_task_assigned_to_non_team_member(
    client, auth_headers, manager_membership,
    test_team, test_user, second_test_user, create_project
):
    project = create_project(
        "Assignment Project",
        test_team.id,
        test_user.id
    )

    response = client.post(
        "/tasks/",
        headers=auth_headers,
        json={
            "title": "Test login API",
            "description": "Test login functionality",
            "project_id": project.id,
            "assigned_to": second_test_user.id
        }
    )

    assert response.status_code == 400


# Tasks cannot be created in archived projects
def test_create_task_in_archived_project(
    client, auth_headers, manager_membership,
    test_db, test_team, test_user, create_project
):
    project = create_project(
        "Archived Project",
        test_team.id,
        test_user.id
    )

    project.is_archived = True
    test_db.commit()

    response = client.post(
        "/tasks/",
        headers=auth_headers,
        json={
            "title": "Create API",
            "description": "API development",
            "project_id": project.id
        }
    )

    assert response.status_code == 409


# Title validation should reject titles shorter than 3 characters
def test_create_task_invalid_title(
    client, auth_headers, manager_membership,
    test_team, test_user, create_project
):
    project = create_project(
        "Validation Project",
        test_team.id,
        test_user.id
    )

    response = client.post(
        "/tasks/",
        headers=auth_headers,
        json={
            "title": "AB",
            "description": "Invalid title",
            "project_id": project.id
        }
    )

    assert response.status_code == 422


# ============================================================
# 2. GET ALL TASKS API - GET /tasks/
# Users can view tasks belonging to their teams.
# Supports pagination and filtering.
# ============================================================

# Test retrieving all tasks
def test_get_all_tasks_success(
    client, auth_headers, manager_membership,
    test_team, test_user, create_project, create_task
):
    project = create_project(
        "Get Tasks Project",
        test_team.id,
        test_user.id
    )

    create_task(project.id, test_user.id)
    create_task(
        project.id,
        test_user.id,
        title="Implement registration"
    )

    response = client.get(
        "/tasks/",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


# Return an empty list when no tasks exist
def test_get_all_tasks_empty_list(
    client, auth_headers, manager_membership
):
    response = client.get(
        "/tasks/",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == []


# Test task pagination
def test_get_tasks_with_pagination(
    client, auth_headers, manager_membership,
    test_team, test_user, create_project, create_task
):
    project = create_project(
        "Pagination Project",
        test_team.id,
        test_user.id
    )

    for number in range(5):
        create_task(
            project.id,
            test_user.id,
            title=f"Task number {number}"
        )

    response = client.get(
        "/tasks/?page=1&limit=2",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


# Test filtering tasks by project ID
def test_get_tasks_filter_by_project(
    client, auth_headers, manager_membership,
    test_team, test_user, create_project, create_task
):
    project1 = create_project(
        "Project One",
        test_team.id,
        test_user.id
    )

    project2 = create_project(
        "Project Two",
        test_team.id,
        test_user.id
    )

    create_task(project1.id, test_user.id)
    create_task(project2.id, test_user.id)

    response = client.get(
        f"/tasks/?project_id={project1.id}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["project_id"] == project1.id


# Test filtering tasks by status
def test_get_tasks_filter_by_status(
    client, auth_headers, manager_membership,
    test_team, test_user, create_project, create_task
):
    project = create_project(
        "Status Filter Project",
        test_team.id,
        test_user.id
    )

    create_task(
        project.id, test_user.id, status="Created"
    )
    create_task(
        project.id, test_user.id, status="Completed"
    )

    response = client.get(
        "/tasks/?task_status=Completed",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "Completed"


# Invalid status filter should return validation error
def test_get_tasks_invalid_status(
    client, auth_headers, manager_membership
):
    response = client.get(
        "/tasks/?task_status=Pending",
        headers=auth_headers
    )

    assert response.status_code == 422


# Unauthenticated users cannot retrieve tasks
def test_get_tasks_without_authentication(client):
    response = client.get("/tasks/")

    assert response.status_code == 401


# ============================================================
# 3. GET TASK BY ID API - GET /tasks/{task_id}
# User must belong to the task's team.
# ============================================================

# Test retrieving an existing task
def test_get_task_by_id_success(
    client, auth_headers, manager_membership,
    test_team, test_user, create_project, create_task
):
    project = create_project(
        "Get Task Project",
        test_team.id,
        test_user.id
    )

    task = create_task(project.id, test_user.id)

    response = client.get(
        f"/tasks/{task.id}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["id"] == task.id


# Task ID that does not exist should return 404
def test_get_task_by_id_not_found(
    client, auth_headers, manager_membership
):
    response = client.get(
        "/tasks/9999",
        headers=auth_headers
    )

    assert response.status_code == 404


# User outside the team should not access the task
def test_get_task_by_id_non_team_member(
    client, auth_headers, test_db, test_user,
    create_project, create_task
):
    another_team = Team(
        name="Private Team",
        description="Private team"
    )

    test_db.add(another_team)
    test_db.commit()
    test_db.refresh(another_team)

    project = create_project(
        "Private Project",
        another_team.id,
        test_user.id
    )

    task = create_task(project.id, test_user.id)

    response = client.get(
        f"/tasks/{task.id}",
        headers=auth_headers
    )

    assert response.status_code == 404


# ============================================================
# 4. UPDATE TASK API - PUT /tasks/{task_id}
# Manager and Admin can update all task fields.
# Employee can update status only for assigned tasks.
# ============================================================

# Manager can update task details
def test_update_task_as_manager(
    client, auth_headers, manager_membership,
    test_team, test_user, create_project, create_task
):
    project = create_project(
        "Update Project",
        test_team.id,
        test_user.id
    )

    task = create_task(project.id, test_user.id)

    response = client.put(
        f"/tasks/{task.id}",
        headers=auth_headers,
        json={
            "title": "Updated login API",
            "description": "Updated description",
            "status": "Completed",
            "assigned_to": None
        }
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated login API"
    assert response.json()["status"] == "Completed"


# Admin can update task details
def test_update_task_as_admin(
    client, auth_headers, admin_membership,
    test_team, test_user, create_project, create_task
):
    project = create_project(
        "Admin Update Project",
        test_team.id,
        test_user.id
    )

    task = create_task(project.id, test_user.id)

    response = client.put(
        f"/tasks/{task.id}",
        headers=auth_headers,
        json={
            "title": "Admin updated task",
            "description": "Updated by admin",
            "status": "Assigned",
            "assigned_to": None
        }
    )

    assert response.status_code == 200


# Employee can update status of their assigned task
def test_employee_updates_assigned_task_status(
    client, auth_headers, employee_membership,
    test_team, test_user, create_project, create_task
):
    project = create_project(
        "Employee Update Project",
        test_team.id,
        test_user.id
    )

    task = create_task(
        project.id,
        test_user.id,
        assigned_to=test_user.id
    )

    response = client.put(
        f"/tasks/{task.id}",
        headers=auth_headers,
        json={
            "title": "Original title",
            "description": "Original description",
            "status": "Completed",
            "assigned_to": test_user.id
        }
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Completed"


# Employee cannot update a task assigned to another user
def test_employee_cannot_update_unassigned_task(
    client, auth_headers, employee_membership,
    second_test_user, test_team, test_user,
    create_project, create_task
):
    project = create_project(
        "Employee Permission Project",
        test_team.id,
        test_user.id
    )

    task = create_task(
        project.id,
        test_user.id,
        assigned_to=second_test_user.id
    )

    response = client.put(
        f"/tasks/{task.id}",
        headers=auth_headers,
        json={
            "title": "Updated title",
            "description": "Updated description",
            "status": "Completed",
            "assigned_to": second_test_user.id
        }
    )

    assert response.status_code == 403


# Updating a task that does not exist should return 404
def test_update_task_not_found(
    client, auth_headers, manager_membership
):
    response = client.put(
        "/tasks/9999",
        headers=auth_headers,
        json={
            "title": "Updated title",
            "description": "Updated description",
            "status": "Completed",
            "assigned_to": None
        }
    )

    assert response.status_code == 404


# Tasks in archived projects cannot be updated
def test_update_task_in_archived_project(
    client, auth_headers, manager_membership,
    test_db, test_team, test_user, create_project, create_task
):
    project = create_project(
        "Archived Update Project",
        test_team.id,
        test_user.id
    )

    task = create_task(project.id, test_user.id)

    project.is_archived = True
    test_db.commit()

    response = client.put(
        f"/tasks/{task.id}",
        headers=auth_headers,
        json={
            "title": "Updated title",
            "description": "Updated description",
            "status": "Completed",
            "assigned_to": None
        }
    )

    assert response.status_code == 409


# Invalid task status should return validation error
def test_update_task_invalid_status(
    client, auth_headers, manager_membership,
    test_team, test_user, create_project, create_task
):
    project = create_project(
        "Invalid Status Project",
        test_team.id,
        test_user.id
    )

    task = create_task(project.id, test_user.id)

    response = client.put(
        f"/tasks/{task.id}",
        headers=auth_headers,
        json={
            "title": "Updated title",
            "description": "Updated description",
            "status": "Pending",
            "assigned_to": None
        }
    )

    assert response.status_code == 422


# ============================================================
# 5. UPDATE TASK STATUS API - PATCH /tasks/{task_id}/status
# Manager and Admin can update any task status.
# Employee can update only their assigned task status.
# ============================================================

# Manager can update task status
def test_update_task_status_as_manager(
    client, auth_headers, manager_membership,
    test_team, test_user, create_project, create_task
):
    project = create_project(
        "Manager Status Project",
        test_team.id,
        test_user.id
    )

    task = create_task(project.id, test_user.id)

    response = client.patch(
        f"/tasks/{task.id}/status",
        headers=auth_headers,
        json={"status": "Completed"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Completed"


# Admin can update task status
def test_update_task_status_as_admin(
    client, auth_headers, admin_membership,
    test_team, test_user, create_project, create_task
):
    project = create_project(
        "Admin Status Project",
        test_team.id,
        test_user.id
    )

    task = create_task(project.id, test_user.id)

    response = client.patch(
        f"/tasks/{task.id}/status",
        headers=auth_headers,
        json={"status": "Assigned"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Assigned"


# Employee can update status of their assigned task
def test_employee_updates_assigned_task_status_patch(
    client, auth_headers, employee_membership,
    test_team, test_user, create_project, create_task
):
    project = create_project(
        "Employee Status Project",
        test_team.id,
        test_user.id
    )

    task = create_task(
        project.id,
        test_user.id,
        assigned_to=test_user.id
    )

    response = client.patch(
        f"/tasks/{task.id}/status",
        headers=auth_headers,
        json={"status": "Completed"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Completed"


# Employee cannot update status of another employee's task
def test_employee_cannot_update_other_employee_task_status(
    client, auth_headers, employee_membership,
    second_test_user, test_team, test_user,
    create_project, create_task
):
    project = create_project(
        "Other Employee Task Project",
        test_team.id,
        test_user.id
    )

    task = create_task(
        project.id,
        test_user.id,
        assigned_to=second_test_user.id
    )

    response = client.patch(
        f"/tasks/{task.id}/status",
        headers=auth_headers,
        json={"status": "Completed"}
    )

    assert response.status_code == 403


# Updating status of a missing task should return 404
def test_update_task_status_not_found(
    client, auth_headers, manager_membership
):
    response = client.patch(
        "/tasks/9999/status",
        headers=auth_headers,
        json={"status": "Completed"}
    )

    assert response.status_code == 404


# Invalid status should return validation error
def test_update_task_status_invalid_value(
    client, auth_headers, manager_membership
):
    response = client.patch(
        "/tasks/9999/status",
        headers=auth_headers,
        json={"status": "Pending"}
    )

    assert response.status_code == 422


# Tasks in archived projects cannot have their status changed
def test_update_task_status_in_archived_project(
    client, auth_headers, manager_membership,
    test_db, test_team, test_user, create_project, create_task
):
    project = create_project(
        "Archived Status Project",
        test_team.id,
        test_user.id
    )

    task = create_task(project.id, test_user.id)

    project.is_archived = True
    test_db.commit()

    response = client.patch(
        f"/tasks/{task.id}/status",
        headers=auth_headers,
        json={"status": "Completed"}
    )

    assert response.status_code == 409


# ============================================================
# 6. DELETE TASK API - DELETE /tasks/{task_id}
# Only Manager and Admin can delete tasks.
# Employees cannot delete tasks.
# ============================================================

# Manager can delete a task
def test_delete_task_as_manager(
    client, auth_headers, manager_membership,
    test_team, test_user, create_project, create_task, test_db
):
    project = create_project(
        "Manager Delete Project",
        test_team.id,
        test_user.id
    )

    task = create_task(project.id, test_user.id)
    task_id = task.id

    response = client.delete(
        f"/tasks/{task_id}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert test_db.get(Task, task_id) is None


# Admin can delete a task
def test_delete_task_as_admin(
    client, auth_headers, admin_membership,
    test_team, test_user, create_project, create_task, test_db
):
    project = create_project(
        "Admin Delete Project",
        test_team.id,
        test_user.id
    )

    task = create_task(project.id, test_user.id)
    task_id = task.id

    response = client.delete(
        f"/tasks/{task_id}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert test_db.get(Task, task_id) is None


# Employee cannot delete a task
def test_employee_cannot_delete_task(
    client, auth_headers, employee_membership,
    test_team, test_user, create_project, create_task
):
    project = create_project(
        "Employee Delete Project",
        test_team.id,
        test_user.id
    )

    task = create_task(project.id, test_user.id)

    response = client.delete(
        f"/tasks/{task.id}",
        headers=auth_headers
    )

    assert response.status_code == 403


# Deleting a task that does not exist should return 404
def test_delete_task_not_found(
    client, auth_headers, manager_membership
):
    response = client.delete(
        "/tasks/9999",
        headers=auth_headers
    )

    assert response.status_code == 404


# Tasks in archived projects cannot be deleted
def test_delete_task_in_archived_project(
    client, auth_headers, manager_membership,
    test_db, test_team, test_user, create_project, create_task
):
    project = create_project(
        "Archived Delete Project",
        test_team.id,
        test_user.id
    )

    task = create_task(project.id, test_user.id)

    project.is_archived = True
    test_db.commit()

    response = client.delete(
        f"/tasks/{task.id}",
        headers=auth_headers
    )

    assert response.status_code == 409


# Unauthenticated users cannot delete tasks
def test_delete_task_without_authentication(client):
    response = client.delete("/tasks/1")

    assert response.status_code == 401
