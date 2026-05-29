from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class FeedbackCreate(BaseModel):
    course_id: str
    rating_content: int = Field(..., ge=1, le=5)
    rating_instructor: int = Field(..., ge=1, le=5)
    rating_resources: int = Field(..., ge=1, le=5)
    rating_difficulty: int = Field(..., ge=1, le=5)
    rating_overall: int = Field(..., ge=1, le=5)
    text_feedback: str = Field(..., min_length=10, max_length=2000)
    would_recommend: bool = True


class FeedbackOut(BaseModel):
    id: str
    course_id: str
    student_id: str
    student_name: str
    rating_content: int
    rating_instructor: int
    rating_resources: int
    rating_difficulty: int
    rating_overall: int
    text_feedback: str
    would_recommend: bool
    # DistilBERT fields
    sentiment: str
    sentiment_score: float
    sentiment_confidence: float = 0.0
    sentiment_model: str = "pending"
    keywords: List[str]
    # T5 field
    summary: str = ""
    ml_processed: bool = False
    submitted_at: datetime

    class Config:
        from_attributes = True


class FeedbackStats(BaseModel):
    course_id: str
    total_responses: int
    avg_overall: float
    avg_content: float
    avg_instructor: float
    avg_resources: float
    avg_difficulty: float
    recommend_percent: float
    sentiment_positive: int
    sentiment_neutral: int
    sentiment_negative: int
    top_keywords: List[str]
    summaries: List[str] = []   # T5 summaries per review


class MLInsight(BaseModel):
    type: str
    icon: str
    title: str
    description: str
    course_id: Optional[str] = None


class OverallAnalytics(BaseModel):
    total_courses: int
    active_courses: int
    total_feedback: int
    avg_rating: float
    positive_rate: float
    insights: List[MLInsight]
    course_stats: List[FeedbackStats]
    ml_course_results: Dict[str, Any] = {}   # BERTopic + T5 per course
