from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class CourseCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    code: str = Field(..., min_length=2, max_length=20)
    instructor: str = Field(..., min_length=2, max_length=100)
    description: str = Field(default="", max_length=1000)
    category: str = Field(default="General", max_length=50)
    credits: int = Field(default=3, ge=1, le=10)
    active: bool = True


class CourseUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=200)
    code: Optional[str] = Field(None, min_length=2, max_length=20)
    instructor: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)
    category: Optional[str] = Field(None, max_length=50)
    credits: Optional[int] = Field(None, ge=1, le=10)
    active: Optional[bool] = None


class CourseOut(BaseModel):
    id: str
    title: str
    code: str
    instructor: str
    description: str
    category: str
    credits: int
    admin_id: str
    active: bool
    enrolled_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CourseStats(BaseModel):
    course_id: str
    course_title: str
    course_code: str
    feedback_count: int
    avg_overall: float
    avg_content: float
    avg_instructor: float
    avg_resources: float
    avg_difficulty: float
    recommend_percent: float
    sentiment_positive: int
    sentiment_neutral: int
    sentiment_negative: int
    top_keywords: list[str]
