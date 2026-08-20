import logging
from typing import List
import numpy as np
from ..api.schemas import PubMedArticle
from ..config import settings

logger = logging.getLogger(__name__)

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
                    
                    # Convert logits to probability scores
                    if logits.shape[-1] == 1:
                        probs = torch.sigmoid(logits.squeeze(-1)).cpu().numpy()
                    elif logits.shape[-1] == 2:
                        probs = torch.softmax(logits, dim=-1)[:, 1].cpu().numpy()
                    else:
                        probs = torch.sigmoid(logits[:, 0]).cpu().numpy()
                        
                    for i, art in enumerate(articles):
                        art.cross_encoder_score = float(round(probs[i], 4))
                        
                    sorted_articles = sorted(articles, key=lambda a: a.cross_encoder_score or 0.0, reverse=True)
                    return sorted_articles[:top_k]
            except Exception as e:
                logger.error(f"Error during cross-encoder reranking: {e}")
        
        # Fallback scoring combining bi-encoder score and query keyword density
        for art in articles:
            base_score = art.bi_encoder_score or 0.5
            title_match = sum(1 for w in query.lower().split() if w in art.title.lower())
            bonus = min(0.3, title_match * 0.08)
            art.cross_encoder_score = round(min(0.99, base_score + bonus), 3)
            
        sorted_articles = sorted(articles, key=lambda a: a.cross_encoder_score or 0.0, reverse=True)
        return sorted_articles[:top_k]

# Global singleton
medcpt_reranker = MedCPTReranker()
