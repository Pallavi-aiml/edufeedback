# EduFeedback — ML Service

FastAPI microservice powering sentiment analysis, topic extraction, and summarization for the EduFeedback platform.

| Model | Task | Weights |
|-------|------|---------|
| **DistilBERT** | 3-class sentiment (positive / neutral / negative) | Fine-tuned `distilbert-base-uncased` — falls back to SST-2 pretrained |
| **BERTopic** | Topic keyword extraction | Sentence-BERT + UMAP + HDBSCAN — TF-IDF fallback for small corpora |
| **distilbart-cnn-12-6** | Abstractive summarization | `sshleifer/distilbart-cnn-12-6` (BART family) |

---

## Quick Start

```bash
cd edufeedback-ml

# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Mac/Linux

# 2. Install dependencies (~2 GB download: PyTorch + HuggingFace)
pip install -r requirements.txt

# 3. Configure
cp .env.example .env

# 4. Start ML service
uvicorn main:app --reload --port 8001
```

Swagger docs → **http://localhost:8001/docs**

> **First startup downloads model weights from HuggingFace (~500 MB for distilbart + sentence-transformers).** Subsequent starts load from disk and are fast.

---

## Environment Variables

```env
ML_SERVICE_PORT=8001
ML_SERVICE_HOST=0.0.0.0
DEBUG=True

MODEL_DIR=./models
NLTK_DATA_PATH=./nltk_data

DISTILBERT_BASE=distilbert-base-uncased
SUMMARIZER_MODEL=sshleifer/distilbart-cnn-12-6

BERTOPIC_MIN_TOPIC_SIZE=2
BERTOPIC_NR_TOPICS=8

# cpu | cuda | auto
DEVICE=cpu
```

Set `DEVICE=cuda` on a GPU instance for 10–50× faster inference. `auto` detects CUDA at runtime.

---

## Project Structure

```
edufeedback-ml/
├── main.py                         # FastAPI entry point, mounts /ml router
├── requirements.txt
├── .env.example
├── app/
│   ├── config.py                   # MLSettings (pydantic-settings)
│   ├── schemas.py                  # All Pydantic request/response models
│   └── ml/
│       ├── sentiment.py            # DistilBERT inference + fine-tuner + training data
│       ├── topics.py               # BERTopic extraction + TF-IDF fallback
│       ├── summarizer.py           # distilbart-cnn-12-6 Map-Reduce summarization
│       ├── pipeline.py             # Unified lazy-loading inference entry point
│       └── trainer.py              # Training orchestrator (called by API + CLI)
├── app/routers/
│   └── ml_router.py                # All /ml/* endpoints
├── scripts/
│   └── train_distilbert.py         # CLI fine-tuning script
├── data/
│   └── sample_feedback.json        # Sample data for training/testing
├── models/                         # Auto-created on first run
│   ├── sentiment_distilbert/       # Fine-tuned DistilBERT weights (after training)
│   ├── bertopic_model/             # Fitted BERTopic model (after first >= 10 text run)
│   └── training_report.json        # Last fine-tuning report
└── tests/
    └── test_ml.py
```

---

## Model Architectures

### 1. DistilBERT Sentiment

```
Input text + rating_overall (1-5)
    │
DistilBertTokenizerFast (max_length=256, truncation)
    │
DistilBertForSequenceClassification
  ├── DistilBERT encoder (6 layers, 768 hidden)
  ├── Dropout(0.3)
  └── Linear(768 → 3)   [negative=0, neutral=1, positive=2]
    │
Softmax → normalised probabilities → label + score + confidence
```

**Two inference modes:**

- **Fine-tuned** (`./models/sentiment_distilbert/` exists): uses the 3-class head directly; `rating_overall` is accepted but ignored
- **SST-2 fallback** (no fine-tuned model yet): uses `distilbert-base-uncased-finetuned-sst-2-english` (2-class: POSITIVE/NEGATIVE); `rating_overall` adjusts the neutral detection threshold to produce a valid 3-class output
- **Keyword fallback** (model load failed entirely): simple word-matching rule

All three paths normalise probabilities to sum to 1.0 and return the same response shape.

**Training dataset (built-in):** 45 long-form synthetic course feedback texts — 15 positive, 15 neutral, 15 negative — defined in `sentiment.py`. Real feedback from MongoDB can be merged in via the API or CLI.

**Fine-tuning config:** AdamW, LR=2e-5, weight_decay=0.01, 3 epochs, batch=8, warmup_ratio=0.1, 85/15 train/eval split, best model saved by accuracy.

---

### 2. BERTopic Topic Extraction

Corpus size determines which path runs:

```
>= 10 texts → Full BERTopic pipeline
  SentenceTransformer (all-MiniLM-L6-v2) → 384-dim embeddings
  UMAP (n_components=min(5, n-1), cosine)
  HDBSCAN (min_cluster_size=2, eom)
  CountVectorizer (ngram 1-2, min_df=1)
  KeyBERTInspired representation
  → Topics: [{id, label, keywords[8], count}]

1-9 texts → TF-IDF keyword fallback
  Per-text word frequency, shared keyword grouping
  → Same output format as BERTopic (frontend works identically)

0 texts → Empty result
```

The fitted BERTopic model is saved to `./models/bertopic_model/` after the first full run and reloaded on subsequent requests. UMAP `n_neighbors` is clamped to `min(n_docs-1, 15)` to avoid errors on small corpora that reach the BERTopic threshold.

---

### 3. distilbart-cnn-12-6 Summarization

Single review:
```
Input text
    │
BartTokenizer (max_length=1024, truncation)
    │
BartForConditionalGeneration (distilbart-cnn-12-6, ~300 MB)
    │
Beam search (num_beams=4, no_repeat_ngram_size=3, length_penalty=1.5)
    │
Abstractive summary (20–300 tokens configurable)
```

Corpus / course-level (Map-Reduce):
```
[review1, review2, ..., reviewN]
  Step 1 — Map:    T5 summarizes each review → 50 word mini-summaries
  Step 2 — Merge:  Join with ". " (period separator, not " | ")
  Step 3 — Reduce: BART summarizes merged text → final course summary
```

The merged string is capped at 500 words before the reduce step. `max_length` during generation is capped at 1024 (BART's position embedding limit) to prevent out-of-range errors.

**Fallback:** If the model fails to load, an extractive fallback returns the first sentence of the input. The fallback strips the internal corpus prompt prefix so it never appears in the output.

---

## API Reference

Base URL: `http://localhost:8001`  
All endpoints are under `/ml/`

### Sentiment

**`POST /ml/sentiment/analyze`** — Single text
```json
// Request
{ "text": "This course was fantastic!", "rating_overall": 5 }

// Response
{
  "label": "positive",
  "score": 0.8412,
  "confidence": 0.9234,
  "probabilities": { "negative": 0.03, "neutral": 0.05, "positive": 0.92 },
  "model": "distilbert-finetuned"
}
```

**`POST /ml/sentiment/batch`** — Multiple texts
```json
// Request
{
  "texts": ["Great course!", "Poor quality.", "It was okay."],
  "rating_overalls": [5, 1, 3]   // optional, defaults to 3 per text
}
// Response: results[], total, positive_count, neutral_count, negative_count, avg_score
```

---

### Topics

**`POST /ml/topics/extract`**
```json
// Request
{
  "texts": ["Instructor is excellent...", "Resources are lacking...", "Good content..."],
  "course_name": "Machine Learning CS401"
}

// Response
{
  "topics": [
    {
      "topic_id": 0,
      "label": "instructor_teaching_quality",
      "keywords": ["instructor", "teaching", "explains", "clear"],
      "count": 3
    }
  ],
  "assignments": [0, 1, 0],
  "total_topics": 2,
  "outlier_count": 0,
  "note": "BERTopic clustering on 12 texts"   // or TF-IDF note for small corpora
}
```

---

### Summarization

**`POST /ml/summarize/text`** — Single review
```json
// Request
{ "text": "This ML course was fantastic...", "max_output_length": 80, "min_output_length": 20, "num_beams": 4 }

// Response
{ "summary": "...", "input_length": 42, "output_length": 18, "compression": 2.3, "model": "sshleifer/distilbart-cnn-12-6" }
```

**`POST /ml/summarize/corpus`** — All reviews for a course (Map-Reduce)
```json
// Request
{ "texts": ["Review 1...", "Review 2...", "Review 3..."], "course_name": "Advanced Data Structures", "max_output_length": 120 }

// Response
{ "summary": "...", "key_themes": ["course content", "instructor quality"], "total_reviews": 3, "avg_length": 42, "model": "sshleifer/distilbart-cnn-12-6" }
```

---

### Full Pipeline

**`POST /ml/analyze/feedback`** — Called by the backend on every student submission
```json
// Request
{ "text": "Excellent course with clear explanations.", "rating_overall": 5 }
// Response: { sentiment: SentimentResponse, summary: SummarizeResponse, text_length: int }
```

**`POST /ml/analyze/course`** — Called by the backend for Admin Analytics
```json
// Request
{
  "texts": ["Review 1", "Review 2", "..."],
  "course_name": "Machine Learning",
  "ratings": [5, 2, 3],          // per-review star ratings for neutral detection
  "max_output_length": 130
}
// Response: { sentiment_breakdown, sentiments[], topics, summary }
```

---

### Training & Status

**`POST /ml/train/sentiment`** — Fine-tune DistilBERT (runs as background task)
```json
{
  "real_feedback": [
    {"text_feedback": "Great course!", "sentiment": "positive"}
  ],
  "epochs": 3,
  "batch_size": 8
}
```
Returns immediately; check `GET /ml/status` to see when training completes.

**`GET /ml/train/report`** — Last training results (loss, accuracy, sample counts, timestamp)

**`GET /ml/status`** — Model load state
```json
{
  "distilbert_finetuned": true,
  "summarizer_loaded": true,
  "bertopic_fitted": false,
  "device": "cpu",
  "model_dir": "./models"
}
```

---

## CLI Training

```bash
# Fine-tune on built-in 45-sample synthetic corpus:
python scripts/train_distilbert.py

# Augment with real feedback exported from MongoDB:
python scripts/train_distilbert.py --data data/sample_feedback.json --epochs 5

# Custom model directory:
python scripts/train_distilbert.py --model-dir /path/to/models --batch-size 16
```

JSON format for `--data`:
```json
[
  {"text_feedback": "Great course!", "sentiment": "positive"},
  {"text_feedback": "Very poor.",    "sentiment": "negative"}
]
```

Valid `sentiment` values: `positive`, `neutral`, `negative`. Invalid entries are silently skipped.

---

## Running Tests

```bash
pytest tests/ -v
```

Tests cover: sentiment key structure, score/confidence ranges, probability normalisation, positive/negative polarity, batch with/without ratings, batch padding, training data completeness, summarizer model lock (non-BART rejected), corpus separator fix, empty corpus, topic extraction for all corpus sizes (0, 1–4, 5+), topic keyword presence, and TF-IDF `note` field.

---

## Deployment

Run all three services together:

```
Port 3000 — React frontend
Port 8000 — FastAPI backend
Port 8001 — ML microservice  ← this service
```

The backend reads `ML_SERVICE_URL` from its `.env` (default `http://localhost:8001`) and calls this service on every feedback submission and analytics refresh.

For production, use a GPU instance (e.g. AWS `g4dn.xlarge`) and set `DEVICE=cuda` in `.env`.

---

## Tech Stack

| Layer | Library |
|-------|---------|
| Web framework | FastAPI + Uvicorn |
| DistilBERT | `transformers` (HuggingFace), `datasets`, `evaluate` |
| BERTopic | `bertopic`, `sentence-transformers`, `umap-learn`, `hdbscan` |
| Summarization | `transformers` (BartForConditionalGeneration + BartTokenizer) |
| Training | HuggingFace `Trainer` API |
| Validation | Pydantic v2 + pydantic-settings |
| Testing | pytest |