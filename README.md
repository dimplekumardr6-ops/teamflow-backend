# 🚀 TeamFlow – Team Collaboration & Project Management API

**TeamFlow** is a backend RESTful API application built using **Python and FastAPI** to manage teams, team members, projects, and tasks.

The main goal of this project is to develop a structured and secure backend system that supports user authentication, team management, role-based access control, and project collaboration.

This project focuses on backend development practices, database management, API security, and automated testing.

---

## 🎯 Project Objectives

- Build RESTful APIs using FastAPI.
- Implement secure user authentication using JWT.
- Implement role-based access control (RBAC).
- Manage teams and team memberships.
- Manage projects and tasks.
- Integrate a relational database using SQLAlchemy ORM.
- Write automated API tests using Pytest.
- Follow modular backend architecture and clean coding practices.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API development |
| SQLAlchemy | ORM and database operations |
| Pydantic | Data validation |
| MySQL | Relational database |
| JWT | Authentication |
| Password Hashing | Secure password storage |
| Pytest | Automated testing |
| HTTPX | API testing |
| Git & GitHub | Version control |

## ✨ Key Features

### 1. User Authentication & Security

- User registration and login.
- Password hashing and verification.
- JWT-based authentication.
- Protected API endpoints.
- Token-based user identification.

### 2. Team Management

- Create teams.
- Retrieve team details.
- Update team information.
- Delete teams.
- Manage team ownership.

### 3. Role-Based Access Control (RBAC)

TeamFlow implements three team-level roles:

| Role | Responsibility |
|---|---|
| Manager | Manages the team and its members |
| Admin | Handles delegated team administration |
| Employee | Accesses permitted team resources and tasks |

**Important:** A user's role is specific to each team. The same user can be an Admin in one team and an Employee in another team.

The team creator becomes the initial Manager.

### 4. Team Membership

- Associate users with teams.
- Manage team membership.
- Assign team-level roles.
- Enforce membership-based permissions.

### 5. Project Management

- Create and manage projects.
- Associate projects with teams.
- Organize team activities.

### 6. Task Management

- Create and assign tasks.
- Track task information.
- Manage task status and updates.

### 7. Automated API Testing

- Unit and API testing using Pytest.
- Test successful and unsuccessful requests.
- Validate HTTP response status codes.
- Test authentication and authorization.
- Use fixtures for reusable test setup.
- Use a separate test database through dependency overrides.

## 🏗️ Architecture Overview

TeamFlow follows a modular backend architecture.

```text
Client (Swagger UI)
           |
           v
       FastAPI
           |
           v
      API Routers
           |
           v
   Authentication & RBAC
           |
           v
      Service Logic
           |
           v
     SQLAlchemy ORM
           |
           v
      MySQL Database
```

## 🔐 Authentication Flow

1. A user registers with their details.
2. The password is hashed before storing it in the database.
3. The user logs in using their credentials.
4. The application verifies the password.
5. A JWT access token is generated.
6. The client sends the token with protected API requests.
7. The application verifies the token and identifies the user.

## 🧪 Testing

TeamFlow uses **Pytest and HTTPX** for automated API testing.

Testing covers:

- API endpoint functionality.
- Request and response validation.
- Authentication and authorization.
- Database operations.
- Error handling.
- Role-based permissions.

Run tests using:

```bash
pytest -v
```

## ⚙️ Installation & Setup

### Prerequisites

- Python 3.10+
- MySQL
- Git
- Virtual environment

### 1. Clone the repository

```bash
git clone https://github.com/dimplekumardr6-ops/teamflow-backend.git
```

### 2. Navigate to the project

```bash
cd TeamFlow
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the virtual environment

**Windows:**

```bash
venv\Scripts\activate
```

**Linux / macOS:**

```bash
source venv/bin/activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure environment variables

Create a `.env` file in the project root.

```env
DATABASE_URL=your_database_connection_string
SECRET_KEY=your_secret_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Replace the placeholder values with your local configuration. Never commit real secrets or database passwords to GitHub.

### 7. Run the application

```bash
uvicorn app.main:app --reload
```

### 8. API Documentation
Once the server starts, access:
```
Swagger UI: http://127.0.0.1:8000/docs

ReDoc: http://127.0.0.1:8000/redoc
```

You can interact with and test the APIs using Swagger UI 

## 📂 Project Structure

```text
TeamFlow/
│
├── app/
│   ├── main.py
│   │
│   ├── models/
│   ├── schemas/
│   ├── routers/
│   ├── services/
│   ├── core/
│   ├── database/
│   └── dependencies/
│
├── tests/
│   ├── conftest.py
│   ├── test_users.py
│   ├── test_teams.py
│   └── test_memberships.py
│
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

*The structure above is a suggested representation; adjust it to match the actual folders and files in your repository.*

## 📈 Development Progress

| Module | Status |
|---|---|
| User CRUD APIs | Completed |
| JWT Authentication | Implemented |
| Password Hashing | Implemented |
| Team APIs | Completed |
| Team API Testing | Completed |
| Team Membership APIs | In Progress |
| Role-Based Authorization | In Development |
| Project APIs | Upcoming |
| Task APIs | Upcoming |
| Comprehensive Pytest Coverage | In Progress |

## 🚀 Future Enhancements

- Complete team membership management.
- Complete project and task management APIs.
- Strengthen role-based authorization across all modules.
- Expand automated test coverage.
- Add pagination, filtering, and sorting wherever required.
- Improve error handling and API documentation.
- Explore microservices architecture as a future enhancement.

## 💡 Key Learnings

Through TeamFlow, I am gaining practical experience in:

- Designing RESTful APIs.
- Building backend applications using FastAPI.
- Implementing JWT authentication.
- Understanding role-based authorization.
- Managing relational database relationships using SQLAlchemy.
- Writing automated tests using Pytest.
- Debugging API and database errors.
- Managing source code using Git and GitHub.

## 👨‍💻 Author

**Dimple Kumar**

Entry-Level Backend Developer. | Python | FastAPI | Django | SQL

**Skills:** Python | Django | FastAPI | REST APIs | SQL | MySQL | SQLAlchemy | Pytest | Git & GitHub

---

⭐ If you find this project interesting, feel free to explore the repository and share your feedback.

**TeamFlow – Building structured, secure, and scalable backend applications.**
