

import logging
import httpx
from fastapi import HTTPException, status
from app.models.feedback import Feedback
from app.models.course import Course
from app.models.user import User
from app.schemas.feedback import (
    FeedbackCreate, FeedbackOut, FeedbackStats, OverallAnalytics
)
from app.core.config import settings
from typing import List, Optional

logger = logging.getLogger(__name__)


# ─── ML Service Calls ─────────────────────────────────────────────────────────

async def call_ml_analyze(text: str, rating_overall: int = 3) -> dict:
    """
    Call ML service POST /ml/analyze/feedback
    Passes rating_overall so neutral reviews are correctly classified.
    Falls back gracefully if ML service is down.
    """
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{settings.ML_SERVICE_URL}/ml/analyze/feedback",
                json={
                    "text":           text,
                    "rating_overall": rating_overall,   # ← FIX: pass rating for neutral detection
                },
            )
            if resp.status_code == 200:
                return resp.json()
    except Exception as e:
        logger.warning(f"ML service unavailable: {e}. Using rating-based fallback.")
    return None


async def call_ml_course_analysis(
    texts:       List[str],
    course_name: str,
    ratings:     List[int] = None,
) -> dict:
    """
    Call ML service POST /ml/analyze/course
    Returns DistilBERT sentiments + BERTopic topics + BART/T5 summary.
    Passes ratings for proper neutral detection per review.
    """
    try:
        payload = {
            "texts":       texts,
            "course_name": course_name,
        }
        if ratings:
            payload["ratings"] = ratings   # ← pass ratings for neutral detection

        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{settings.ML_SERVICE_URL}/ml/analyze/course",
                json=payload,
            )
            if resp.status_code == 200:
                return resp.json()
            else:
                logger.warning(f"ML course analysis returned {resp.status_code}: {resp.text[:200]}")
    except Exception as e:
        logger.warning(f"ML course analysis unavailable: {e}")
    return None


def _rating_based_sentiment(overall_rating: int) -> dict:
    """Fallback sentiment when ML service is unavailable."""
    if overall_rating >= 4:
        return {
            "label": "positive", "score": 0.6, "confidence": 0.7,
            "probabilities": {"negative": 0.1, "neutral": 0.2, "positive": 0.7},
            "model": "rating-fallback",
        }
    elif overall_rating == 3:
        return {
            "label": "neutral", "score": 0.0, "confidence": 0.6,
            "probabilities": {"negative": 0.2, "neutral": 0.6, "positive": 0.2},
            "model": "rating-fallback",
        }
    else:
        return {
            "label": "negative", "score": -0.6, "confidence": 0.7,
            "probabilities": {"negative": 0.7, "neutral": 0.2, "positive": 0.1},
            "model": "rating-fallback",
        }


# ─── Helper ───────────────────────────────────────────────────────────────────

def _feedback_to_out(f: Feedback) -> FeedbackOut:
    return FeedbackOut(
        id=str(f.id),
        course_id=f.course_id,
        student_id=f.student_id,
        student_name=f.student_name,
        rating_content=f.rating_content,
        rating_instructor=f.rating_instructor,
        rating_resources=f.rating_resources,
        rating_difficulty=f.rating_difficulty,
        rating_overall=f.rating_overall,
        text_feedback=f.text_feedback,
        would_recommend=f.would_recommend,
        sentiment=f.sentiment,
        sentiment_score=f.sentiment_score,
        sentiment_confidence=f.sentiment_confidence,
        sentiment_model=f.sentiment_model,
        keywords=f.keywords,
        summary=f.summary,
        ml_processed=f.ml_processed,
        submitted_at=f.submitted_at,
    )


# ─── Core Functions ───────────────────────────────────────────────────────────

async def submit_feedback(data: FeedbackCreate, student: User) -> FeedbackOut:
    # 1. Verify course exists and is active
    course = await Course.get(data.course_id)
    if not course or not course.active:
        raise HTTPException(status_code=404, detail="Course not found or inactive")

    # 2. Prevent duplicate submission
    existing = await Feedback.find_one(
        Feedback.course_id == data.course_id,
        Feedback.student_id == str(student.id),
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already submitted feedback for this course",
        )

    # 3. Call ML microservice — DistilBERT sentiment + BART/T5 summary
    # FIX: pass rating_overall so neutral is properly detected
    ml_result = await call_ml_analyze(data.text_feedback, data.rating_overall)

    if ml_result:
        sentiment_data  = ml_result.get("sentiment", {})
        summary_data    = ml_result.get("summary", {})
        sentiment       = sentiment_data.get("label", "neutral")
        sentiment_score = sentiment_data.get("score", 0.0)
        sentiment_conf  = sentiment_data.get("confidence", 0.0)
        sentiment_model = sentiment_data.get("model", "distilbert")
        sent_pos        = sentiment_data.get("probabilities", {}).get("positive", 0.0)
        sent_neg        = sentiment_data.get("probabilities", {}).get("negative", 0.0)
        sent_neu        = sentiment_data.get("probabilities", {}).get("neutral", 0.0)
        summary         = summary_data.get("summary", "")
        ml_processed    = True
    else:
        fb              = _rating_based_sentiment(data.rating_overall)
        sentiment       = fb["label"]
        sentiment_score = fb["score"]
        sentiment_conf  = fb["confidence"]
        sentiment_model = fb["model"]
        probs           = fb["probabilities"]
        sent_pos        = probs["positive"]
        sent_neg        = probs["negative"]
        sent_neu        = probs["neutral"]
        summary         = ""
        ml_processed    = False

    # 4. Save to MongoDB
    feedback = Feedback(
        course_id=data.course_id,
        student_id=str(student.id),
        student_name=student.name,
        rating_content=data.rating_content,
        rating_instructor=data.rating_instructor,
        rating_resources=data.rating_resources,
        rating_difficulty=data.rating_difficulty,
        rating_overall=data.rating_overall,
        text_feedback=data.text_feedback,
        would_recommend=data.would_recommend,
        sentiment=sentiment,
        sentiment_score=sentiment_score,
        sentiment_confidence=sentiment_conf,
        sentiment_model=sentiment_model,
        sentiment_positive=sent_pos,
        sentiment_negative=sent_neg,
        sentiment_neutral=sent_neu,
        keywords=[],   # BERTopic keywords populated at course-level in analytics
        summary=summary,
        ml_processed=ml_processed,
    )
    await feedback.insert()

    course.enrolled_count += 1
    await course.save()

    return _feedback_to_out(feedback)


async def get_feedback_for_course(course_id: str) -> List[FeedbackOut]:
    feedbacks = await Feedback.find(
        Feedback.course_id == course_id
    ).sort(-Feedback.submitted_at).to_list()
    return [_feedback_to_out(f) for f in feedbacks]


async def get_my_feedback(student: User) -> List[FeedbackOut]:
    feedbacks = await Feedback.find(
        Feedback.student_id == str(student.id)
    ).sort(-Feedback.submitted_at).to_list()
    return [_feedback_to_out(f) for f in feedbacks]


async def has_submitted(course_id: str, student_id: str) -> bool:
    existing = await Feedback.find_one(
        Feedback.course_id == course_id,
        Feedback.student_id == student_id,
    )
    return existing is not None


async def get_course_stats(
    course_id: str,
    ml_data: dict = None,
) -> Optional[FeedbackStats]:
    """
    ml_data: BERTopic + BART result from call_ml_course_analysis().
    When provided, top_keywords and summaries come from the ML service
    instead of the per-feedback fields (which are always empty/missing).
    """
    feedbacks = await Feedback.find(Feedback.course_id == course_id).to_list()
    if not feedbacks:
        return None

    n = len(feedbacks)
    def avg(field):
        return round(sum(getattr(f, field) for f in feedbacks) / n, 2)

    recommend_count = sum(1 for f in feedbacks if f.would_recommend)

    # FIX: use BERTopic keywords from ml_data when available.
    # Per-feedback keywords[] is always [] because BERTopic runs at course level.
    if ml_data:
        topics = ml_data.get("topics", {}).get("topics", [])
        kw_seen = set()
        top_keywords = []
        for topic in sorted(topics, key=lambda t: t.get("count", 0), reverse=True):
            for kw in topic.get("keywords", []):
                if kw not in kw_seen:
                    kw_seen.add(kw)
                    top_keywords.append(kw)
                if len(top_keywords) >= 8:
                    break
            if len(top_keywords) >= 8:
                break
    else:
        kw_freq: dict = {}
        for f in feedbacks:
            for kw in (f.keywords or []):
                kw_freq[kw] = kw_freq.get(kw, 0) + 1
        top_keywords = [
            k for k, _ in sorted(kw_freq.items(), key=lambda x: x[1], reverse=True)[:8]
        ]

    # FIX: use BART corpus summary from ml_data when available.
    # Per-feedback summary is "" when ML service was down at submission time.
    if ml_data:
        corpus_summary = ml_data.get("summary", {}).get("summary", "")
        summaries = [corpus_summary] if corpus_summary else []
    else:
        summaries = [f.summary for f in feedbacks if f.summary]

    return FeedbackStats(
        course_id=course_id,
        total_responses=n,
        avg_overall=avg("rating_overall"),
        avg_content=avg("rating_content"),
        avg_instructor=avg("rating_instructor"),
        avg_resources=avg("rating_resources"),
        avg_difficulty=avg("rating_difficulty"),
        recommend_percent=round((recommend_count / n) * 100, 1),
        sentiment_positive=sum(1 for f in feedbacks if f.sentiment == "positive"),
        sentiment_neutral=sum(1 for f in feedbacks if f.sentiment == "neutral"),
        sentiment_negative=sum(1 for f in feedbacks if f.sentiment == "negative"),
        top_keywords=top_keywords,
        summaries=summaries,
    )


async def get_overall_analytics() -> OverallAnalytics:
    from app.models.course import Course as CourseModel

    all_courses  = await CourseModel.find().to_list()
    all_feedback = await Feedback.find().to_list()

    total          = len(all_feedback)
    avg_rating     = round(sum(f.rating_overall for f in all_feedback) / total, 2) if total > 0 else 0.0
    positive_count = sum(1 for f in all_feedback if f.sentiment == "positive")

    # ── BERTopic + BART course analysis ─────────────────────────────────────
    # FIX: run FIRST so ml_course_results is available when building stats below.
    # Previously ran AFTER the stats loop, so get_course_stats never got ml_data.
    ml_course_results = {}

    for course in all_courses:
        cid       = str(course.id)
        course_fb = [f for f in all_feedback if f.course_id == cid]
        texts     = [f.text_feedback for f in course_fb]
        ratings   = [f.rating_overall for f in course_fb]

        if len(texts) >= 1:
            logger.info(f"Running ML analysis for {course.code} ({len(texts)} feedback)")
            result = await call_ml_course_analysis(texts, course.title, ratings)
            if result:
                ml_course_results[cid] = result
                logger.info(
                    f"ML analysis complete for {course.code}: "
                    f"{result.get('topics', {}).get('total_topics', 0)} topics found"
                )

    course_stats_list = []
    stats_out         = []

    for course in all_courses:
        cid   = str(course.id)
        # FIX: pass ml_data so get_course_stats uses BERTopic keywords + BART summary
        stats = await get_course_stats(cid, ml_data=ml_course_results.get(cid))
        if stats:
            stats_out.append(stats)
            course_stats_list.append({
                "course_id":          cid,
                "course_title":       course.title,
                "course_code":        course.code,
                "avg_overall":        stats.avg_overall,
                "avg_content":        stats.avg_content,
                "avg_instructor":     stats.avg_instructor,
                "avg_resources":      stats.avg_resources,
                "avg_difficulty":     stats.avg_difficulty,
                "recommend_percent":  stats.recommend_percent,
                "sentiment_positive": stats.sentiment_positive,
                "sentiment_neutral":  stats.sentiment_neutral,
                "sentiment_negative": stats.sentiment_negative,
                "total_responses":    stats.total_responses,
                "top_keywords":       stats.top_keywords,
            })

    # ── Build insights ────────────────────────────────────────────────────────
    insights = _build_insights(course_stats_list, ml_course_results)
    from app.schemas.feedback import MLInsight
    insight_objects = [MLInsight(**i) for i in insights]

    return OverallAnalytics(
        total_courses=len(all_courses),
        active_courses=sum(1 for c in all_courses if c.active),
        total_feedback=total,
        avg_rating=avg_rating,
        positive_rate=round((positive_count / total) * 100, 1) if total > 0 else 0.0,
        insights=insight_objects,
        course_stats=stats_out,
        ml_course_results=ml_course_results,
    )


def _build_insights(
    course_stats_list: List[dict],
    ml_results:        dict,
) -> List[dict]:
    """
    Generate admin dashboard insights combining:
    - Statistical analysis (ratings, sentiment)
    - BERTopic themes (from ML service)
    - BART/T5 summaries (from ML service)
    """
    insights = []

    if not course_stats_list:
        return [{
            "type": "info", "icon": "📊",
            "title": "No Data Yet",
            "description": "Collect feedback to unlock AI-powered insights.",
            "course_id": None,
        }]

    ranked = sorted(course_stats_list, key=lambda x: x.get("avg_overall", 0), reverse=True)
    top    = ranked[0]
    bottom = ranked[-1]

    # 1. Top performer
    insights.append({
        "type": "positive", "icon": "🏆",
        "title": f"Top Performer: {top['course_code']}",
        "description": (
            f"'{top['course_title']}' leads with {top['avg_overall']:.1f}/5 rating "
            f"and {top['recommend_percent']:.0f}% recommendation rate "
            f"across {top['total_responses']} response(s)."
        ),
        "course_id": top["course_id"],
    })

    # 2. Needs attention
    if bottom["avg_overall"] < 3.5 and bottom["course_id"] != top["course_id"]:
        insights.append({
            "type": "negative", "icon": "⚠️",
            "title": f"Needs Attention: {bottom['course_code']}",
            "description": (
                f"'{bottom['course_title']}' scored {bottom['avg_overall']:.1f}/5. "
                "Review course materials and instructor delivery."
            ),
            "course_id": bottom["course_id"],
        })

    # 3. Resource gap
    resource_weak = [c for c in course_stats_list if c.get("avg_resources", 5) < 3.5]
    if resource_weak:
        names = ", ".join(c["course_code"] for c in resource_weak[:3])
        insights.append({
            "type": "neutral", "icon": "📚",
            "title": "Resource Improvement Opportunity",
            "description": (
                f"{len(resource_weak)} course(s) ({names}) scored below 3.5 for resources. "
                "Consider adding supplementary materials."
            ),
            "course_id": None,
        })

    # 5. DistilBERT sentiment trend
    total     = sum(c.get("total_responses", 0) for c in course_stats_list)
    total_pos = sum(c.get("sentiment_positive", 0) for c in course_stats_list)
    if total > 0:
        pos_rate = total_pos / total
        if pos_rate > 0.65:
            insights.append({
                "type": "positive", "icon": "📈",
                "title": "Strong Positive Sentiment",
                "description": (
                    f"DistilBERT analysis shows {pos_rate * 100:.0f}% positive "
                    f"sentiment across all {total} feedback submissions."
                ),
                "course_id": None,
            })
        elif pos_rate < 0.40:
            insights.append({
                "type": "negative", "icon": "📉",
                "title": "Low Sentiment Alert",
                "description": (
                    f"Only {pos_rate * 100:.0f}% positive feedback detected by DistilBERT. "
                    "A platform-wide curriculum review is recommended."
                ),
                "course_id": None,
            })

    return insights