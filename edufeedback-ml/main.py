"""
EduFeedback ML Microservice
============================
Standalone FastAPI server exposing NLP/ML endpoints.

Models:
  - DistilBERT  → Sentiment Analysis (fine-tuned on feedback domain)
  - BERTopic    → Topic Extraction (Sentence-BERT + UMAP + HDBSCAN)
  - BART         → Text Summarization (abstractive)


"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers.ml_router import router
from app.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting EduFeedback ML Service v2.0...")
    logger.info(f"Summarizer : {settings.SUMMARIZER_MODEL}")
    logger.info(f"Device     : {settings.DEVICE}")
    logger.info(f"Model dir  : {settings.MODEL_DIR}")

    try:
        from app.ml.pipeline import get_pipeline
        pipeline = get_pipeline(model_dir=settings.MODEL_DIR)

        # Pre-load BART (downloads ~1.6GB on first run)
        logger.info(f"Loading BART summarizer: {settings.SUMMARIZER_MODEL}")
        _ = pipeline.summarizer
        logger.info("BART summarizer ready")

        # Pre-load DistilBERT
        logger.info("Loading DistilBERT sentiment model...")
        _ = pipeline.sentiment
        if pipeline.sentiment.is_finetuned:
            logger.info("Fine-tuned DistilBERT loaded (3-class)")
        else:
            logger.info("SST-2 fallback active - POST /ml/train/sentiment to fine-tune")

        logger.info("All models ready - ML Service is live")

    except Exception as e:
        logger.warning(f"Pre-load warning: {e}")
        logger.warning("Models will load on first request")

    yield
    logger.info("ML Service shutting down")


app = FastAPI(
    title="EduFeedback ML Service",
    version="2.0.0",
    description=(
        "EduFeedback ML Microservice\n\n"
        "Models:\n"
        "- DistilBERT: 3-class sentiment (fine-tuned)\n"
        "- BERTopic: theme extraction\n"
        "- BART-large-CNN: abstractive summarization"
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/ml", tags=["ML Inference"])


@app.get("/", tags=["Health"])
async def root():
    return {
        "service":     "EduFeedback ML Service",
        "version":     "2.0.0",
        "status":      "running",
        "summarizer":  settings.SUMMARIZER_MODEL,
        "docs":        "/docs",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
