#!/usr/bin/env python3
"""
Fine-tune DistilBERT from the command line.

Usage:
    # Train on built-in synthetic data:
    python scripts/train_distilbert.py

    # Train on real exported feedback (JSON):
    python scripts/train_distilbert.py --data path/to/feedback.json --epochs 5

JSON format:
    [
      {"text_feedback": "Great course!", "sentiment": "positive"},
      {"text_feedback": "Very poor.",    "sentiment": "negative"}
    ]
"""

import sys, json, argparse, logging
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Fine-tune DistilBERT for EduFeedback sentiment")
    parser.add_argument("--data",       type=str, default=None,    help="Path to JSON feedback file")
    parser.add_argument("--epochs",     type=int, default=3,       help="Training epochs (default: 3)")
    parser.add_argument("--batch-size", type=int, default=8,       help="Batch size (default: 8)")
    parser.add_argument("--model-dir",  type=str, default="./models", help="Model output dir")
    args = parser.parse_args()

    real_feedback = None
    if args.data:
        with open(args.data) as f:
            real_feedback = json.load(f)
        logger.info(f"Loaded {len(real_feedback)} real feedback samples from {args.data}")

    from app.ml.trainer import SentimentModelTrainer
    trainer = SentimentModelTrainer(model_dir=args.model_dir)

    logger.info(f"Starting DistilBERT fine-tuning (epochs={args.epochs}, batch={args.batch_size})...")
    report = trainer.train(
        real_feedback=real_feedback,
        epochs=args.epochs,
        batch_size=args.batch_size,
    )

    if report.get("status") == "success":
        print("\n✅ Fine-tuning complete!")
        print(f"   Train loss       : {report.get('train_loss', 'N/A')}")
        print(f"   Eval accuracy    : {report.get('eval_accuracy', 'N/A')}")
        print(f"   Total samples    : {report.get('train_samples', 'N/A')}")
        print(f"   Model saved to   : {report.get('model_path', args.model_dir)}")
    else:
        print(f"\n❌ Training failed: {report.get('error', 'Unknown error')}")
        sys.exit(1)


if __name__ == "__main__":
    main()
