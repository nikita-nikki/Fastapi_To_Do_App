from fastapi import FastAPI
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.database import Base, engine, SessionLocal
from app.models import User
from app.routers import admin, todos, users

# ── Create the FastAPI application ──────────────────────────────────────────

app = FastAPI(
    title="FastAPI To-Do App",
    description="A To-Do application with user roles, sharing, search, and pagination.",
    version="1.0.0",
    docs_url=None,     # Swagger UI disabled
    redoc_url=None,    # ReDoc disabled
)

# ── Include Routers ─────────────────────────────────────────────────────────

app.include_router(users.router)
app.include_router(todos.router)
app.include_router(admin.router)


# ── Startup: Create tables & seed admin ─────────────────────────────────────

@app.on_event("startup")
def on_startup():
    """Create database tables and seed a default admin user if none exists."""
    Base.metadata.create_all(bind=engine)

    db: Session = SessionLocal()
    try:
        # Seed default admin if no admin exists
        existing_admin = db.query(User).filter(User.role == "admin").first()
        if not existing_admin:
            admin_user = User(
                username="admin",
                email="admin@todoapp.com",
                hashed_password=hash_password("admin123"),
                role="admin",
            )
            db.add(admin_user)
            db.commit()
            print("[OK] Default admin created -- username: admin, password: admin123")
        else:
            print("[INFO] Admin user already exists, skipping seed.")
    finally:
        db.close()


# ── Health Check ────────────────────────────────────────────────────────────

@app.get("/")
def health_check():
    return {"status": "ok", "message": "FastAPI To-Do App is running"}
