# FastAPI To-Do App

A RESTful To-Do API built with FastAPI, SQLAlchemy, and JWT authentication. Supports user roles, to-do sharing, search, and pagination.

## Features

- JWT-based authentication (Bearer token)
- Role-based access control (`user` / `admin`)
- Create, read, update, delete to-dos
- Share to-dos with other users
- Search to-dos by title
- Paginated list responses
- SQLite database (zero-config, file-based)
- Auto-seeded admin account on first run

## Tech Stack

| Layer | Library |
|---|---|
| Framework | FastAPI 0.115 |
| Server | Uvicorn 0.30 |
| ORM | SQLAlchemy 2.0 |
| Validation | Pydantic 2.9 |
| Auth | python-jose (JWT) + bcrypt |
| Database | SQLite |

## Getting Started

### 1. Clone the repository

```bash
git clone <repository-url>
cd fastapi_to_do_app
```

### 2. Create and activate a virtual environment

**Windows**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the server

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`.

On first startup, a default admin account is created automatically:

| Field | Value |
|---|---|
| Username | `admin` |
| Password | `admin123` |

## Project Structure

```
fastapi_to_do_app/
├── app/
│   ├── main.py          # App entrypoint, router registration, startup hook
│   ├── database.py      # SQLAlchemy engine and session
│   ├── models.py        # ORM models (User, ToDo, todo_shares)
│   ├── schemas.py       # Pydantic request/response schemas
│   ├── auth.py          # JWT creation/verification, password hashing
│   └── routers/
│       ├── users.py     # Register, login, profile, user search
│       ├── todos.py     # CRUD, search, share, unshare
│       └── admin.py     # Admin-only delete endpoints
├── requirements.txt
└── todo_app.db          # SQLite database (auto-created)
```

## API Reference

All protected endpoints require the header:
```
Authorization: Bearer <token>
```

### Auth & Users

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/` | No | Health check |
| `POST` | `/api/users/register` | No | Register a new user |
| `POST` | `/api/users/login` | No | Login and get JWT token |
| `GET` | `/api/users/me` | Yes | Get current user profile |
| `GET` | `/api/users/search?q=` | Yes | Search users by username |

### To-Dos

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/todos/` | Yes | Create a to-do |
| `GET` | `/api/todos/` | Yes | List your to-dos (paginated) |
| `GET` | `/api/todos/search?q=` | Yes | Search your to-dos by title |
| `GET` | `/api/todos/shared-with-me` | Yes | List to-dos shared with you |
| `GET` | `/api/todos/{id}` | Yes | Get a specific to-do |
| `PUT` | `/api/todos/{id}` | Yes | Update a to-do (owner only) |
| `DELETE` | `/api/todos/{id}` | Yes | Delete a to-do (owner only) |
| `POST` | `/api/todos/{id}/share` | Yes | Share a to-do with users |
| `DELETE` | `/api/todos/{id}/share/{user_id}` | Yes | Remove a user from shared list |

**Pagination query params:** `page` (default: 1), `size` (default: 10, max: 100)

### Admin

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `DELETE` | `/api/admin/users/{id}` | Admin | Delete any user |
| `DELETE` | `/api/admin/todos/{id}` | Admin | Delete any to-do |

## Request / Response Examples

### Register
```json
POST /api/users/register
{
  "username": "john",
  "email": "john@example.com",
  "password": "secret123"
}
```

### Login
```json
POST /api/users/login
{
  "username": "john",
  "password": "secret123"
}
```
Response:
```json
{
  "access_token": "<jwt>",
  "token_type": "bearer"
}
```

### Create To-Do
```json
POST /api/todos/
{
  "title": "Buy groceries",
  "description": "Milk, eggs, bread"
}
```

### Update To-Do (all fields optional)
```json
PUT /api/todos/1
{
  "title": "Buy groceries (updated)",
  "completed": true
}
```

### Share To-Do
```json
POST /api/todos/1/share
{
  "user_ids": [2, 3]
}
```

## Business Rules

- Admin accounts **cannot** create to-dos
- Only the **owner** can update, delete, or share a to-do
- A to-do can be **viewed** by its owner or anyone it has been shared with
- Users cannot share a to-do with themselves
- Deleting a user cascades and removes all their to-dos


