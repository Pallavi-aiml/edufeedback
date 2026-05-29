from fastapi import APIRouter, Depends
from typing import List, Optional
from app.schemas.feedback import (
    FeedbackCreate, FeedbackOut, FeedbackStats, OverallAnalytics
)
from app.services import feedback_service
from app.middleware.auth_middleware import (
    get_current_user, require_admin, require_student
)
from app.models.user import User

router = APIRouter(prefix="/feedback", tags=["Feedback"])


#Student Endpoints

@router.post("/", response_model=FeedbackOut, status_code=201)
async def submit_feedback(
    data: FeedbackCreate,
    student: User = Depends(require_student),
):
    """
    Student only: Submit feedback for a course.
    Runs ML sentiment analysis + keyword extraction automatically.
    """
    return await feedback_service.submit_feedback(data, student)


@router.get("/my", response_model=List[FeedbackOut])
async def get_my_feedback(
    student: User = Depends(require_student),
):
    """Student only: Get all feedback submitted by the current student."""
    return await feedback_service.get_my_feedback(student)


@router.get("/check/{course_id}")
async def check_submitted(
    course_id: str,
    current_user: User = Depends(get_current_user),
):
    """Check whether current student has already submitted feedback for a course."""
    submitted = await feedback_service.has_submitted(course_id, str(current_user.id))
    return {"submitted": submitted, "course_id": course_id}


#Admin Endpoints 

@router.get("/all", response_model=List[FeedbackOut])
async def get_all_feedback(
    course_id: Optional[str] = None,
    sentiment: Optional[str] = None,
    admin: User = Depends(require_admin),
):
    """
    Admin only: Get all feedback, optionally filtered by course or sentiment.
    """
    from app.models.feedback import Feedback

    query = {}
    conditions = []
    if course_id:
        conditions.append(Feedback.course_id == course_id)
    if sentiment:
        conditions.append(Feedback.sentiment == sentiment)

    if conditions:
        feedbacks = await Feedback.find(*conditions).sort(-Feedback.submitted_at).to_list()
    else:
        feedbacks = await Feedback.find().sort(-Feedback.submitted_at).to_list()

    from app.services.feedback_service import _feedback_to_out
    return [_feedback_to_out(f) for f in feedbacks]


@router.get("/course/{course_id}/stats", response_model=Optional[FeedbackStats])
async def get_course_stats(
    course_id: str,
    admin: User = Depends(require_admin),
):
    """Admin only: Get aggregated stats + keywords for a specific course."""
    return await feedback_service.get_course_stats(course_id)


@router.get("/course/{course_id}", response_model=List[FeedbackOut])
async def get_course_feedback(
    course_id: str,
    admin: User = Depends(require_admin),
):
    """Admin only: Get all raw feedback for a specific course."""
    return await feedback_service.get_feedback_for_course(course_id)


@router.get("/analytics/overview", response_model=OverallAnalytics)
async def get_overall_analytics(
    admin: User = Depends(require_admin),
):
    """
    Admin only: Full platform analytics — stats per course + ML-generated insights.
    This is the primary endpoint that powers the Analytics dashboard.
    """
    return await feedback_service.get_overall_analytics()
