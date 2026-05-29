from fastapi import HTTPException, status
from app.models.course import Course
from app.models.user import User
from app.schemas.course import CourseCreate, CourseUpdate, CourseOut
from datetime import datetime
from typing import List, Optional


def _course_to_out(c: Course) -> CourseOut:
    return CourseOut(
        id=str(c.id),
        title=c.title,
        code=c.code,
        instructor=c.instructor,
        description=c.description,
        category=c.category,
        credits=c.credits,
        admin_id=c.admin_id,
        active=c.active,
        enrolled_count=c.enrolled_count,
        created_at=c.created_at,
        updated_at=c.updated_at,
    )


async def create_course(data: CourseCreate, admin: User) -> CourseOut:
    existing = await Course.find_one(Course.code == data.code.upper())
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Course code '{data.code}' already exists",
        )

    course = Course(
        title=data.title,
        code=data.code.upper(),
        instructor=data.instructor,
        description=data.description,
        category=data.category,
        credits=data.credits,
        active=data.active,
        admin_id=str(admin.id),
    )
    await course.insert()
    return _course_to_out(course)


async def get_all_courses(active_only: bool = False) -> List[CourseOut]:
    query = Course.find(Course.active == True) if active_only else Course.find()
    courses = await query.sort(-Course.created_at).to_list()
    return [_course_to_out(c) for c in courses]


async def get_course_by_id(course_id: str) -> CourseOut:
    course = await Course.get(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return _course_to_out(course)


async def update_course(course_id: str, data: CourseUpdate, admin: User) -> CourseOut:
    course = await Course.get(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    update_data = data.model_dump(exclude_none=True)
    if "code" in update_data:
        update_data["code"] = update_data["code"].upper()

    for key, value in update_data.items():
        setattr(course, key, value)

    course.updated_at = datetime.utcnow()
    await course.save()
    return _course_to_out(course)


async def delete_course(course_id: str, admin: User) -> dict:
    course = await Course.get(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    await course.delete()
    return {"message": f"Course '{course.title}' deleted successfully"}
