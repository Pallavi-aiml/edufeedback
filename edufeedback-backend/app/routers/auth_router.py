from fastapi import APIRouter
from app.schemas.auth import SignupRequest, LoginRequest, TokenResponse, UserOut
from app.services.auth_service import signup_user, login_user
from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from fastapi import Depends

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", response_model=TokenResponse, status_code=201)
async def signup(data: SignupRequest):
    """Register a new student account."""
    return await signup_user(data)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest):
    """Login and receive JWT token."""
    return await login_user(data)


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get the currently authenticated user's profile."""
    return UserOut(
        id=str(current_user.id),
        name=current_user.name,
        email=current_user.email,
        role=current_user.role,
        created_at=current_user.created_at,
    )
