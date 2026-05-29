from fastapi import APIRouter, BackgroundTasks
from typing import Optional

from app.schemas import (
    SentimentRequest, SentimentResponse, SentimentProbabilities,
    BatchSentimentRequest, BatchSentimentResponse,
    TopicRequest, TopicResponse, TopicItem,
    SummarizeRequest, SummarizeResponse,
    CorpusSummarizeRequest, CorpusSummarizeResponse,
    AnalyzeFeedbackRequest, AnalyzeFeedbackResponse,
    AnalyzeCourseRequest, AnalyzeCourseResponse,
    TrainRequest, ModelStatusResponse,
    SentimentBreakdown,
)
from app.ml.pipeline import get_pipeline
from app.ml.trainer import SentimentModelTrainer
from app.config import settings

router = APIRouter()


def _pipeline():
    return get_pipeline(model_dir=settings.MODEL_DIR)


def _trainer():
    return SentimentModelTrainer(model_dir=settings.MODEL_DIR)


# ── Sentiment ─────────────────────────────────────────────────────────────────

@router.post(
    "/sentiment/analyze",
    response_model=SentimentResponse,
    summary="DistilBERT sentiment analysis",
)
async def analyze_sentiment(data: SentimentRequest):
    """
    Analyse a single feedback text.
    rating_overall is forwarded to DistilBERT for neutral detection in
    SST-2 fallback mode (ignored when the fine-tuned model is active).
    """
    result = _pipeline().sentiment.analyze(
        data.text,
        rating_overall=data.rating_overall,
    )
    return SentimentResponse(
        label=result["label"],
        score=result["score"],
        confidence=result["confidence"],
        probabilities=SentimentProbabilities(**result["probabilities"]),
        model=result["model"],
    )


@router.post(
    "/sentiment/batch",
    response_model=BatchSentimentResponse,
    summary="Batch DistilBERT sentiment analysis",
)
async def batch_sentiment(data: BatchSentimentRequest):
    ratings = data.rating_overalls if data.rating_overalls else [3] * len(data.texts)
    # FIX: analyze_batch now accepts a ratings list — no more TypeError.
    results = _pipeline().sentiment.analyze_batch(data.texts, ratings)

    responses = [
        SentimentResponse(
            label=r["label"],
            score=r["score"],
            confidence=r["confidence"],
            probabilities=SentimentProbabilities(**r["probabilities"]),
            model=r["model"],
        )
        for r in results
    ]

    counts    = {"positive": 0, "neutral": 0, "negative": 0}
    for r in results:
        counts[r["label"]] = counts.get(r["label"], 0) + 1
    avg_score = sum(r["score"] for r in results) / len(results) if results else 0.0

    return BatchSentimentResponse(
        results=responses,
        total=len(responses),
        positive_count=counts["positive"],
        neutral_count=counts["neutral"],
        negative_count=counts["negative"],
        avg_score=round(avg_score, 4),
    )


# ── Topic Extraction ──────────────────────────────────────────────────────────

@router.post(
    "/topics/extract",
    response_model=TopicResponse,
    summary="BERTopic theme extraction (TF-IDF fallback for small corpora)",
)
async def extract_topics(data: TopicRequest):
    """
    Extracts key themes from feedback texts.
    - >= 5 texts: Full BERTopic (Sentence-BERT + UMAP + HDBSCAN)
    - <  5 texts: TF-IDF keyword extraction fallback (always returns topics)
    """
    result = _pipeline().topics.extract(data.texts)
    topics = [
        TopicItem(
            topic_id=t["topic_id"],
            label=t["label"],
            keywords=t["keywords"],
            count=t["count"],
            representation=t.get("representation"),
        )
        for t in result.get("topics", [])
    ]
    return TopicResponse(
        topics=topics,
        assignments=result.get("assignments", []),
        outlier_count=result.get("outlier_count", 0),
        total_topics=result.get("total_topics", 0),
        note=result.get("note"),
        error=result.get("error"),
    )


# ── Summarization ─────────────────────────────────────────────────────────────

@router.post(
    "/summarize/text",
    response_model=SummarizeResponse,
    summary="distilbart-cnn-12-6 single feedback summarization",
)
async def summarize_text(data: SummarizeRequest):
    result = _pipeline().summarizer.summarize(
        data.text,
        max_output_length=data.max_output_length,
        min_output_length=data.min_output_length,
        num_beams=data.num_beams,
    )
    return SummarizeResponse(**result)


@router.post(
    "/summarize/corpus",
    response_model=CorpusSummarizeResponse,
    summary="distilbart-cnn-12-6 Map-Reduce course summary",
)
async def summarize_corpus(data: CorpusSummarizeRequest):
    result = _pipeline().summarizer.summarize_corpus(
        data.texts,
        course_name=data.course_name,
        max_output_length=data.max_output_length,
    )
    return CorpusSummarizeResponse(**result)


# ── Full Pipeline ─────────────────────────────────────────────────────────────

@router.post(
    "/analyze/feedback",
    response_model=AnalyzeFeedbackResponse,
    summary="Single feedback: DistilBERT sentiment + distilbart summary",
)
async def analyze_single_feedback(data: AnalyzeFeedbackRequest):
    """
    Called by the backend on every feedback submission.
    rating_overall is forwarded so neutral detection works correctly.
    """
    result = _pipeline().analyze_feedback(
        text=data.text,
        rating_overall=data.rating_overall,
    )
    return AnalyzeFeedbackResponse(
        sentiment=SentimentResponse(
            label=result["sentiment"]["label"],
            score=result["sentiment"]["score"],
            confidence=result["sentiment"]["confidence"],
            probabilities=SentimentProbabilities(**result["sentiment"]["probabilities"]),
            model=result["sentiment"]["model"],
        ),
        summary=SummarizeResponse(**result["summary"]),
        text_length=result["text_length"],
    )


@router.post(
    "/analyze/course",
    response_model=AnalyzeCourseResponse,
    summary="Full course analysis: DistilBERT + BERTopic + distilbart",
)
async def analyze_course(data: AnalyzeCourseRequest):
    """
    Primary endpoint for Admin Analytics dashboard.
    ratings list is forwarded so each review gets proper neutral detection.
    BERTopic works with 1+ feedback (TF-IDF fallback for small corpora).
    """
    ratings = data.ratings if data.ratings else [3] * len(data.texts)

    # BUG FIX 4: forward max_output_length from the request so users can control
    # summary length via the /analyze/course endpoint (was hardcoded to 130 before).
    result = _pipeline().analyze_course_feedback(
        texts=data.texts,
        course_name=data.course_name,
        ratings=ratings,
        max_output_length=data.max_output_length,
    )

    sentiments = [
        SentimentResponse(
            label=s["label"],
            score=s["score"],
            confidence=s["confidence"],
            probabilities=SentimentProbabilities(**s["probabilities"]),
            model=s["model"],
        )
        for s in result["sentiments"]
    ]

    topics_raw = result["topics"]
    topics = [
        TopicItem(
            topic_id=t["topic_id"],
            label=t["label"],
            keywords=t["keywords"],
            count=t["count"],
            representation=t.get("representation"),
        )
        for t in topics_raw.get("topics", [])
    ]

    return AnalyzeCourseResponse(
        sentiment_breakdown=SentimentBreakdown(**result["sentiment_breakdown"]),
        sentiments=sentiments,
        topics=TopicResponse(
            topics=topics,
            assignments=topics_raw.get("assignments", []),
            outlier_count=topics_raw.get("outlier_count", 0),
            total_topics=topics_raw.get("total_topics", 0),
            note=topics_raw.get("note"),
        ),
        summary=CorpusSummarizeResponse(**result["summary"]),
    )


# ── Training ──────────────────────────────────────────────────────────────────

@router.post(
    "/train/sentiment",
    summary="Fine-tune DistilBERT on course feedback (background task)",
)
async def train_sentiment(data: TrainRequest, background_tasks: BackgroundTasks):
    trainer = _trainer()

    def _train():
        trainer.train(
            real_feedback=data.real_feedback,
            epochs=data.epochs,
            batch_size=data.batch_size,
        )

    background_tasks.add_task(_train)
    return {
        "message":      "DistilBERT fine-tuning started in background.",
        "epochs":       data.epochs,
        "batch_size":   data.batch_size,
        "real_samples": len(data.real_feedback) if data.real_feedback else 0,
        "note":         "Check GET /ml/status to see when training completes.",
    }


@router.get("/train/report", summary="Last DistilBERT training report")
async def get_training_report():
    report = _trainer().get_last_report()
    if not report:
        return {"message": "No training report found. POST /ml/train/sentiment to fine-tune."}
    return report


# ── Status ────────────────────────────────────────────────────────────────────

@router.get(
    "/status",
    response_model=ModelStatusResponse,
    summary="Check which models are loaded",
)
async def status():
    import torch
    p       = _pipeline()
    trainer = _trainer()
    return ModelStatusResponse(
        distilbert_finetuned=trainer.is_trained(),
        # FIX: field renamed from t5_loaded → summarizer_loaded in schemas.py
        summarizer_loaded=p.summarizer.is_loaded,
        bertopic_fitted=p.topics._model is not None,
        device="cuda" if torch.cuda.is_available() else "cpu",
        model_dir=settings.MODEL_DIR,
    )