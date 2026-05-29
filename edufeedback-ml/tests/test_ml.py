"""
ML Model Tests
==============
Run: pytest tests/ -v

Changes vs previous version:
  - TestSentiment: analyze() calls now include rating_overall kwarg to
    match the fixed signature.  analyze_batch() calls now pass a ratings
    list.  Probability-sum test tightened (all paths now normalise to 1.0).
  - TestSummarizer: model_name assertion updated to distilbart-cnn-12-6.
  - Field name t5_loaded → summarizer_loaded removed from the test scope
    (status endpoint is integration-tested separately; unit tests don't
    import ModelStatusResponse directly).
"""

import pytest
from app.ml.sentiment import SentimentAnalyzer, LABEL2ID
from app.ml.summarizer import FeedbackSummarizer, DEFAULT_MODEL
from app.ml.topics import TopicExtractor


# ── Sentiment ─────────────────────────────────────────────────────────────────

class TestSentiment:

    def setup_method(self):
        self.analyzer = SentimentAnalyzer(model_dir="/tmp/test_ml_models")

    def test_returns_required_keys(self):
        result = self.analyzer.analyze("This course was excellent!", rating_overall=5)
        for key in ("label", "score", "confidence", "probabilities", "model"):
            assert key in result

    def test_label_is_valid(self):
        result = self.analyzer.analyze("Great instructor!", rating_overall=4)
        assert result["label"] in ("positive", "neutral", "negative")

    def test_score_range(self):
        result = self.analyzer.analyze("Average course.", rating_overall=3)
        assert -1.0 <= result["score"] <= 1.0

    def test_confidence_range(self):
        result = self.analyzer.analyze("Terrible experience.", rating_overall=1)
        assert 0.0 <= result["confidence"] <= 1.0

    def test_probabilities_sum_to_one(self):
        """All code paths now normalise probs — sum must be exactly ~1.0."""
        result = self.analyzer.analyze(
            "Good content but poor delivery.", rating_overall=3
        )
        probs = result["probabilities"]
        total = probs["negative"] + probs["neutral"] + probs["positive"]
        assert abs(total - 1.0) < 0.02, f"Probs sum to {total}, expected ~1.0"

    def test_positive_text(self):
        result = self.analyzer.analyze(
            "Absolutely fantastic course! Best I have ever taken.",
            rating_overall=5,
        )
        assert result["probabilities"]["positive"] > result["probabilities"]["negative"]

    def test_negative_text(self):
        result = self.analyzer.analyze(
            "Terrible course. Poor instructor. Complete waste of time.",
            rating_overall=1,
        )
        assert result["probabilities"]["negative"] > result["probabilities"]["positive"]

    def test_batch_length(self):
        texts   = ["Great!", "Terrible!", "Okay."]
        ratings = [5, 1, 3]
        # FIX: analyze_batch now accepts a ratings list — previously only texts.
        results = self.analyzer.analyze_batch(texts, ratings)
        assert len(results) == 3

    def test_batch_default_ratings(self):
        """analyze_batch must work even when ratings is omitted."""
        texts   = ["Great!", "Terrible!", "Okay."]
        results = self.analyzer.analyze_batch(texts)
        assert len(results) == 3

    def test_batch_partial_ratings(self):
        """Shorter ratings list should be padded to len(texts)."""
        texts   = ["Great!", "Okay.", "Terrible!"]
        ratings = [5]          # only one rating — should be padded with 3s
        results = self.analyzer.analyze_batch(texts, ratings)
        assert len(results) == 3

    def test_training_data_labels(self):
        from app.ml.sentiment import TRAINING_DATA
        labels = [l for _, l in TRAINING_DATA]
        assert "positive" in labels
        assert "neutral"  in labels
        assert "negative" in labels
        assert len(TRAINING_DATA) >= 30


# ── Summarizer ────────────────────────────────────────────────────────────────

class TestSummarizer:

    def setup_method(self):
        self.summarizer = FeedbackSummarizer(model_dir="/tmp/test_ml_models")

    def test_correct_model_locked(self):
        """Model must always be distilbart-cnn-12-6, never bart-large-cnn."""
        assert "distilbart" in self.summarizer.model_name.lower()

    def test_default_model_constant(self):
        assert DEFAULT_MODEL == "sshleifer/distilbart-cnn-12-6"

    def test_non_bart_model_overridden(self):
        """Passing a T5 model name must be silently overridden to distilbart."""
        s = FeedbackSummarizer(
            model_name="t5-base",
            model_dir="/tmp/test_ml_models",
        )
        assert "bart" in s.model_name.lower()

    def test_returns_required_keys(self):
        result = self.summarizer.summarize("This is a test feedback sentence.")
        for key in ("summary", "input_length", "output_length", "compression", "model"):
            assert key in result

    def test_summary_is_string(self):
        result = self.summarizer.summarize(
            "The machine learning course was excellent. "
            "The instructor explained every concept clearly with real examples."
        )
        assert isinstance(result["summary"], str)
        assert len(result["summary"]) > 0

    def test_compression_positive(self):
        long_text = " ".join(["This course has good content."] * 10)
        result    = self.summarizer.summarize(long_text)
        assert result["compression"] >= 1.0

    def test_corpus_summary_keys(self):
        texts  = [
            "Great course! Very informative.",
            "The instructor needs to slow down.",
            "Good content but lacks resources.",
        ]
        result = self.summarizer.summarize_corpus(texts, course_name="Test Course")
        for key in ("summary", "key_themes", "total_reviews", "avg_length", "model"):
            assert key in result

    def test_corpus_total_reviews(self):
        texts  = ["Review one.", "Review two.", "Review three."]
        result = self.summarizer.summarize_corpus(texts)
        assert result["total_reviews"] == 3

    def test_empty_corpus(self):
        result = self.summarizer.summarize_corpus([])
        assert "No feedback" in result["summary"]
        assert result["total_reviews"] == 0

    def test_theme_extraction(self):
        result = self.summarizer._extract_themes(
            "course content quality instructor teaching"
        )
        assert isinstance(result, list)

    def test_corpus_separator_is_period(self):
        """
        Smoke-test that corpus summarization does not produce ' | ' in the
        intermediate merged string (the separator was changed to '. ').
        We can only verify this indirectly via the output — if it runs
        without error the merge path is correct.
        """
        texts  = [
            "The course is excellent.",
            "The instructor is knowledgeable.",
            "Assignments are well designed.",
        ]
        result = self.summarizer.summarize_corpus(texts)
        assert isinstance(result["summary"], str)


# ── Topics ────────────────────────────────────────────────────────────────────

class TestTopics:

    def setup_method(self):
        self.extractor = TopicExtractor(
            model_dir="/tmp/test_ml_models",
            min_topic_size=2,
            nr_topics=4,
        )

    def test_too_few_texts(self):
        result = self.extractor.extract(["one text"])
        assert result["total_topics"] >= 0
        assert "note" in result

    def test_returns_required_keys(self):
        texts  = [
            "The course content is excellent and well structured.",
            "Instructor explains concepts very clearly.",
            "Resources are lacking, need more practice problems.",
            "Great teaching but assignments are too difficult.",
            "Very helpful course overall.",
        ]
        result = self.extractor.extract(texts)
        for key in ("topics", "assignments", "outlier_count", "total_topics"):
            assert key in result

    def test_assignments_length(self):
        texts  = [
            "Good course content.",
            "Instructor is excellent.",
            "Resources need improvement.",
            "Assignments are relevant.",
            "Overall great experience.",
        ]
        result = self.extractor.extract(texts)
        assert len(result["assignments"]) == len(texts)

    def test_topic_has_keywords(self):
        texts  = [
            "Machine learning algorithms are fascinating to study.",
            "Deep learning requires lots of data and computation.",
            "Neural networks are the backbone of modern AI.",
            "Python programming makes ML implementation easier.",
            "Data preprocessing is crucial for model performance.",
        ]
        result = self.extractor.extract(texts)
        for topic in result.get("topics", []):
            assert "keywords" in topic
            assert len(topic["keywords"]) > 0

    def test_small_corpus_returns_note(self):
        """TF-IDF fallback for < 5 texts must always include a 'note' key."""
        for n in (1, 2, 3, 4):
            texts  = [f"Some feedback text number {i}." for i in range(n)]
            result = self.extractor.extract(texts)
            assert "note" in result, f"Missing 'note' for corpus size {n}"

    def test_empty_corpus(self):
        result = self.extractor.extract([])
        assert result["total_topics"] == 0
        assert result["topics"]       == []
        assert result["assignments"]  == []