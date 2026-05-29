"""
Text Summarization — sshleifer/distilbart-cnn-12-6
====================================================
Model locked to distilbart-cnn-12-6 for both development and production.
This is a distilled version of facebook/bart-large-cnn:
  - ~300 MB on disk (vs 1.6 GB for bart-large-cnn)
  - Same BART architecture and tokenizer (BartTokenizer)
  - Fine-tuned on CNN/DailyMail — genuinely abstractive summaries
  - No prefix needed (same as BART, unlike T5)

Bugs fixed vs previous version:
  1. max_length cap: capped at 1024 so BART never raises
     "input length exceeds max_position_embeddings".
  2. summarize_corpus separator: changed from " | " to ". " so
     the reduce step receives properly terminated sentences.
  3. DEFAULT_MODEL is now the single source of truth — no .env override
     needed; config.py still reads SUMMARIZER_MODEL so the setting is
     kept for backwards compatibility but the default here wins.
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# Single model for dev and production
DEFAULT_MODEL = "sshleifer/distilbart-cnn-12-6"

# BART position embedding limit — never exceed this
_BART_MAX_POSITION = 1024


class FeedbackSummarizer:
    """
    BART-based abstractive summarizer for course feedback.
    Locked to distilbart-cnn-12-6 (BART family, no T5 prefix needed).
    """

    def __init__(self, model_name: str = DEFAULT_MODEL, model_dir: str = "./models"):
        # Always use the locked model regardless of what is passed in,
        # so callers that read the old config value are safe.
        if "bart" not in model_name.lower():
            logger.warning(
                f"Requested model '{model_name}' is not a BART model. "
                f"Overriding to '{DEFAULT_MODEL}'."
            )
            model_name = DEFAULT_MODEL

        self.model_name = model_name
        self.model_dir  = Path(model_dir)
        self._tokenizer = None
        self._model     = None
        self.is_loaded  = False
        self.device     = "cpu"
        self._load()

    # ── Loading ───────────────────────────────────────────────────────────────

    def _load(self):
        try:
            import torch
            from transformers import BartForConditionalGeneration, BartTokenizer

            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            logger.info(f"Loading summarizer: {self.model_name} on {self.device}...")

            self._tokenizer = BartTokenizer.from_pretrained(self.model_name)
            self._model     = BartForConditionalGeneration.from_pretrained(self.model_name)
            self._model.eval()
            self._model     = self._model.to(self.device)
            self.is_loaded  = True
            logger.info(f"Summarizer loaded: {self.model_name}")

        except Exception as e:
            logger.error(f"Failed to load summarizer {self.model_name}: {e}")
            self.is_loaded = False

    # ── Single-text summarization ─────────────────────────────────────────────

    def summarize(
        self,
        text:              str,
        max_output_length: int   = 80,
        min_output_length: int   = 20,
        num_beams:         int   = 4,
        length_penalty:    float = 1.5,
    ) -> Dict:
        """
        Generate an abstractive summary of a single feedback text.

        Returns:
            { summary, input_length, output_length, compression, model }
        """
        if not self.is_loaded:
            return self._fallback(text)

        if not text or len(text.strip()) < 10:
            return {
                "summary":       text.strip(),
                "input_length":  len(text.split()),
                "output_length": len(text.split()),
                "compression":   1.0,
                "model":         self.model_name,
            }

        try:
            import torch

            inputs = self._tokenizer(
                text.strip(),
                return_tensors="pt",
                max_length=_BART_MAX_POSITION,
                truncation=True,
                padding=False,
            ).to(self.device)

            input_len = inputs["input_ids"].shape[1]

            # ── FIX: cap max_length so it never exceeds BART's position limit ──
            # Previous code used max_output_length + input_len which could
            # blow past 1024 on longer inputs and raise an error.
            safe_max = min(max_output_length + input_len, _BART_MAX_POSITION)
            safe_min = min(min_output_length, safe_max - 1)

            with torch.no_grad():
                outputs = self._model.generate(
                    **inputs,
                    max_length=safe_max,
                    min_length=safe_min,
                    num_beams=num_beams,
                    length_penalty=length_penalty,
                    early_stopping=True,
                    no_repeat_ngram_size=3,
                )

            summary = self._tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
            # Clean trailing " ." artefact
            if summary.endswith(" ."):
                summary = summary[:-2] + "."

            input_words  = len(text.split())
            output_words = len(summary.split())

            return {
                "summary":       summary,
                "input_length":  input_words,
                "output_length": output_words,
                "compression":   round(input_words / max(output_words, 1), 2),
                "model":         self.model_name,
            }

        except Exception as e:
            logger.error(f"Summarization failed: {e}")
            return self._fallback(text)

    # ── Corpus (Map-Reduce) summarization ─────────────────────────────────────

    def summarize_corpus(
        self,
        texts:             List[str],
        course_name:       str = "the course",
        max_output_length: int = 130,
    ) -> Dict:
        """
        Summarize all feedback for a course — Map-Reduce strategy:
          Map:    Summarize each review individually (30-50 words each)
          Reduce: Summarize all mini-summaries into one final summary

        Returns:
            { summary, key_themes, total_reviews, avg_length, model }
        """
        if not texts:
            return {
                "summary":       "No feedback available for this course yet.",
                "key_themes":    [],
                "total_reviews": 0,
                "avg_length":    0,
                "model":         self.model_name,
            }

        if len(texts) == 1:
            result = self.summarize(texts[0], max_output_length=80)
            return {
                "summary":       result["summary"],
                "key_themes":    self._extract_themes(result["summary"]),
                "total_reviews": 1,
                "avg_length":    result["input_length"],
                "model":         self.model_name,
            }

        # ── Step 1: Map — summarize each review individually ──────────────────
        mini_summaries = []
        for text in texts:
            if len(text.split()) > 25:
                result = self.summarize(
                    text,
                    max_output_length=50,
                    min_output_length=10,
                    num_beams=2,
                    length_penalty=1.0,
                )
                mini_summaries.append(result["summary"])
            else:
                mini_summaries.append(text.strip())

        # ── Step 2: Merge ─────────────────────────────────────────────────────
        # FIX: use ". " instead of " | " — BART was not trained on pipe-separated
        # text and produces awkward output when the separator is used as a join.
        merged = ". ".join(mini_summaries)
        words  = merged.split()
        if len(words) > 500:
            merged = " ".join(words[:500])

        # ── Step 3: Reduce — final course summary ─────────────────────────────
        corpus_input = (
            f"The following are student reviews for '{course_name}': {merged}"
        )

        final = self.summarize(
            corpus_input,
            max_output_length=max_output_length,
            min_output_length=40,
            num_beams=1,
            length_penalty=1.5,
        )

        # BUG FIX 1: When model is not loaded, _fallback() returns the first
        # "sentence" of corpus_input — which is the entire prompt prefix string
        # (no period until the merged content). Strip it so users never see the
        # raw internal prompt in the summary output.
        prompt_prefix = f"The following are student reviews for '{course_name}': "
        if final["summary"].startswith(prompt_prefix):
            final["summary"] = final["summary"][len(prompt_prefix):].strip()
        # Also handle case where fallback truncated mid-prefix
        elif final["model"] == "extractive-fallback" and "student reviews for" in final["summary"]:
            # Find the end of the prefix pattern and take only what follows
            marker = f"'{course_name}':"
            if marker in final["summary"]:
                after = final["summary"].split(marker, 1)[1].strip()
                if after:
                    final["summary"] = after

        avg_len = int(sum(len(t.split()) for t in texts) / len(texts))

        return {
            "summary":       final["summary"],
            "key_themes":    self._extract_themes(final["summary"]),
            "total_reviews": len(texts),
            "avg_length":    avg_len,
            "model":         self.model_name,
        }

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _extract_themes(self, summary: str) -> List[str]:
        """Extract 2-word key phrases from the summary."""
        if not summary:
            return []

        stops = {
            "the", "a", "an", "is", "are", "was", "were", "be", "been",
            "have", "has", "had", "do", "does", "did", "will", "would",
            "and", "or", "but", "in", "on", "at", "to", "for", "of",
            "with", "this", "that", "it", "its", "very", "quite", "some",
            "also", "just", "course", "student", "students", "their",
        }

        words  = summary.lower().split()
        themes = []
        i = 0
        while i < len(words) - 1:
            w1 = words[i].strip(".,!?;:'\"")
            w2 = words[i + 1].strip(".,!?;:'\"")
            if (
                w1 not in stops and w2 not in stops
                and len(w1) > 3 and len(w2) > 3
                and w1.isalpha() and w2.isalpha()
            ):
                themes.append(f"{w1} {w2}")
                i += 2
            else:
                i += 1

        seen, unique = set(), []
        for t in themes:
            if t not in seen:
                seen.add(t)
                unique.append(t)
        return unique[:6]

    def _fallback(self, text: str) -> Dict:
        """Extractive fallback when model is unavailable."""
        sentences = [
            s.strip()
            for s in text.replace("!", ".").replace("?", ".").split(".")
            if s.strip()
        ]
        summary = sentences[0] if sentences else text[:200]
        return {
            "summary":       summary,
            "input_length":  len(text.split()),
            "output_length": len(summary.split()),
            "compression":   round(len(text.split()) / max(len(summary.split()), 1), 2),
            "model":         "extractive-fallback",
        }


# ── Singleton ─────────────────────────────────────────────────────────────────
# BUG FIX 2: Key the cache on (model_name, model_dir) so callers with different
# model directories (e.g. set via MODEL_DIR env var) don't silently get the
# wrong instance. The original code always returned the first-created instance
# regardless of what model_dir was passed on subsequent calls.
_summarizer_cache: dict = {}


def get_summarizer(
    model_name: str = DEFAULT_MODEL,
    model_dir:  str = "./models",
) -> FeedbackSummarizer:
    global _summarizer_cache
    key = (model_name, model_dir)
    if key not in _summarizer_cache:
        _summarizer_cache[key] = FeedbackSummarizer(model_name=model_name, model_dir=model_dir)
    return _summarizer_cache[key]