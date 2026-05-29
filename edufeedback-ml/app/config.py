from pydantic_settings import BaseSettings
from pathlib import Path


class MLSettings(BaseSettings):
    ML_SERVICE_PORT: int = 8001
    ML_SERVICE_HOST: str = "0.0.0.0"
    DEBUG:           bool = True

    MODEL_DIR:      str = "./models"
    NLTK_DATA_PATH: str = "./nltk_data"

    DISTILBERT_BASE: str = "distilbert-base-uncased"

    # Summarization model — locked to distilbart-cnn-12-6 for both dev and prod.
    # ~300 MB, BART architecture, fine-tuned on CNN/DailyMail.
    # summarizer.py will override any non-BART model back to this default.
    SUMMARIZER_MODEL: str = "sshleifer/distilbart-cnn-12-6"

    BERTOPIC_MIN_TOPIC_SIZE: int = 2
    BERTOPIC_NR_TOPICS:      int = 8

    DEVICE: str = "cpu"

    @property
    def model_path(self) -> Path:
        p = Path(self.MODEL_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def device(self) -> str:
        if self.DEVICE == "auto":
            import torch
            return "cuda" if torch.cuda.is_available() else "cpu"
        return self.DEVICE

    @property
    def sentiment_model_path(self) -> Path:
        return self.model_path / "sentiment_distilbert"

    class Config:
        env_file = ".env"


settings = MLSettings()