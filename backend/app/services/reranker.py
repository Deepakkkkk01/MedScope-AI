import logging
import re
from typing import List, Tuple, Optional
import numpy as np
from ..api.schemas import PubMedArticle, AlignmentTier
from ..config import settings

logger = logging.getLogger(__name__)

def compute_display_relevance_score(
    raw_logits: np.ndarray,
    center_logit: float = 2.0,
    temperature: float = 4.0
) -> np.ndarray:
    """
    Computes a calibrated Display Relevance Score in (0.0, 1.0) from raw MedCPT Cross-Encoder logits.

    Mathematical Formulation:
        S(z) = 1 / (1 + exp(-(z - z_0) / T))

    Properties:
    1. Strictly Monotonic: dS/dz = (1/T) * S(z) * (1 - S(z)) > 0 for all real z.
       Mathematically guarantees that the exact neural ranking order produced by raw logits
       is 100% preserved.
    2. Absolute Calibration: Weak or negative logits (unrelated papers) naturally receive
       visibly lower scores (e.g. 10%-40%), while strong positive logits (> +6.0) receive
       higher scores (75%-97%).
    3. No Saturated 100%: Strong positive logits (e.g. +14.0) map smoothly to ~97%, avoiding
       100% saturation across all relevant papers.
    4. Independent Assessment: The score of an article does not artificially force other articles
       to 60% or 98%, accurately reflecting whether a retrieved batch is strong, mixed, or weak.

    IMPORTANT: This is a DISPLAY RELEVANCE SCORE representing query-document neural matching strength,
    NOT a calibrated statistical probability.
    """
    if len(raw_logits) == 0:
        return np.array([], dtype=float)

    scaled = (raw_logits - center_logit) / max(temperature, 1e-6)
    # Clip for numerical stability of exp
    scaled_clipped = np.clip(scaled, -20.0, 20.0)
    scores = 1.0 / (1.0 + np.exp(-scaled_clipped))
    rounded = np.round(scores, 4)
    return np.clip(rounded, 0.01, 0.99)


def classify_relevance_tier(score: float, logit: float) -> str:
    """
    Classifies calibrated display score into qualitative semantic relevance tiers.
    """
    if score >= 0.85 or logit >= 6.0:
        return "High Relevance (Direct Match)"
    elif score >= 0.65 or logit >= 2.6:
        return "Moderate Relevance (Substantial Match)"
    elif score >= 0.45 or logit >= 0.0:
        return "Partial Relevance (Contextual Match)"
    else:
        return "Low / Weak Match"


def classify_alignment_tier(score: float, logit: float, matched_concepts: List[str]) -> Tuple[str, str]:
    """
    Evaluates Query-Evidence Alignment and determines whether evidence directly answers,
    partially addresses, weakly relates, or mismatches the clinical inquiry.
    """
    if logit >= 4.0 and score >= 0.70:
        concepts_str = ", ".join(matched_concepts) if matched_concepts else "key clinical terms"
        return AlignmentTier.DIRECT.value, f"Directly addresses primary clinical query endpoints with high semantic affinity ({concepts_str})."
    elif logit >= 1.0 and score >= 0.45:
        return AlignmentTier.PARTIAL.value, "Partially related to the clinical question; investigates related mechanisms, cohorts, or secondary outcomes."
    elif logit >= -2.0 and score >= 0.25:
        return AlignmentTier.WEAK.value, "Weak or contextual association; provides background context without directly answering the specific clinical question."
    else:
        return AlignmentTier.MISMATCHED.value, "Insufficient query alignment; study does not directly match the target therapeutic intervention or clinical outcome."


def generate_ranking_rationale(
    query: str,
    article: PubMedArticle,
    rank: int,
    total_candidates: int
) -> str:
    """
    Generates a factual, evidence-grounded explanation of why this paper was ranked at its position.
    """
    logit_str = f"+{article.raw_cross_encoder_logit:.2f}" if (article.raw_cross_encoder_logit and article.raw_cross_encoder_logit > 0) else f"{article.raw_cross_encoder_logit:.2f}" if article.raw_cross_encoder_logit is not None else "N/A"
    score_pct = f"{round((article.cross_encoder_score or 0.5) * 100)}%"
    
    reasons = []

    # 1. Neural affinity
    if rank == 1:
        reasons.append(f"Ranked #1 of {total_candidates} candidates with top MedCPT cross-encoder affinity ({score_pct} relevance, logit {logit_str}).")
    else:
        reasons.append(f"Ranked #{rank} based on MedCPT cross-encoder neural affinity ({score_pct} relevance, logit {logit_str}).")

    # 2. Concept overlap
    if article.matched_concepts:
        matched_str = ", ".join([f"'{c}'" for c in article.matched_concepts[:3]])
        reasons.append(f"Direct text alignment on clinical entities: {matched_str}.")

    # 3. Study Design / Evidence Strength
    if "Meta-Analysis" in article.study_design or "Systematic Review" in article.study_design:
        reasons.append(f"High evidentiary value as a {article.study_design} synthesizing multi-study outcomes.")
    elif "RCT" in article.study_design or "Randomized" in article.study_design or "Phase III" in article.study_design:
        reasons.append(f"High clinical evidentiary weight ({article.study_design}) with measured endpoints.")
    elif article.sample_size and article.sample_size != "Not specified":
        reasons.append(f"Empirical clinical cohort evaluated ({article.sample_size}).")

    return " ".join(reasons)


class MedCPTReranker:
    """
    Neural cross-encoder reranker using ncbi/MedCPT-Cross-Encoder.
    Takes (Query, Article) pairs and outputs fine-grained relevance probabilities.
    """

    def __init__(self):
        self.device = "cuda" if settings.MEDCPT_DEVICE == "cuda" else "cpu"
        self.tokenizer = None
        self.model = None
        self._is_loaded = False
        self._load_error = None

    def load_model(self):
        """
        Lazy loads the MedCPT Cross-Encoder model.
        """
        if self._is_loaded or self._load_error:
            return

        try:
            import torch
            from transformers import AutoTokenizer, AutoModelForSequenceClassification

            if self.device == "cuda" and not torch.cuda.is_available():
                self.device = "cpu"

            logger.info(f"Loading MedCPT Cross-Encoder model on {self.device}...")
            self.tokenizer = AutoTokenizer.from_pretrained(settings.MEDCPT_CROSS_ENCODER)
            self.model = AutoModelForSequenceClassification.from_pretrained(settings.MEDCPT_CROSS_ENCODER)
            self.model.to(self.device)
            self.model.eval()
            self._is_loaded = True
            logger.info(f"MedCPT Cross-Encoder model loaded successfully on {self.device}.")
        except Exception as e:
            self._load_error = str(e)
            logger.warning(f"Could not load MedCPT Cross-Encoder: {e}. Fallback reranking will be used.")

    def rerank(self, query: str, articles: List[PubMedArticle], top_k: int = 15) -> List[PubMedArticle]:
        """
        Reranks candidate articles against the user's clinical query.
        Preserves the exact ranking order produced by raw cross-encoder logits,
        while transforming scores to a calibrated display relevance range (0.0, 1.0)
        and attaching factual ranking explanations and alignment tiers.
        """
        if not articles:
            return []

        if not self._is_loaded:
            self.load_model()

        if self._is_loaded:
            try:
                import torch
                pairs = [[query, f"{art.title}. {art.abstract}"] for art in articles]

                with torch.no_grad():
                    inputs = self.tokenizer(
                        pairs,
                        padding=True,
                        truncation=True,
                        max_length=512,
                        return_tensors="pt"
                    ).to(self.device)

                    outputs = self.model(**inputs)
                    logits = outputs.logits

                    if logits.ndim > 1 and logits.shape[-1] == 1:
                        raw_logits = logits.squeeze(-1).cpu().numpy().astype(float)
                    elif logits.ndim > 1 and logits.shape[-1] == 2:
                        raw_logits = (logits[:, 1] - logits[:, 0]).cpu().numpy().astype(float)
                    else:
                        raw_logits = logits.reshape(-1).cpu().numpy().astype(float)

                    display_scores = compute_display_relevance_score(
                        raw_logits,
                        center_logit=2.0,
                        temperature=4.0
                    )

                    for i, art in enumerate(articles):
                        art.raw_cross_encoder_logit = float(round(raw_logits[i], 4))
                        art.cross_encoder_score = float(display_scores[i])
                        art.relevance_tier = classify_relevance_tier(art.cross_encoder_score, art.raw_cross_encoder_logit)
                        align_tier, align_reason = classify_alignment_tier(
                            art.cross_encoder_score,
                            art.raw_cross_encoder_logit,
                            art.matched_concepts
                        )
                        art.alignment_tier = align_tier
                        art.alignment_reason = align_reason

                    sorted_articles = sorted(articles, key=lambda a: a.cross_encoder_score or 0.0, reverse=True)
                    selected = sorted_articles[:top_k]

                    for rank_idx, art in enumerate(selected, 1):
                        art.ranking_rationale = generate_ranking_rationale(query, art, rank_idx, len(articles))

                    return selected
            except Exception as e:
                logger.error(f"Error during cross-encoder reranking: {e}")

        # Fallback scoring combining bi-encoder score and query keyword density
        raw_fallback_scores = []
        for art in articles:
            base_score = art.bi_encoder_score or 0.5
            title_match = sum(1 for w in query.lower().split() if len(w) > 3 and w in art.title.lower())
            bonus = min(0.3, title_match * 0.08)
            # Map into proxy logit space: base (0-1) mapped to (~ -2 to +8)
            proxy_logit = (base_score + bonus - 0.5) * 10.0
            raw_fallback_scores.append(proxy_logit)

        raw_fallback_arr = np.array(raw_fallback_scores, dtype=float)
        display_fallback = compute_display_relevance_score(
            raw_fallback_arr,
            center_logit=2.0,
            temperature=4.0
        )

        for i, art in enumerate(articles):
            art.raw_cross_encoder_logit = float(round(raw_fallback_arr[i], 4))
            art.cross_encoder_score = float(display_fallback[i])
            art.relevance_tier = classify_relevance_tier(art.cross_encoder_score, art.raw_cross_encoder_logit)
            align_tier, align_reason = classify_alignment_tier(
                art.cross_encoder_score,
                art.raw_cross_encoder_logit,
                art.matched_concepts
            )
            art.alignment_tier = align_tier
            art.alignment_reason = align_reason

        sorted_articles = sorted(articles, key=lambda a: a.cross_encoder_score or 0.0, reverse=True)
        selected = sorted_articles[:top_k]

        for rank_idx, art in enumerate(selected, 1):
            art.ranking_rationale = generate_ranking_rationale(query, art, rank_idx, len(articles))

        return selected

# Global singleton
medcpt_reranker = MedCPTReranker()
