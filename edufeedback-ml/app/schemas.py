from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any


# ── Sentiment ─────────────────────────────────────────────────────────────────

class SentimentRequest(BaseModel):
    text: str = Field(..., min_length=3, max_length=3000)
    rating_overall: int = Field(3, ge=1, le=5, description="Star rating 1-5, used for neutral detection")

    class Config:
        json_schema_extra = {
            "example": {
                "text": "This course was absolutely fantastic! The instructor explains everything clearly.",
                "rating_overall": 5
            }
        }


class SentimentProbabilities(BaseModel):
    negative: float
    neutral:  float
    positive: float


class SentimentResponse(BaseModel):
    label:         str    # "positive" | "neutral" | "negative"
    score:         float  # -1.0 to 1.0
    confidence:    float  # 0.0 to 1.0
    probabilities: SentimentProbabilities
    model:         str    # which model was used


class BatchSentimentRequest(BaseModel):
    texts:          List[str]       = Field(..., min_length=1, max_length=100)
    rating_overalls: Optional[List[int]] = Field(
        None, description="Optional per-text star ratings 1-5"
    )


class BatchSentimentResponse(BaseModel):
    results:        List[SentimentResponse]
    total:          int
    positive_count: int
    neutral_count:  int
    negative_count: int
    avg_score:      float


# ── Topics ────────────────────────────────────────────────────────────────────

class TopicItem(BaseModel):
    topic_id:       int
    label:          str
    keywords:       List[str]
    count:          int
    representation: Optional[List[str]] = None


class TopicRequest(BaseModel):
    texts:       List[str]     = Field(..., min_length=1)
    course_name: Optional[str] = "the course"

    class Config:
        json_schema_extra = {
            "example": {
                "texts": ["Great instructor!", "Content is good but rushed.", "Resources are lacking."],
                "course_name": "Machine Learning CS401"
            }
        }


class TopicResponse(BaseModel):
    topics:        List[TopicItem]
    assignments:   List[int]
    outlier_count: int
    total_topics:  int
    note:          Optional[str] = None
    error:         Optional[str] = None


# ── Summarization ─────────────────────────────────────────────────────────────

class SummarizeRequest(BaseModel):
    text:              str = Field(..., min_length=10, max_length=5000)
    max_output_length: int = Field(80,  ge=20, le=300)
    min_output_length: int = Field(20,  ge=5,  le=100)
    num_beams:         int = Field(4,   ge=1,  le=8)


class SummarizeResponse(BaseModel):
    summary:       str
    input_length:  int
    output_length: int
    compression:   float
    model:         str


class CorpusSummarizeRequest(BaseModel):
    texts:             List[str] = Field(..., min_length=1)
    course_name:       str       = Field("the course", max_length=200)
    max_output_length: int       = Field(120, ge=40, le=400)

    class Config:
        json_schema_extra = {
            "example": {
                "texts": [
                    "This ML course was fantastic. The instructor is very clear.",
                    "Good content but resources are lacking. More practice needed.",
                    "I struggled with the assignments but the concepts are interesting."
                ],
                "course_name": "Introduction to Machine Learning"
            }
        }


class CorpusSummarizeResponse(BaseModel):
    summary:       str
    key_themes:    List[str]
    total_reviews: int
    avg_length:    int
    model:         str


# ── Full Pipeline ─────────────────────────────────────────────────────────────

class AnalyzeFeedbackRequest(BaseModel):
    text:           str = Field(..., min_length=3)
    rating_overall: int = Field(3, ge=1, le=5, description="Star rating 1-5 for neutral detection")


class AnalyzeFeedbackResponse(BaseModel):
    sentiment:   SentimentResponse
    summary:     SummarizeResponse
    text_length: int


class AnalyzeCourseRequest(BaseModel):
    texts:             List[str] = Field(..., min_length=1)
    course_name:       str       = "the course"
    ratings:           List[int] = Field(default=[], description="Optional per-text overall ratings")
    max_output_length: int       = Field(130, ge=40, le=400, description="Max words for the corpus summary")

    class Config:
        json_schema_extra = {
            "example": {
                "texts": [
                    "Excellent course! Clear explanations and great projects.",
                    "Decent content but needs more resources.",
                    "The instructor is not very engaging."
                ],
                "course_name": "Advanced Data Structures",
                "max_output_length": 130
            }
        }


class SentimentBreakdown(BaseModel):
    positive:  int
    neutral:   int
    negative:  int
    avg_score: float


class AnalyzeCourseResponse(BaseModel):
    sentiment_breakdown: SentimentBreakdown
    sentiments:          List[SentimentResponse]
    topics:              TopicResponse
    summary:             CorpusSummarizeResponse


# ── Training ──────────────────────────────────────────────────────────────────

class TrainRequest(BaseModel):
    real_feedback: Optional[List[Dict[str, Any]]] = None
    epochs:        int = Field(3, ge=1, le=10)
    batch_size:    int = Field(8, ge=2, le=32)

    class Config:
        json_schema_extra = {
            "example": {
                "real_feedback": [
                    {"text_feedback": "Great course!", "sentiment": "positive"},
                    {"text_feedback": "Poor quality.",  "sentiment": "negative"},
                ],
                "epochs":     3,
                "batch_size": 8
            }
        }


# ── Model Status ──────────────────────────────────────────────────────────────

class ModelStatusResponse(BaseModel):
    distilbert_finetuned: bool
    # FIX: renamed from t5_loaded — the model is BART (distilbart), not T5.
    summarizer_loaded:    bool
    bertopic_fitted:      bool
    device:               str
    model_dir:            str