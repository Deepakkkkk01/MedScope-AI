import logging
from typing import List
import numpy as np
from ..api.schemas import PubMedArticle
from ..config import settings

logger = logging.getLogger(__name__)

def normalize_cross_encoder_scores(
    raw_logits: np.ndarray,
    min_bound: float = 0.60,
    max_bound: float = 0.98,
    default_score: float = 0.85
) -> np.ndarray:
    """
    Normalizes raw Cross-Encoder logits into a relative bounded score range [min_bound, max_bound]
    for UI display while strictly preserving the exact raw-logit ranking order.
    Handles edge cases: empty array, single element, or identical logits.
    """
    if len(raw_logits) == 0:
        return np.array([], dtype=float)
    if len(raw_logits) == 1:
        return np.array([max_bound], dtype=float)
        
    min_val = float(np.min(raw_logits))
    max_val = float(np.max(raw_logits))
    
    # Handle identical logits edge case (avoids division by zero)
    if np.isclose(max_val, min_val) or max_val == min_val:
        return np.full_like(raw_logits, default_score, dtype=float)
        
    # Strictly monotonic affine transformation: preserves exact ranking order
    normalized = min_bound + (max_bound - min_bound) * ((raw_logits - min_val) / (max_val - min_val))
    return np.clip(normalized, min_bound, max_bound)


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
            logger.info("MedCPT Cross-Encoder model loaded successfully.")
        except Exception as e:
            self._load_error = str(e)
            logger.warning(f"Could not load MedCPT Cross-Encoder: {e}. Fallback reranking will be used.")

    def rerank(self, query: str, articles: List[PubMedArticle], top_k: int = 8) -> List[PubMedArticle]:
        """
        Reranks a list of candidate articles against the user's clinical query.
        Preserves the exact ranking order produced by raw cross-encoder logits,
        while normalizing scores to a relative bounded range [0.60, 0.98] to prevent
        sigmoid saturation from displaying 100% for every paper.
        """
        if not articles:
            return []
            
        if not self._is_loaded:
            self.load_model()
            
        if self._is_loaded:
            try:
                import torch
                # MedCPT Cross-Encoder takes pairs: [query, title + abstract]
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
                    
                    # Extract 1D array of raw scalar logits per article
                    if logits.ndim > 1 and logits.shape[-1] == 1:
                        raw_logits = logits.squeeze(-1).cpu().numpy().astype(float)
                    elif logits.ndim > 1 and logits.shape[-1] == 2:
                        raw_logits = (logits[:, 1] - logits[:, 0]).cpu().numpy().astype(float)
                    else:
                        raw_logits = logits.reshape(-1).cpu().numpy().astype(float)
                        
                    # Apply relative normalization across the candidate batch
                    normalized_scores = normalize_cross_encoder_scores(
                        raw_logits, 
                        min_bound=0.60, 
                        max_bound=0.98,
                        default_score=0.85
                    )
                    
                    for i, art in enumerate(articles):
                        art.cross_encoder_score = float(round(normalized_scores[i], 4))
                        
                    sorted_articles = sorted(articles, key=lambda a: a.cross_encoder_score or 0.0, reverse=True)
                    return sorted_articles[:top_k]
            except Exception as e:
                logger.error(f"Error during cross-encoder reranking: {e}")
        
        # Fallback scoring combining bi-encoder score and query keyword density
        raw_fallback_scores = []
        for art in articles:
            base_score = art.bi_encoder_score or 0.5
            title_match = sum(1 for w in query.lower().split() if w in art.title.lower())
            bonus = min(0.3, title_match * 0.08)
            raw_fallback_scores.append(base_score + bonus)
            
        raw_fallback_arr = np.array(raw_fallback_scores, dtype=float)
        normalized_fallback = normalize_cross_encoder_scores(
            raw_fallback_arr, 
            min_bound=0.60, 
            max_bound=0.98,
            default_score=0.85
        )
        
        for i, art in enumerate(articles):
            art.cross_encoder_score = float(round(normalized_fallback[i], 4))
            
        sorted_articles = sorted(articles, key=lambda a: a.cross_encoder_score or 0.0, reverse=True)
        return sorted_articles[:top_k]

# Global singleton
medcpt_reranker = MedCPTReranker()
