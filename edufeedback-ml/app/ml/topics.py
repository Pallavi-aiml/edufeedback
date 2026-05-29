"""
Topic Extraction — BERTopic with Small Corpus Fallback
=======================================================
BERTopic needs minimum documents to cluster meaningfully.
With < 5 feedback texts, we use TF-IDF keyword extraction instead
and still return topics in the same format so the frontend works.

Thresholds:
  >= 5 texts → Full BERTopic pipeline
  1-4 texts  → TF-IDF keyword extraction (returns 1 topic per text)
  0 texts    → Empty result
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)

# ─── Stop words for keyword extraction ───────────────────────────────────────
STOP_WORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "shall",
    "should", "may", "might", "must", "can", "could", "and", "but", "or",
    "nor", "for", "yet", "so", "at", "by", "in", "of", "on", "to", "up",
    "as", "with", "about", "after", "before", "from", "out", "over",
    "this", "that", "these", "those", "it", "its", "i", "me", "my",
    "we", "our", "you", "your", "he", "she", "they", "them", "their",
    "very", "just", "also", "not", "no", "if", "than", "too", "more",
    "course", "class", "really", "quite", "much", "some", "all", "any",
    "each", "both", "few", "more", "most", "other", "into", "through",
    "during", "then", "once", "here", "there", "when", "where", "why",
    "how", "both", "only", "same", "than", "too", "very", "can", "will",
    "don", "doesn", "didn", "isn", "aren", "wasn", "weren", "hadn",
}


def extract_keywords_tfidf(texts: List[str], top_n: int = 8) -> List[str]:
    """
    Simple TF-IDF keyword extraction for small corpora.
    Returns top keywords across all texts combined.
    """
    from collections import Counter
    import re

    all_words = []
    for text in texts:
        # Clean and tokenize
        clean = re.sub(r"[^a-z\s]", " ", text.lower())
        words = [w for w in clean.split() if len(w) >= 4 and w not in STOP_WORDS]
        all_words.extend(words)

    freq = Counter(all_words)
    # Return top N most common meaningful words
    return [word for word, _ in freq.most_common(top_n)]


def extract_per_text_topics(texts: List[str]) -> Dict:
    """
    Fallback when corpus is too small for BERTopic clustering.
    Extracts keywords per text and groups them as individual topics.
    Used when len(texts) < 5.
    """
    import re
    from collections import Counter

    topics_out = []

    # Get global keywords across all texts
    global_keywords = extract_keywords_tfidf(texts, top_n=10)

    if len(texts) == 1:
        # Single text: one topic with its keywords
        topics_out.append({
            "topic_id":      0,
            "label":         "_".join(global_keywords[:3]) if global_keywords else "feedback_theme",
            "keywords":      global_keywords[:8],
            "count":         1,
            "representation": global_keywords[:3],
        })
        return {
            "topics":        topics_out,
            "assignments":   [0],
            "outlier_count": 0,
            "total_topics":  1,
            "note":          "Single text — keyword extraction used instead of BERTopic clustering",
        }

    # 2-4 texts: extract keywords per text, find shared themes
    text_keywords = []
    for text in texts:
        kws = extract_keywords_tfidf([text], top_n=6)
        text_keywords.append(kws)

    # Find common keywords (appear in multiple texts)
    from collections import Counter
    all_kws = []
    for kws in text_keywords:
        all_kws.extend(kws)
    freq = Counter(all_kws)

    # Shared keywords → one theme
    shared = [kw for kw, count in freq.most_common() if count >= 2]
    unique_per_text = []
    for i, kws in enumerate(text_keywords):
        unique = [kw for kw in kws if freq[kw] == 1]
        unique_per_text.append(unique)

    if shared:
        topics_out.append({
            "topic_id":      0,
            "label":         "_".join(shared[:3]),
            "keywords":      shared[:8],
            "count":         len(texts),
            "representation": shared[:3],
        })
        assignments = [0] * len(texts)
    else:
        # No shared keywords — make one topic per text
        assignments = []
        for i, (text, kws) in enumerate(zip(texts, text_keywords)):
            if kws:
                topics_out.append({
                    "topic_id":      i,         # temporary; re-indexed below
                    "label":         "_".join(kws[:3]) if kws else f"theme_{i+1}",
                    "keywords":      kws[:6],
                    "count":         1,
                    "representation": kws[:3],
                })
                assignments.append(i)
            else:
                assignments.append(-1)

        # BUG FIX 3: topic_ids were set to the text loop index (i), making them
        # non-contiguous when some texts produced no keywords (e.g. 0, 2, 4 when
        # texts 1 and 3 had no extractable keywords). Re-index to sequential
        # 0-based IDs and update assignments to match.
        old_to_new = {}
        for new_idx, topic in enumerate(topics_out):
            old_to_new[topic["topic_id"]] = new_idx
            topic["topic_id"] = new_idx
        assignments = [old_to_new[a] if a != -1 else -1 for a in assignments]

    return {
        "topics":        topics_out,
        "assignments":   assignments,
        "outlier_count": sum(1 for a in assignments if a == -1),
        "total_topics":  len(topics_out),
        "note":          f"Small corpus ({len(texts)} texts) — TF-IDF keyword extraction used. Add more feedback for BERTopic clustering.",
    }


class TopicExtractor:
    """
    BERTopic-based topic extraction with small corpus fallback.

    - < 5 texts  → TF-IDF keyword extraction (always works)
    - >= 5 texts → Full BERTopic pipeline (Sentence-BERT + UMAP + HDBSCAN)
    """

    def __init__(
        self,
        model_dir:      str = "./models",
        min_topic_size: int = 2,
        nr_topics:      int = 8,
    ):
        self.model_dir      = Path(model_dir)
        self.save_path      = self.model_dir / "bertopic_model"
        self.min_topic_size = min_topic_size
        self.nr_topics      = nr_topics
        self._model         = None
        self._load()

    def _load(self):
        """Load a previously fitted BERTopic model if available."""
        try:
            if self.save_path.exists():
                from bertopic import BERTopic
                self._model = BERTopic.load(str(self.save_path))
                logger.info(f"Loaded BERTopic model from {self.save_path}")
        except Exception as e:
            logger.warning(f"Could not load BERTopic model: {e}")
            self._model = None

    def _build_model(self, n_docs: int):
        """Build BERTopic with settings appropriate for corpus size."""
        from bertopic import BERTopic
        from bertopic.representation import KeyBERTInspired
        from sentence_transformers import SentenceTransformer
        from umap import UMAP
        from hdbscan import HDBSCAN
        from sklearn.feature_extraction.text import CountVectorizer

        embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

        # Adjust UMAP neighbors based on corpus size
        n_neighbors = min(n_docs - 1, 15)
        n_neighbors = max(n_neighbors, 2)

        umap_model = UMAP(
            n_neighbors=n_neighbors,
            n_components=min(5, n_docs - 1),
            min_dist=0.0,
            metric="cosine",
            random_state=42,
        )

        hdbscan_model = HDBSCAN(
            min_cluster_size=self.min_topic_size,
            min_samples=1,
            metric="euclidean",
            cluster_selection_method="eom",
            prediction_data=True,
        )

        vectorizer = CountVectorizer(
            ngram_range=(1, 2),
            stop_words="english",
            min_df=1,
        )

        representation_model = KeyBERTInspired()

        return BERTopic(
            embedding_model=embedding_model,
            umap_model=umap_model,
            hdbscan_model=hdbscan_model,
            vectorizer_model=vectorizer,
            representation_model=representation_model,
            nr_topics=min(self.nr_topics, max(2, n_docs // 2)),
            top_n_words=8,
            verbose=False,
        )

    def extract(self, texts: List[str]) -> Dict:
        """
        Run topic extraction on a collection of feedback texts.

        Returns topics in a consistent format regardless of method used.

        Args:
            texts: List of raw feedback strings

        Returns:
            {
              topics:        List of topic dicts with keywords
              assignments:   topic_id per input text
              outlier_count: texts not assigned to any topic
              total_topics:  number of topics found
              note:          explanation of method used
            }
        """
        n = len(texts)

        if n == 0:
            return {
                "topics": [], "assignments": [],
                "outlier_count": 0, "total_topics": 0,
                "note": "No texts provided.",
            }

        # ── Small corpus: use TF-IDF fallback ────────────────────────────────
        if n < 10:
            logger.info(f"Small corpus ({n} texts) — using TF-IDF fallback")
            return extract_per_text_topics(texts)

        # ── Full BERTopic pipeline ────────────────────────────────────────────
        try:
            logger.info(f"Running BERTopic on {n} texts...")
            model   = self._build_model(n)
            topics, probs = model.fit_transform(texts)
            self._model   = model

            # Save fitted model
            self.save_path.parent.mkdir(parents=True, exist_ok=True)
            try:
                model.save(str(self.save_path), serialization="safetensors", save_ctfidf=True)
            except Exception:
                model.save(str(self.save_path))
            logger.info(f"BERTopic model saved to {self.save_path}")

            topic_info = model.get_topic_info()
            topics_out = []

            for _, row in topic_info.iterrows():
                tid = row["Topic"]
                if tid == -1:
                    continue
                topic_words = model.get_topic(tid)
                if not topic_words:
                    continue
                keywords = [w for w, _ in topic_words[:8]]
                label    = "_".join(keywords[:3]).replace(" ", "_")
                topics_out.append({
                    "topic_id":      int(tid),
                    "label":         label,
                    "keywords":      keywords,
                    "count":         int(row["Count"]),
                    "representation": row.get("Representation", keywords[:3]),
                })

            topics_out.sort(key=lambda x: x["count"], reverse=True)
            outlier_count = sum(1 for t in topics if t == -1)

            # If BERTopic found no topics, fall back to TF-IDF
            if not topics_out:
                logger.info("BERTopic found no topics — falling back to TF-IDF")
                return extract_per_text_topics(texts)

            return {
                "topics":        topics_out,
                "assignments":   [int(t) for t in topics],
                "outlier_count": outlier_count,
                "total_topics":  len(topics_out),
                "note":          f"BERTopic clustering on {n} texts",
            }

        except Exception as e:
            logger.error(f"BERTopic failed: {e} — falling back to TF-IDF")
            return extract_per_text_topics(texts)

    def get_topics_for_text(self, text: str) -> Dict:
        """Assign a single new text to nearest existing topic."""
        if self._model is None:
            keywords = extract_keywords_tfidf([text], top_n=5)
            return {"topic_id": 0, "label": "_".join(keywords[:3]), "keywords": keywords}
        try:
            topics, _ = self._model.transform([text])
            tid       = topics[0]
            if tid == -1:
                return {"topic_id": -1, "label": "outlier", "keywords": []}
            words    = self._model.get_topic(tid)
            keywords = [w for w, _ in words[:6]]
            return {"topic_id": int(tid), "label": "_".join(keywords[:3]), "keywords": keywords}
        except Exception as e:
            return {"topic_id": -1, "label": "error", "keywords": [], "error": str(e)}


# ─── Singleton ────────────────────────────────────────────────────────────────
# BUG FIX 2: Key the cache on model_dir so callers with different directories
# (e.g. set via MODEL_DIR env var) don't silently receive the wrong instance.
# The original single-variable singleton ignored model_dir on every call after
# the first, potentially saving/loading BERTopic models from the wrong path.
_extractor_cache: dict = {}


def get_topic_extractor(model_dir: str = "./models") -> TopicExtractor:
    global _extractor_cache
    if model_dir not in _extractor_cache:
        _extractor_cache[model_dir] = TopicExtractor(model_dir=model_dir)
    return _extractor_cache[model_dir]
