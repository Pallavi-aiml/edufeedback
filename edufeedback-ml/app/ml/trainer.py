"""
DistilBERT Fine-Tuning Trainer
================================
Handles training data preparation and triggers fine-tuning.
Uses TRAINING_DATA from sentiment.py as the base corpus,
augmented with real feedback from MongoDB when available.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from datetime import datetime

from app.ml.sentiment import TRAINING_DATA, DistilBERTSentimentTrainer

logger = logging.getLogger(__name__)


def prepare_training_data(
    real_feedback: Optional[List[Dict]] = None,
) -> Tuple[List[str], List[str]]:
    """
    Combine synthetic domain data with real feedback from MongoDB.

    Args:
        real_feedback: List of dicts with 'text_feedback' and 'sentiment' keys.

    Returns:
        (texts, labels) ready for DistilBERT fine-tuning.
    """
    texts = [t for t, _ in TRAINING_DATA]
    labels = [l for _, l in TRAINING_DATA]

    if real_feedback:
        valid_labels = {"positive", "neutral", "negative"}
        added = 0
        for item in real_feedback:
            text = item.get("text_feedback", "").strip()
            label = item.get("sentiment", "")
            if text and label in valid_labels:
                texts.append(text)
                labels.append(label)
                added += 1
        logger.info(f"Added {added} real feedback samples to training corpus.")

    logger.info(
        f"Training corpus: {len(texts)} total — "
        f"{labels.count('positive')} positive, "
        f"{labels.count('neutral')} neutral, "
        f"{labels.count('negative')} negative"
    )
    return texts, labels


class SentimentModelTrainer:
    """Main trainer class called from the API /ml/train endpoint."""

    def __init__(self, model_dir: str = "./models"):
        self.model_dir = Path(model_dir)
        self.trainer = DistilBERTSentimentTrainer(model_dir=str(self.model_dir))
        self.report_path = self.model_dir / "training_report.json"

    def train(
        self,
        real_feedback: Optional[List[Dict]] = None,
        epochs: int = 3,
        batch_size: int = 8,
    ) -> Dict:
        """
        Fine-tune DistilBERT.

        Args:
            real_feedback: Optional real feedback from MongoDB.
            epochs:        Training epochs.
            batch_size:    Per-device batch size.

        Returns:
            Training report dict.
        """
        texts, labels = prepare_training_data(real_feedback)

        report = self.trainer.train(
            train_texts=texts,
            train_labels=labels,
            epochs=epochs,
            batch_size=batch_size,
        )

        report["trained_at"] = datetime.utcnow().isoformat()
        report["real_samples"] = len(real_feedback) if real_feedback else 0
        report["synthetic_samples"] = len(TRAINING_DATA)

        # Persist report
        self.model_dir.mkdir(parents=True, exist_ok=True)
        with open(self.report_path, "w") as f:
            json.dump(report, f, indent=2)

        # Reload the singleton analyzer with new weights
        import app.ml.sentiment as sent_module
        sent_module._analyzer = None   # force reload on next call

        return report

    def get_last_report(self) -> Optional[Dict]:
        if self.report_path.exists():
            with open(self.report_path) as f:
                return json.load(f)
        return None

    def is_trained(self) -> bool:
        path = self.model_dir / "sentiment_distilbert" / "config.json"
        return path.exists()
