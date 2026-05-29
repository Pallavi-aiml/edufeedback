from fastapi import APIRouter, Depends
from typing import List
from app.models.user import User
from app.schemas.auth import UserOut
from app.middleware.auth_middleware import require_admin

router = APIRouter(prefix="/users", tags=["Users (Admin)"])


@router.get("/", response_model=List[UserOut])
async def list_users(admin: User = Depends(require_admin)):
    """Admin only: List all registered users."""
    users = await User.find().sort(-User.created_at).to_list()
    return [
        UserOut(
            id=str(u.id),
            name=u.name,
            email=u.email,
            role=u.role,
            created_at=u.created_at,
        )
        for u in users
    ]


@router.get("/students", response_model=List[UserOut])
async def list_students(admin: User = Depends(require_admin)):
    """Admin only: List all student accounts."""
    students = await User.find(User.role == "student").sort(-User.created_at).to_list()
    return [
        UserOut(
            id=str(u.id),
            name=u.name,
            email=u.email,
            role=u.role,
            created_at=u.created_at,
        )
        for u in students
    ]


@router.patch("/{user_id}/deactivate")
async def deactivate_user(user_id: str, admin: User = Depends(require_admin)):
    """Admin only: Deactivate a user account."""
    from fastapi import HTTPException
    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False
    await user.save()
    return {"message": f"User {user.email} deactivated"}


@router.patch("/{user_id}/activate")
async def activate_user(user_id: str, admin: User = Depends(require_admin)):
    """Admin only: Reactivate a user account."""
    from fastapi import HTTPException
    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = True
    await user.save()
    return {"message": f"User {user.email} activated"}
