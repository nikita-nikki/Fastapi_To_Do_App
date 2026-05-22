from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


# ── User Schemas ────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}


class UserSearchResponse(BaseModel):
    id: int
    username: str
    email: str

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ── ToDo Schemas ────────────────────────────────────────────────────────────

class ToDoCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None


class ToDoUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    completed: Optional[bool] = None


class ToDoResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    completed: bool
    owner_id: int
    created_at: datetime
    shared_with: List[UserSearchResponse] = []

    model_config = {"from_attributes": True}


class ToDoShareRequest(BaseModel):
    user_ids: List[int] = Field(..., min_length=1)


# ── Pagination ──────────────────────────────────────────────────────────────

class PaginatedToDoResponse(BaseModel):
    items: List[ToDoResponse]
    total: int
    page: int
    size: int
    pages: int
