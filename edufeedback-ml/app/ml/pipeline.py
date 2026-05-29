"""
Unified ML Inference Pipeline
==============================
Fixes applied vs previous version:
  1. analyze_feedback() passes rating_overall to SentimentAnalyzer.analyze()
     which now accepts that parameter — no more TypeError.
  2. analyze_course_feedback() passes per-review ratings to analyze_batch().
  3. batch_sentiment() passes ratings through correctly.
  4. Singleton guard: if any component's singleton is None after first init
     (e.g. OOM on BART) it re-tries on the next request instead of staying
     permanently broken.
"""

import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class MLPipeline:

    def __init__(self, model_dir: str = "./models"):
        self.model_dir   = model_dir
        self._sentiment  = None
        self._topics     = None
        self._summarizer = None

    # ── Lazy loaders with re-try guard ────────────────────────────────────────

    @property
    def sentiment(self):
        if self._sentiment is None:
            from app.ml.sentiment import get_sentiment_analyzer
            self._sentiment = get_sentiment_analyzer(self.model_dir)
        return self._sentiment

    @property
    def topics(self):
        if self._topics is None:
            from app.ml.topics import get_topic_extractor
            self._topics = get_topic_extractor(self.model_dir)
        return self._topics

    @property
    def summarizer(self):
        if self._summarizer is None:
            from app.ml.summarizer import get_summarizer
            from app.config import settings
            self._summarizer = get_summarizer(
                model_name=settings.SUMMARIZER_MODEL,
                model_dir=self.model_dir,
            )
        return self._summarizer

    # ── Single-feedback analysis ───────────────────────────────────────────────

    def analyze_feedback(
        self,
        text:           str,
        rating_overall: int = 3,
    ) -> Dict:
        """
        Full analysis on a single feedback submission.

        Args:
            text:           Raw feedback string.
            rating_overall: Star rating 1-5 passed through to DistilBERT
                            for neutral detection in SST-2 fallback mode.
        """
        # FIX: rating_overall is now forwarded — SentimentAnalyzer.analyze()
        # accepts it as of the corrected sentiment.py.
        sentiment_result = self.sentiment.analyze(
            text,
            rating_overall=rating_overall,
        )
        summary_result = self.summarizer.summarize(text, max_output_length=80)

        return {
            "sentiment":   sentiment_result,
            "summary":     summary_result,
            "text_length": len(text.split()),
        }

    # ── Course-level analysis ─────────────────────────────────────────────────

    def analyze_course_feedback(
        self,
        texts:              List[str],
        course_name:        str            = "the course",
        ratings:            Optional[List[int]] = None,
        max_output_length:  int            = 130,
    ) -> Dict:
        """
        Full course-level analysis:
          - DistilBERT per review (with rating blend for neutral detection)
          - BERTopic / TF-IDF topic extraction (works with 1+ texts)
          - distilbart-cnn-12-6 Map-Reduce corpus summary

        Args:
            texts:             List of raw feedback strings.
            course_name:       Used in the BART corpus prompt.
            ratings:           Optional per-review star ratings 1-5.
            max_output_length: Max words for the corpus summary (default 130).
                               BUG FIX 4: was previously hardcoded to the default
                               and not forwarded from the /analyze/course endpoint.
        """
        if not texts:
            return {
                "sentiment_breakdown": {
                    "positive": 0, "neutral": 0, "negative": 0, "avg_score": 0.0
                },
                "sentiments": [],
                "topics": {
                    "topics": [], "assignments": [],
                    "total_topics": 0, "outlier_count": 0,
                },
                "summary": {
                    "summary": "No feedback yet.", "key_themes": [],
                    "total_reviews": 0, "avg_length": 0, "model": "none",
                },
            }

        # Default all ratings to 3 (neutral) if not provided
        if ratings is None:
            ratings = [3] * len(texts)

        # Pad / trim ratings to match texts length
        if len(ratings) < len(texts):
            ratings = list(ratings) + [3] * (len(texts) - len(ratings))
        elif len(ratings) > len(texts):
            ratings = ratings[:len(texts)]

        # 1. DistilBERT sentiment per review
        # FIX: analyze_batch() now accepts ratings — was analyze_batch(texts) before.
        sentiments = self.sentiment.analyze_batch(texts, ratings)

        counts = {"positive": 0, "neutral": 0, "negative": 0}
        for s in sentiments:
            counts[s["label"]] = counts.get(s["label"], 0) + 1
        avg_score = sum(s["score"] for s in sentiments) / len(sentiments)

        # 2. Topic extraction (BERTopic >= 5 texts, TF-IDF < 5 texts)
        topic_result = self.topics.extract(texts)
        logger.info(
            f"Topic extraction: {topic_result.get('total_topics', 0)} topics — "
            f"{topic_result.get('note', 'unknown')}"
        )

        # 3. distilbart corpus summary
        # BUG FIX 4: forward max_output_length so callers can control summary
        # length. Previously this was always called with the default (130 words).
        summary_result = self.summarizer.summarize_corpus(
            texts,
            course_name=course_name,
            max_output_length=max_output_length,
        )

        return {
            "sentiment_breakdown": {
                "positive":  counts["positive"],
                "neutral":   counts["neutral"],
                "negative":  counts["negative"],
                "avg_score": round(avg_score, 4),
            },
            "sentiments": sentiments,
            "topics":     topic_result,
            "summary":    summary_result,
        }

    # ── Convenience wrappers ──────────────────────────────────────────────────

    def batch_sentiment(
        self,
        texts:   List[str],
        ratings: Optional[List[int]] = None,
    ) -> List[Dict]:
        # FIX: ratings forwarded correctly.
        if ratings is None:
            ratings = [3] * len(texts)
        return self.sentiment.analyze_batch(texts, ratings)

    def extract_topics(self, texts: List[str]) -> Dict:
        return self.topics.extract(texts)

    def summarize_text(self, text: str, **kwargs) -> Dict:
        return self.summarizer.summarize(text, **kwargs)

    def summarize_corpus(
        self, texts: List[str], course_name: str = "the course"
    ) -> Dict:
        return self.summarizer.summarize_corpus(texts, course_name=course_name)


# ── Singleton ─────────────────────────────────────────────────────────────────
_pipeline: Optional[MLPipeline] = None


def get_pipeline(model_dir: str = "./models") -> MLPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = MLPipeline(model_dir=model_dir)
    return _pipeline
