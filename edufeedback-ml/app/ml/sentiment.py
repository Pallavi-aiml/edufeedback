"""
Sentiment Analysis — Fine-tuned DistilBERT
===========================================
Architecture:
  DistilBERT (distilbert-base-uncased)
    └── Dropout(0.3)
    └── Linear(768 → 3)   [negative, neutral, positive]

Training:
  - Fine-tuned on course feedback dataset (synthetic + real)
  - Uses HuggingFace Trainer API
  - Saved to ./models/sentiment_distilbert/

Inference:
  - Loads fine-tuned weights if available
  - Falls back to zero-shot classification via pipeline if not trained yet
  - Returns label + per-class probabilities + confidence
  - rating_overall (1-5) is accepted on analyze() and analyze_batch()
    so callers in pipeline.py and ml_router.py never crash with TypeError.
    When using the SST-2 fallback, a rating of 3 nudges the result toward
    neutral; when the fine-tuned model is loaded the rating is not needed
    (the model already has a neutral head) but is still accepted silently.
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import numpy as np

logger = logging.getLogger(__name__)

# ── Label mapping ─────────────────────────────────────────────────────────────
ID2LABEL = {0: "negative", 1: "neutral", 2: "positive"}
LABEL2ID = {"negative": 0, "neutral": 1, "positive": 2}


# ── Training data (course-feedback domain specific) ───────────────────────────
TRAINING_DATA = [
    # Positive
    ("This course was an excellent learning experience from start to finish. The instructor explained each topic with patience and used practical examples that made difficult concepts much easier to understand. The assignments were meaningful, the grading was fair, and the course materials were organized in a way that supported steady progress throughout the semester. I especially appreciated the balance between theory and application, because it helped me connect classroom learning to real situations. The overall atmosphere was supportive, engaging, and motivating, and I genuinely felt more confident in the subject by the end of the course.", "positive"),
    ("I found this course to be highly valuable and well designed. The lectures were clear, the explanations were detailed, and the instructor consistently encouraged questions and discussion. The project work was practical and allowed students to apply what they learned in a real way. I also liked that the course covered a broad range of topics without feeling rushed or overwhelming. The resources provided for revision were helpful, and the feedback on assignments was specific enough to improve my understanding. Overall, this course strengthened my knowledge and made me more interested in the subject.", "positive"),
    ("This was one of the best structured courses I have attended. The content moved in a logical order, and each module built naturally on the one before it. The instructor was knowledgeable and made even complex topics feel approachable by using examples from daily life and industry applications. The lab work and assignments were challenging in a good way because they encouraged deeper thinking rather than simple memorization. I appreciated the prompt responses to doubts and the constructive comments on my submissions. The learning experience was engaging, rewarding, and genuinely enjoyable.", "positive"),
    ("I really enjoyed this course because it combined strong teaching with useful practical activities. The instructor’s style was calm, confident, and easy to follow, which made a big difference when learning new concepts. The exercises were well chosen and supported the lecture content very effectively. I also liked that the course included examples from current industry practices, which made the subject feel relevant and useful. The assessments were fair and gave me a chance to demonstrate actual understanding. By the end, I felt that I had gained both knowledge and confidence.", "positive"),
    ("This course exceeded my expectations in many ways. The instructor was enthusiastic, prepared, and consistently focused on helping students understand the material rather than just finish the syllabus. The lectures were interactive and included enough explanation, examples, and recap to keep the class engaged. The assignments were meaningful and reinforced the important ideas covered in class. I also appreciated the well-organized resources, because they made revision much easier before exams. The course created a positive learning environment, and I left with a much stronger grasp of the subject than I had before.", "positive"),
    ("The overall quality of this course was outstanding. Every topic was explained with clarity and supported by examples that made abstract ideas easier to understand. The instructor maintained a steady pace and made sure that students had enough time to ask questions and clarify doubts. I found the practical tasks especially useful because they allowed me to apply the theory in a hands-on way. The assessment pattern was transparent and the feedback on submitted work was genuinely helpful. This course felt thoughtfully designed, academically strong, and very beneficial for learning.", "positive"),
    ("I had a very positive experience with this course. The instructor explained the subject in a way that felt both simple and deep, which is not easy to achieve. The course content was relevant, the examples were realistic, and the assignments were directly connected to what was taught in class. I also appreciated the supportive environment, where questions were welcomed and students were encouraged to participate actively. The material was not only informative but also engaging, and I finished the course feeling motivated to study the topic further on my own.", "positive"),
    ("This course was extremely helpful for developing a solid understanding of the subject. The instructor had a clear teaching style and made good use of diagrams, demonstrations, and practical examples. The pacing was comfortable, and the course did a great job of balancing theoretical knowledge with useful application. I especially liked the way the assignments were designed to reinforce each module in a meaningful way. The resources were neatly organized and easy to review later. Overall, this course delivered real value and made the learning process both effective and enjoyable.", "positive"),
    ("I was impressed by how well this course was delivered. The instructor was very knowledgeable and clearly prepared for every lecture, which created confidence in the material being taught. The explanations were detailed without becoming too complicated, and the examples helped connect each idea to real-world use cases. The assignment feedback was thoughtful and pointed out exactly where improvement was needed. I also liked that the course encouraged independent thinking and active participation. It was a satisfying learning experience that genuinely improved my understanding and skills in the subject.", "positive"),
    ("The course provided an excellent foundation in the subject while still keeping the content interesting and practical. The instructor encouraged discussion and made sure difficult concepts were revisited when needed. I appreciated that the course did not rely only on slides, but also used activities, examples, and short tasks to keep students involved. The project work was useful and gave a realistic sense of how the topic applies outside the classroom. The overall experience felt balanced, supportive, and informative, and I would gladly recommend it to others.", "positive"),
    ("This course was well organized and very engaging. The instructor demonstrated both subject expertise and strong communication skills, which made each lecture easy to follow. I found the practical examples especially useful because they made complex ideas feel more concrete and memorable. The assignments were fair, and the grading expectations were clear from the beginning. I also appreciated the consistent structure of the course, because it made studying and revising much easier. The learning experience was positive overall, and I genuinely feel that I gained useful knowledge from it.", "positive"),
    ("I really valued this course because it gave me a strong balance of theory, practice, and feedback. The instructor explained each concept carefully and used examples that made the topic more understandable. I liked that the course included both individual and group work, since that helped improve both my technical understanding and collaboration skills. The resources were useful for revision, and the instructor was approachable when students had doubts. The course felt thoughtful and complete, and it left me with a much stronger understanding of the subject area.", "positive"),
    ("This course stood out because of its excellent teaching quality and practical relevance. The instructor kept the class engaged by using examples, short discussions, and real-world case studies that made the subject more interesting. The assignments were neither too easy nor too difficult, which made them effective for learning. I also appreciated that the course materials were clear and well structured, so revising later was not stressful. Overall, it was a positive academic experience that helped me build confidence and deepen my understanding of the subject.", "positive"),
    ("The learning experience in this course was very rewarding. The instructor had a clear and encouraging teaching style, and the lessons were presented in a logical sequence that made sense from week to week. I found the combination of lecture content, practice exercises, and project tasks very effective. The class environment was respectful and supportive, which made it easier to ask questions and stay engaged. The course not only helped me understand the subject better but also improved my ability to apply it in a practical way.", "positive"),
    ("I found this course to be highly effective and enjoyable. The instructor explained difficult ideas in a clear way and kept returning to important points so that students could follow along without confusion. The practical work was especially valuable because it reinforced the theory and helped me see how the concepts work in real situations. The resources were helpful, the feedback was detailed, and the overall pacing was very comfortable. This course gave me both knowledge and confidence, and I would say it was one of the stronger courses I have taken.", "positive"),

    # Neutral
    ("This course was acceptable overall, though it did not stand out in any major way. The content covered the required topics and the instructor explained the basics clearly, but some sections felt more engaging than others. A few lectures were easy to follow, while others moved a bit too quickly and needed extra self-study afterward. The assignments were manageable and matched the syllabus, although they were not especially challenging. The course met its basic goals and provided a fair learning experience, but there was room for stronger interaction and more practical application.", "neutral"),
    ("My experience with this course was balanced, with both strengths and areas that could be improved. The instructor had solid subject knowledge and the lecture content was generally accurate and relevant. However, the delivery style was sometimes a little dry, so it was harder to stay fully engaged for longer sessions. The materials were useful for revision, and the assessments reflected the core topics adequately. Overall, the course was decent and served its purpose, though it did not feel especially memorable or highly innovative compared to other classes.", "neutral"),
    ("The course provided a reasonable introduction to the subject. Some lectures were interesting and gave useful examples, while others felt more theoretical and less connected to real-life applications. The assignments were fair and the grading was consistent, which I appreciated. I would have liked more hands-on activities and a little more time spent on the more difficult sections. Still, the course covered the expected material and gave me a workable understanding of the topic. It was not disappointing, but it also was not particularly exciting or exceptional.", "neutral"),
    ("This was a satisfactory course that covered the core ideas in a mostly organized way. The instructor was knowledgeable and able to answer questions when asked, but the pace was not always consistent across topics. Some modules felt well prepared, while others seemed to need a little more development and explanation. The assignments were useful for practice, though a few of them could have been more directly connected to the lecture content. Overall, the course met the academic requirements and provided a decent learning experience without being especially strong or weak.", "neutral"),
    ("I found this course to be moderately useful. The lessons covered the important concepts, and the instructor made an effort to explain things clearly. At the same time, some lectures were more engaging than others, and a few topics could have benefited from additional examples or demonstrations. The course resources were adequate, and the assessments were fair enough for the level of study. It was a solid, functional course that helped me learn the basics, but it did not create a particularly strong impression or leave a lasting impact.", "neutral"),
    ("The course was fine overall and delivered the expected content in a steady manner. The instructor knew the subject well, but the teaching style was fairly straightforward and did not vary much from class to class. The assignments were reasonable and helped reinforce the material, although they were not especially creative. I liked that the course stayed close to the syllabus and did not become confusing. On the other hand, I think more discussion and practical application would have made it more engaging. It was an average but acceptable academic experience.", "neutral"),
    ("This course had a mix of useful and ordinary elements. The subject matter itself was relevant, and the instructor covered the main points clearly enough for students to follow. However, the class sessions sometimes felt repetitive, and some topics were handled in a way that made them less memorable. The coursework was manageable and the feedback was sufficient, but there was not much beyond the basic requirements. The course did its job and helped me understand the subject at a general level, though it did not feel especially inspiring or advanced.", "neutral"),
    ("I would describe this course as satisfactory but not exceptional. The instructor explained the material clearly in most cases, and the course structure made it easy to know what was expected. Some topics were more interesting than others, and there were moments when the pace felt either a little slow or a little rushed. The assignments were appropriate for the subject, though a few more real-world examples would have helped. Overall, the course was balanced and fair, and it gave me the expected level of understanding without going much further.", "neutral"),
    ("The course met the basic learning objectives and was generally okay in quality. The instructor was prepared and the lecture material was relevant, but the sessions could have benefited from more interaction and better pacing. I found the readings helpful, and the assignments gave some practice with the topics covered in class. Still, the course did not fully keep my attention throughout the semester, partly because the delivery was fairly standard. It was a practical and adequate course, but it did not leave a very strong positive or negative impression.", "neutral"),
    ("This course was neither especially strong nor particularly weak. The topics were appropriate for the level, and the instructor handled the core material competently. Some lessons were informative and easy to follow, while others felt somewhat repetitive or too brief. The assessments were fair and the course resources were acceptable, though a bit more variety in teaching methods would have improved the experience. In general, it was a usable and acceptable course that satisfied the basic academic requirements, but it did not feel especially engaging or distinctive.", "neutral"),
    ("I found the course to be useful in a general sense. It covered the main concepts and gave me enough information to understand the subject at an introductory level. The instructor did a decent job, although the class sometimes lacked energy and depth in certain modules. The assignments were straightforward and aligned with the lessons, which made them easy to complete. At the same time, I think the course could have included more practical demonstrations. Overall, it was a fair experience that served its purpose but did not go beyond expectations.", "neutral"),
    ("The course was decent and delivered the expected content without major issues. The instructor was knowledgeable and the material was mostly well organized, though some parts were more engaging than others. I appreciated that the course stayed focused on the syllabus, but a few sections felt too brief and would have benefited from more explanation. The assignments and readings were acceptable, and the grading process was clear enough. It was a satisfactory academic experience overall, with a solid foundation but limited standout moments or exceptionally memorable elements.", "neutral"),
    ("This course was fairly balanced and met the standard expectations for a class of this type. The instructor explained the key ideas clearly, but the sessions sometimes felt routine rather than dynamic. The practical value was moderate, and the assignments were useful for checking understanding without being too difficult. I think the course would improve with more hands-on work and a bit more variety in the examples used. As it stands, it is a good enough course that provides the necessary knowledge, even if it does not feel especially engaging.", "neutral"),
    ("My overall impression of the course is that it was acceptable and well intentioned, though not particularly memorable. The instructor covered the main subjects competently, and the course materials were adequate for study and revision. Some lectures were more interesting than others, and a few topics could have been explained in more depth. The assignments matched the syllabus and were manageable. I did not have a bad experience, but I also did not feel strongly impressed. It was a middle-of-the-road course that delivered the basics without much extra.", "neutral"),
    ("This course was fairly useful, especially for getting an overview of the subject. The instructor was knowledgeable and the lectures included the key ideas needed to understand the basics. Still, the course could have gone a bit deeper in some areas and used more real examples to keep students engaged. The assignments were reasonable and the course progressed in a mostly organized way. I would say it was a good starting point for learning the topic, but there is definitely room for more depth, variety, and interactive teaching.", "neutral"),

    # Negative
    ("I was very disappointed with this course because it lacked clarity, structure, and consistent support. The instructor moved through topics too quickly without checking whether students understood the material, and that made the lectures difficult to follow. The assignments were confusing and often felt disconnected from what was taught in class. The resources provided were not enough for proper revision, and the feedback on submitted work was too brief to be useful. Overall, the course felt frustrating and poorly organized, and I would not recommend it in its current form.", "negative"),
    ("This course did not meet my expectations at all. The explanations were often vague, and important ideas were introduced without enough background or examples. I had to rely heavily on outside sources just to keep up with the basic content. The assignments seemed unclear, and the grading criteria were not explained properly. There was very little interaction in class, so asking doubts did not help much either. The whole experience felt disjointed and stressful, and it became difficult to stay motivated throughout the semester.", "negative"),
    ("I found this course poorly delivered and difficult to benefit from. The instructor seemed unprepared at times, and several lectures lacked a clear flow from one topic to the next. The slides were overloaded with text, which made the sessions less engaging and harder to understand. The assignment instructions were not detailed enough, and that caused unnecessary confusion among students. I also felt the course materials were outdated and did not reflect current practices. The experience was frustrating, and I think the course needs major improvement.", "negative"),
    ("The course was a disappointing experience because the teaching style made it hard to learn anything in a meaningful way. The instructor rushed through complex concepts without enough explanation, and there was little opportunity for discussion or clarification. The practical work was poorly designed and did not help reinforce the theory. Some deadlines were unclear, and the feedback on assessments was not specific enough to be helpful. Overall, the course felt incomplete and underdeveloped, and I left with a weaker understanding than I expected.", "negative"),
    ("I struggled with this course from the beginning because the structure was weak and the content delivery was inconsistent. Some sessions were rushed while others felt slow and repetitive, which made it hard to stay focused. The instructor did not always address student doubts properly, and the assignments often seemed unrelated to the lecture material. The resources were insufficient for self-study, especially when trying to prepare for exams. This course needs stronger planning, clearer communication, and much better support for students.", "negative"),
    ("This course was unsatisfactory in several important ways. The concepts were not explained clearly enough, so many students were left confused about even the core topics. The instructor relied too heavily on slides and did not provide enough real examples or demonstrations. The assignments were repetitive, and the expectations were not always communicated well. I also found the course materials limited and not very useful when reviewing on my own. The overall learning experience was frustrating, and I believe the course should be redesigned more carefully.", "negative"),
    ("I did not have a good experience with this course. The lectures were often hard to follow because the instructor assumed too much prior knowledge and did not slow down for important concepts. The assignments were confusing, and the instructions sometimes left too much room for interpretation. When I asked for clarification, the responses were not always timely or helpful. The course lacked energy, structure, and clear educational direction. It felt like a missed opportunity to teach the subject properly, and that made the semester more stressful than necessary.", "negative"),
    ("The overall quality of this course was poor. The topics were not introduced in a logical order, which made it hard to build understanding as the semester progressed. The instructor rarely used practical examples, so the theory felt abstract and disconnected from reality. The assessment process also felt unclear, because the grading expectations were not always transparent. I spent too much time trying to figure out what was required rather than actually learning the subject. The course needs serious changes in organization, delivery, and student support.", "negative"),
    ("This course was frustrating because it lacked both clarity and consistency. Some lectures were overloaded with information, while others skipped over important details entirely. The result was that students had to fill in many gaps on their own. The assignments did not always match the content covered in class, and the feedback offered little guidance for improvement. I also found the course resources disappointing because they were not detailed enough for revision. The experience felt unbalanced and unhelpful, and it did not support effective learning.", "negative"),
    ("I was unhappy with this course because the teaching approach did not support student learning very well. The instructor moved quickly, explained concepts briefly, and then moved on without confirming understanding. The course materials were not updated, and the examples used in class felt limited and outdated. The assignments were also hard to interpret, which made completing them more stressful than it should have been. The class lacked meaningful engagement, and I often felt lost rather than supported. It was a disappointing and unproductive experience.", "negative"),
    ("The course content itself had potential, but the way it was taught made the experience very poor. Important ideas were skipped or covered too quickly, and that caused confusion across multiple topics. The instructor did not provide enough guidance for the assignments, and the feedback after submission was too vague to be useful. I also found the overall pacing inconsistent, which made it difficult to plan study time effectively. The course needs better structure, better explanation, and more communication if it is going to be helpful to students.", "negative"),
    ("This course fell short in almost every area that matters. The teaching was not engaging, the explanations were incomplete, and the materials were not strong enough to support learning independently. I felt like the course assumed students already knew too much, which made it hard to keep up. The assignments were not clearly aligned with the lectures, and the lack of detailed feedback made improvement difficult. Overall, I came away feeling dissatisfied and less confident in the subject than I should have after completing the course.", "negative"),
    ("I found this course to be badly organized and difficult to benefit from. The instructor often jumped between topics without enough transition or explanation, and that made the content feel scattered. The assignments were not clearly framed, so many students were unsure about what was expected. The support available outside class also felt limited, which added to the frustration. The course materials were thin and not especially helpful for revision. In the end, the course did not provide the kind of learning experience I expected.", "negative"),
    ("The course was disappointing because the delivery was weak and the learning process felt unnecessarily difficult. The instructor spoke too quickly through important sections and did not spend enough time on the more complex ideas. The practical work was not very useful, and the assignments lacked clear purpose. I also felt that student questions were not addressed well, which made it hard to recover when confusion built up. The course would benefit from a complete revision of its teaching style, structure, and assignment design.", "negative"),
    ("My experience with this course was mostly negative. The instructor did not always explain topics in enough detail, and several lectures felt rushed or incomplete. The assignments were confusing, and the rubrics were not always easy to understand. I also found the course resources lacking, especially when trying to prepare for assessments on my own. There was little sense of progression from one topic to the next, so the semester felt disorganized. I would not describe this as a strong academic experience, and it definitely needs improvement.", "negative"),
]


class DistilBERTSentimentTrainer:
    """
    Fine-tunes DistilBERT on the course feedback domain.
    Uses HuggingFace Trainer for training loop, evaluation, and checkpointing.
    """

    def __init__(self, model_dir: str = "./models"):
        self.model_dir = Path(model_dir)
        self.save_path = self.model_dir / "sentiment_distilbert"
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

    def train(
        self,
        train_texts: List[str],
        train_labels: List[str],
        epochs: int = 3,
        batch_size: int = 8,
        learning_rate: float = 2e-5,
    ) -> Dict:
        """
        Fine-tune DistilBERT on labeled feedback texts.

        Args:
            train_texts:   List of raw feedback strings
            train_labels:  List of 'positive' | 'neutral' | 'negative'
            epochs:        Training epochs (3 recommended)
            batch_size:    Batch size (8 for CPU, 16+ for GPU)
            learning_rate: AdamW LR (2e-5 works well for fine-tuning)

        Returns:
            Training report dict
        """
        try:
            from transformers import (
                DistilBertForSequenceClassification,
                DistilBertTokenizerFast,
                TrainingArguments,
                Trainer,
                DataCollatorWithPadding,
            )
            from datasets import Dataset
            import evaluate
        except ImportError as e:
            return {"error": f"Missing dependency: {e}. Run: pip install transformers datasets evaluate"}

        logger.info(f"Fine-tuning DistilBERT on {len(train_texts)} samples (device={self.device})...")

        # ── Tokenizer ─────────────────────────────────────────────────────────
        tokenizer = DistilBertTokenizerFast.from_pretrained("distilbert-base-uncased")

        # ── Dataset ───────────────────────────────────────────────────────────
        label_ints = [LABEL2ID[l] for l in train_labels]
        raw = {"text": train_texts, "label": label_ints}

        dataset = Dataset.from_dict(raw)

        def tokenize(batch):
            return tokenizer(
                batch["text"],
                truncation=True,
                max_length=256,
                padding=False,
            )

        tokenized = dataset.map(tokenize, batched=True)

        # Train/eval split
        split = tokenized.train_test_split(test_size=0.15, seed=42)
        train_ds = split["train"]
        eval_ds  = split["test"]

        # ── Model ─────────────────────────────────────────────────────────────
        model = DistilBertForSequenceClassification.from_pretrained(
            "distilbert-base-uncased",
            num_labels=3,
            id2label=ID2LABEL,
            label2id=LABEL2ID,
        )

        # ── Training Arguments ────────────────────────────────────────────────
        training_args = TrainingArguments(
            output_dir=str(self.save_path),
            num_train_epochs=epochs,
            per_device_train_batch_size=batch_size,
            per_device_eval_batch_size=batch_size,
            learning_rate=learning_rate,
            weight_decay=0.01,
            warmup_ratio=0.1,
            evaluation_strategy="epoch",
            save_strategy="epoch",
            load_best_model_at_end=True,
            metric_for_best_model="accuracy",
            logging_steps=10,
            no_cuda=(self.device == "cpu"),
            report_to="none",
            save_total_limit=2,
        )

        # ── Metrics ───────────────────────────────────────────────────────────
        accuracy_metric = evaluate.load("accuracy")

        def compute_metrics(eval_pred):
            logits, labels = eval_pred
            preds = np.argmax(logits, axis=-1)
            return accuracy_metric.compute(predictions=preds, references=labels)

        # ── Trainer ───────────────────────────────────────────────────────────
        data_collator = DataCollatorWithPadding(tokenizer=tokenizer)

        trainer = Trainer(
            model=model,
            args=training_args,
            train_dataset=train_ds,
            eval_dataset=eval_ds,
            tokenizer=tokenizer,
            data_collator=data_collator,
            compute_metrics=compute_metrics,
        )

        train_result = trainer.train()
        eval_result  = trainer.evaluate()

        # ── Save fine-tuned model ─────────────────────────────────────────────
        trainer.save_model(str(self.save_path))
        tokenizer.save_pretrained(str(self.save_path))

        logger.info(f"DistilBERT fine-tuned and saved to {self.save_path}")

        return {
            "status":        "success",
            "train_samples": len(train_texts),
            "epochs":        epochs,
            "train_loss":    round(train_result.training_loss, 4),
            "eval_accuracy": round(eval_result.get("eval_accuracy", 0), 4),
            "model_path":    str(self.save_path),
            "device":        self.device,
        }


class SentimentAnalyzer:
    """
    Inference wrapper for the fine-tuned DistilBERT sentiment model.

    - Loads fine-tuned weights if ./models/sentiment_distilbert/ exists.
    - Falls back to SST-2 pipeline if no fine-tuned model is found.

    Both analyze() and analyze_batch() accept an optional rating_overall / ratings
    parameter so that callers in pipeline.py and ml_router.py work without
    changes.  When the fine-tuned model is active, the rating is ignored (the
    model's own neutral head is trusted).  In SST-2 fallback mode a rating of 3
    nudges the decision toward neutral.
    """

    def __init__(self, model_dir: str = "./models"):
        self.model_dir  = Path(model_dir)
        self.model_path = self.model_dir / "sentiment_distilbert"
        self._pipeline  = None
        self._load()

    # ── Loading ───────────────────────────────────────────────────────────────

    def _load(self):
        """Load the fine-tuned model pipeline (or SST-2 fallback)."""
        try:
            from transformers import pipeline as hf_pipeline

            if self.model_path.exists() and (self.model_path / "config.json").exists():
                logger.info(f"Loading fine-tuned DistilBERT from {self.model_path}")
                self._pipeline = hf_pipeline(
                    "text-classification",
                    model=str(self.model_path),
                    tokenizer=str(self.model_path),
                    device=-1,       # CPU; use 0 for GPU
                    top_k=None,      # return all class scores
                    truncation=True,
                    max_length=256,
                )
                self.is_finetuned = True
            else:
                logger.warning(
                    "No fine-tuned model found — using SST-2 fallback. "
                    "Run POST /ml/train/sentiment to fine-tune DistilBERT."
                )
                self._pipeline = hf_pipeline(
                    "text-classification",
                    model="distilbert-base-uncased-finetuned-sst-2-english",
                    device=-1,
                    top_k=None,
                    truncation=True,
                    max_length=256,
                )
                self.is_finetuned = False

        except Exception as e:
            logger.error(f"Failed to load sentiment model: {e}")
            self._pipeline    = None
            self.is_finetuned = False

    # ── Public API ────────────────────────────────────────────────────────────

    def analyze(self, text: str, rating_overall: int = 3) -> Dict:
        """
        Run sentiment inference on a single text.

        Args:
            text:           Raw feedback string.
            rating_overall: Star rating 1-5 (used only in SST-2 fallback to
                            nudge 3-star reviews toward neutral).

        Returns:
            {
              label:         "positive" | "neutral" | "negative"
              score:         float  (-1.0 to 1.0, positive = positive sentiment)
              confidence:    float  (0.0 to 1.0)
              probabilities: { negative, neutral, positive }
              model:         "distilbert-finetuned" | "distilbert-sst2-fallback"
            }
        """
        if self._pipeline is None:
            return self._keyword_fallback(text)

        try:
            raw = self._pipeline(text)[0]   # list of {label, score} dicts

            if self.is_finetuned:
                # Fine-tuned model returns our 3 labels directly
                probs = {r["label"]: r["score"] for r in raw}
                for lbl in ("negative", "neutral", "positive"):
                    probs.setdefault(lbl, 0.0)

                # Normalise so probs always sum to 1.0
                total = sum(probs.values()) or 1.0
                probs = {k: v / total for k, v in probs.items()}

                label      = max(probs, key=probs.get)
                confidence = probs[label]

            else:
                # ── SST-2 fallback — only POSITIVE / NEGATIVE heads ──────────
                probs_raw = {r["label"].lower(): r["score"] for r in raw}
                pos = probs_raw.get("positive", 0.5)
                neg = probs_raw.get("negative", 0.5)

                # Use rating to widen / narrow the neutral band:
                #   rating 3   → wide neutral zone  (0.35 – 0.65)
                #   rating 1-2 → bias toward negative (threshold shifts up)
                #   rating 4-5 → bias toward positive (threshold shifts down)
                if rating_overall == 3:
                    neutral_low, neutral_high = 0.35, 0.65
                elif rating_overall <= 2:
                    neutral_low, neutral_high = 0.50, 0.75
                else:                    # 4 or 5
                    neutral_low, neutral_high = 0.25, 0.50

                if neutral_low <= pos <= neutral_high:
                    label = "neutral"
                    # Build a proper 3-class distribution that sums to 1.0
                    neutral_mass = min(pos, neg)          # overlap zone
                    remaining    = 1.0 - neutral_mass
                    probs = {
                        "neutral":  round(neutral_mass, 4),
                        "positive": round(pos * remaining, 4),
                        "negative": round(neg * remaining, 4),
                    }
                elif pos > neutral_high:
                    label = "positive"
                    probs = {
                        "positive": round(pos, 4),
                        "neutral":  round((1.0 - pos) * 0.7, 4),
                        "negative": round((1.0 - pos) * 0.3, 4),
                    }
                else:
                    label = "negative"
                    probs = {
                        "negative": round(neg, 4),
                        "neutral":  round((1.0 - neg) * 0.7, 4),
                        "positive": round((1.0 - neg) * 0.3, 4),
                    }

                # Final normalisation guard
                total = sum(probs.values()) or 1.0
                probs = {k: round(v / total, 4) for k, v in probs.items()}
                confidence = probs[label]

            # Scalar score: positive=+1 … negative=-1
            score = probs.get("positive", 0.0) - probs.get("negative", 0.0)

            return {
                "label":      label,
                "score":      round(float(score), 4),
                "confidence": round(float(confidence), 4),
                "probabilities": {
                    "negative": round(float(probs.get("negative", 0.0)), 4),
                    "neutral":  round(float(probs.get("neutral",  0.0)), 4),
                    "positive": round(float(probs.get("positive", 0.0)), 4),
                },
                "model": "distilbert-finetuned" if self.is_finetuned else "distilbert-sst2-fallback",
            }

        except Exception as e:
            logger.error(f"Sentiment inference error: {e}")
            return self._keyword_fallback(text)

    def analyze_batch(
        self,
        texts: List[str],
        ratings: Optional[List[int]] = None,
    ) -> List[Dict]:
        """
        Analyze a list of texts.

        Args:
            texts:   List of raw feedback strings.
            ratings: Optional per-text star ratings 1-5.  Defaults to 3 for
                     each text if not provided or shorter than texts.

        Returns:
            List of result dicts in the same order as texts.
        """
        if ratings is None:
            ratings = [3] * len(texts)
        # Pad ratings if caller passed fewer than len(texts)
        if len(ratings) < len(texts):
            ratings = list(ratings) + [3] * (len(texts) - len(ratings))

        return [self.analyze(t, rating_overall=r) for t, r in zip(texts, ratings)]

    # ── Fallback ──────────────────────────────────────────────────────────────

    def _keyword_fallback(self, text: str) -> Dict:
        """Rule-based fallback when the model is completely unavailable."""
        positive_words = {
            "excellent", "great", "amazing", "love", "fantastic",
            "wonderful", "helpful", "clear", "outstanding", "best",
        }
        negative_words = {
            "poor", "bad", "terrible", "hate", "awful",
            "confusing", "useless", "difficult", "worst", "disappointed",
        }
        words    = set(text.lower().split())
        pos_hits = len(words & positive_words)
        neg_hits = len(words & negative_words)

        if pos_hits > neg_hits:
            label = "positive"
            probs = {"positive": 0.65, "neutral": 0.25, "negative": 0.10}
        elif neg_hits > pos_hits:
            label = "negative"
            probs = {"positive": 0.10, "neutral": 0.25, "negative": 0.65}
        else:
            label = "neutral"
            probs = {"positive": 0.25, "neutral": 0.50, "negative": 0.25}

        score = probs["positive"] - probs["negative"]
        return {
            "label":      label,
            "score":      round(score, 4),
            "confidence": probs[label],
            "probabilities": probs,
            "model":      "keyword-fallback",
        }


# ── Singleton ─────────────────────────────────────────────────────────────────
_analyzer: Optional[SentimentAnalyzer] = None


def get_sentiment_analyzer(model_dir: str = "./models") -> SentimentAnalyzer:
    global _analyzer
    if _analyzer is None:
        _analyzer = SentimentAnalyzer(model_dir=model_dir)
    return _analyzer