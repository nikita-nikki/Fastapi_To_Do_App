import math

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_user
from app.database import get_db
from app.models import ToDo, User
from app.schemas import (
    PaginatedToDoResponse,
    ToDoCreate,
    ToDoResponse,
    ToDoShareRequest,
    ToDoUpdate,
)

router = APIRouter(prefix="/api/todos", tags=["ToDos"])


# ── Create ──────────────────────────────────────────────────────────────────

@router.post("/", response_model=ToDoResponse, status_code=status.HTTP_201_CREATED)
def create_todo(
    todo_data: ToDoCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new to-do item. Admins are not allowed to create to-dos."""
    if current_user.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins cannot create to-do items",
        )

    new_todo = ToDo(
        title=todo_data.title,
        description=todo_data.description,
        owner_id=current_user.id,
    )
    db.add(new_todo)
    db.commit()
    db.refresh(new_todo)
    return new_todo


# ── Read (Paginated List) ──────────────────────────────────────────────────

@router.get("/", response_model=PaginatedToDoResponse)
def list_todos(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List the current user's to-do items with pagination."""
    query = (
        db.query(ToDo)
        .options(joinedload(ToDo.shared_with))
        .filter(ToDo.owner_id == current_user.id)
        .order_by(ToDo.created_at.desc())
    )

    total = query.count()
    pages = math.ceil(total / size) if total > 0 else 1
    items = query.offset((page - 1) * size).limit(size).all()

    # Deduplicate items (joinedload can cause duplicates)
    seen_ids = set()
    unique_items = []
    for item in items:
        if item.id not in seen_ids:
            seen_ids.add(item.id)
            unique_items.append(item)

    return PaginatedToDoResponse(
        items=unique_items,
        total=total,
        page=page,
        size=size,
        pages=pages,
    )


# ── Search ──────────────────────────────────────────────────────────────────

@router.get("/search", response_model=PaginatedToDoResponse)
def search_todos(
    q: str = Query(..., min_length=1, description="Search query for title"),
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Search the current user's to-do items by title."""
    query = (
        db.query(ToDo)
        .options(joinedload(ToDo.shared_with))
        .filter(
            ToDo.owner_id == current_user.id,
            ToDo.title.ilike(f"%{q}%"),
        )
        .order_by(ToDo.created_at.desc())
    )

    total = query.count()
    pages = math.ceil(total / size) if total > 0 else 1
    items = query.offset((page - 1) * size).limit(size).all()

    seen_ids = set()
    unique_items = []
    for item in items:
        if item.id not in seen_ids:
            seen_ids.add(item.id)
            unique_items.append(item)

    return PaginatedToDoResponse(
        items=unique_items,
        total=total,
        page=page,
        size=size,
        pages=pages,
    )


# ── Shared With Me ──────────────────────────────────────────────────────────

@router.get("/shared-with-me", response_model=list[ToDoResponse])
def shared_with_me(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all to-do items that other users have shared with the current user."""
    todos = (
        db.query(ToDo)
        .options(joinedload(ToDo.shared_with))
        .filter(ToDo.shared_with.any(User.id == current_user.id))
        .order_by(ToDo.created_at.desc())
        .all()
    )

    # Deduplicate
    seen_ids = set()
    unique_items = []
    for item in todos:
        if item.id not in seen_ids:
            seen_ids.add(item.id)
            unique_items.append(item)

    return unique_items


# ── Read Single ─────────────────────────────────────────────────────────────

@router.get("/{todo_id}", response_model=ToDoResponse)
def get_todo(
    todo_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific to-do by ID. Must be owner or have it shared with you."""
    todo = (
        db.query(ToDo)
        .options(joinedload(ToDo.shared_with))
        .filter(ToDo.id == todo_id)
        .first()
    )
    if not todo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="To-do not found")

    # Check access: owner or shared
    is_owner = todo.owner_id == current_user.id
    is_shared = any(u.id == current_user.id for u in todo.shared_with)

    if not is_owner and not is_shared:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    return todo


# ── Update ──────────────────────────────────────────────────────────────────

@router.put("/{todo_id}", response_model=ToDoResponse)
def update_todo(
    todo_id: int,
    todo_data: ToDoUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a to-do item. Only the owner can update."""
    todo = (
        db.query(ToDo)
        .options(joinedload(ToDo.shared_with))
        .filter(ToDo.id == todo_id)
        .first()
    )
    if not todo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="To-do not found")

    if todo.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the owner can update this to-do")

    # Apply partial updates
    update_data = todo_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(todo, key, value)

    db.commit()
    db.refresh(todo)
    return todo


# ── Delete ──────────────────────────────────────────────────────────────────

@router.delete("/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_todo(
    todo_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a to-do item. Only the owner can delete."""
    todo = db.query(ToDo).filter(ToDo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="To-do not found")

    if todo.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the owner can delete this to-do")

    db.delete(todo)
    db.commit()


# ── Share ───────────────────────────────────────────────────────────────────

@router.post("/{todo_id}/share", response_model=ToDoResponse)
def share_todo(
    todo_id: int,
    share_data: ToDoShareRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Share a to-do with one or more users. Only the owner can share."""
    todo = (
        db.query(ToDo)
        .options(joinedload(ToDo.shared_with))
        .filter(ToDo.id == todo_id)
        .first()
    )
    if not todo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="To-do not found")

    if todo.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the owner can share this to-do")

    # Find the users to share with
    users_to_share = db.query(User).filter(User.id.in_(share_data.user_ids)).all()

    if len(users_to_share) != len(share_data.user_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or more user IDs are invalid",
        )

    # Don't allow sharing with yourself
    for user in users_to_share:
        if user.id == current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot share a to-do with yourself",
            )

    # Add users to shared list (avoid duplicates)
    existing_shared_ids = {u.id for u in todo.shared_with}
    for user in users_to_share:
        if user.id not in existing_shared_ids:
            todo.shared_with.append(user)

    db.commit()
    db.refresh(todo)
    return todo


# ── Unshare ─────────────────────────────────────────────────────────────────

@router.delete("/{todo_id}/share/{user_id}", response_model=ToDoResponse)
def unshare_todo(
    todo_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove a user from the shared list of a to-do. Only the owner can unshare."""
    todo = (
        db.query(ToDo)
        .options(joinedload(ToDo.shared_with))
        .filter(ToDo.id == todo_id)
        .first()
    )
    if not todo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="To-do not found")

    if todo.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the owner can manage sharing")

    user_to_remove = db.query(User).filter(User.id == user_id).first()
    if not user_to_remove:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if user_to_remove not in todo.shared_with:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This to-do is not shared with that user",
        )

    todo.shared_with.remove(user_to_remove)
    db.commit()
    db.refresh(todo)
    return todo
