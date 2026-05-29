from fastapi import APIRouter, Depends
from typing import List
from app.schemas.course import CourseCreate, CourseUpdate, CourseOut
from app.services import course_service
from app.middleware.auth_middleware import get_current_user, require_admin
from app.models.user import User

router = APIRouter(prefix="/courses", tags=["Courses"])


@router.get("/", response_model=List[CourseOut])
async def list_courses(current_user: User = Depends(get_current_user)):
    """
    - Admin: returns ALL courses (active + inactive)
    - Student: returns only active courses
    """
    active_only = current_user.role == "student"
    return await course_service.get_all_courses(active_only=active_only)


@router.get("/{course_id}", response_model=CourseOut)
async def get_course(
    course_id: str,
    current_user: User = Depends(get_current_user),
):
    """Get details of a single course by ID."""
    return await course_service.get_course_by_id(course_id)


@router.post("/", response_model=CourseOut, status_code=201)
async def create_course(
    data: CourseCreate,
    admin: User = Depends(require_admin),
):
    """Admin only: Create a new course."""
    return await course_service.create_course(data, admin)


@router.put("/{course_id}", response_model=CourseOut)
async def update_course(
    course_id: str,
    data: CourseUpdate,
    admin: User = Depends(require_admin),
):
    """Admin only: Update course details."""
    return await course_service.update_course(course_id, data, admin)


@router.delete("/{course_id}")
async def delete_course(
    course_id: str,
    admin: User = Depends(require_admin),
):
    """Admin only: Delete a course."""
    return await course_service.delete_course(course_id, admin)
