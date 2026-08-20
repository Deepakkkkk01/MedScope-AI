import logging
from typing import List, Tuple, Optional
import numpy as np
from ..api.schemas import PubMedArticle
from ..config import settings

logger = logging.getLogger(__name__)

class MedCPTRetriever:
    """
    Biomedical semantic retrieval service using ncbi/MedCPT-Query-Encoder and ncbi/MedCPT-Article-Encoder.
    Encodes queries and PubMed articles into dense 768-dim embeddings and ranks by cosine similarity.
    """
    
    def __init__(self):
        self.device = "cuda" if settings.MEDCPT_DEVICE == "cuda" else "cpu"
        self.query_tokenizer = None
        self.query_model = None
        self.article_tokenizer = None
        self.article_model = None
        self._is_loaded = False
        self._load_error = None

    def load_models(self):
        """
        Lazy loads the MedCPT query and article encoder models.
        """
        if self._is_loaded or self._load_error:
            return
        
        try:
            import torch
            from transformers import AutoTokenizer, AutoModel
            
            # Check CUDA availability
            if self.device == "cuda" and not torch.cuda.is_available():
                logger.warning("CUDA requested for MedCPT but not available. Falling back to CPU.")
                self.device = "cpu"
                
            logger.info(f"Loading MedCPT Bi-Encoder models on {self.device}...")
            
            # Load Query Encoder
            self.query_tokenizer = AutoTokenizer.from_pretrained(settings.MEDCPT_QUERY_ENCODER)
            self.query_model = AutoModel.from_pretrained(settings.MEDCPT_QUERY_ENCODER)
            self.query_model.to(self.device)
            self.query_model.eval()
            
            # Load Article Encoder
            self.article_tokenizer = AutoTokenizer.from_pretrained(settings.MEDCPT_ARTICLE_ENCODER)
            self.article_model = AutoModel.from_pretrained(settings.MEDCPT_ARTICLE_ENCODER)
            self.article_model.to(self.device)
            self.article_model.eval()
            
            self._is_loaded = True
            logger.info("MedCPT Bi-Encoder models loaded successfully.")
        except Exception as e:
            self._load_error = str(e)
            logger.warning(f"Could not load MedCPT Bi-Encoder: {e}. Semantic fallback will be used.")

    def encode_query(self, query: str) -> Optional[np.ndarray]:
        """
        Encodes query string into a normalized 768-dim vector.
        """
        if not self._is_loaded:
            self.load_models()
            
        if not self._is_loaded:
            return None
            
        try:
            import torch
            with torch.no_grad():
                inputs = self.query_tokenizer(
                    [query], 
                    padding=True, 
                    truncation=True, 
                    max_length=128, 
                    return_tensors="pt"
                ).to(self.device)
                
                outputs = self.query_model(**inputs)
                # Use [CLS] representation (first token)
                embed = outputs.last_hidden_state[:, 0, :].cpu().numpy()[0]
                norm = np.linalg.norm(embed)
                return embed / norm if norm > 0 else embed
        except Exception as e:
            logger.error(f"Error encoding query: {e}")
            return None

    def encode_articles(self, articles: List[PubMedArticle]) -> Optional[np.ndarray]:
        """
        Batch encodes article (Title + Abstract) into normalized 768-dim vectors.
        """
        if not self._is_loaded:
            self.load_models()
            
        if not self._is_loaded or not articles:
            return None
            
        try:
            import torch
            # Prepare title and abstract pairs according to MedCPT format
            texts = [[art.title, art.abstract] for art in articles]
            
            with torch.no_grad():
                inputs = self.article_tokenizer(
                    texts,
                    padding=True,
                    truncation=True,
                    max_length=512,
                    return_tensors="pt"
                ).to(self.device)
                
                outputs = self.article_model(**inputs)
                embeds = outputs.last_hidden_state[:, 0, :].cpu().numpy()
                
                # Normalize
                norms = np.linalg.norm(embeds, axis=1, keepdims=True)
                norms[norms == 0] = 1.0
                return embeds / norms
        except Exception as e:
            logger.error(f"Error encoding articles: {e}")
            return None

    def rank_articles(self, query: str, articles: List[PubMedArticle], top_k: int = 15) -> List[PubMedArticle]:
        """
        Computes cosine similarities between query and all articles, sorting by bi-encoder score.
        """
        if not articles:
            return []
            
        query_vec = self.encode_query(query)
        article_vecs = self.encode_articles(articles)
        
        if query_vec is not None and article_vecs is not None:
            # Cosine similarity is dot product of normalized vectors
            scores = np.dot(article_vecs, query_vec)
            for i, art in enumerate(articles):
                art.bi_encoder_score = float(round(scores[i], 4))
                
            sorted_articles = sorted(articles, key=lambda a: a.bi_encoder_score or 0.0, reverse=True)
            return sorted_articles[:top_k]
        
        # Heuristic/Lexical fallback scoring if neural model is not active
        logger.info("Using lexical-semantic fallback for bi-encoder ranking.")
        query_words = set(query.lower().split())
        for art in articles:
            art_text = f"{art.title} {art.abstract}".lower()
            match_count = sum(1 for w in query_words if w in art_text)
            art.bi_encoder_score = round(match_count / max(len(query_words), 1), 3)
            
        sorted_articles = sorted(articles, key=lambda a: a.bi_encoder_score or 0.0, reverse=True)
        return sorted_articles[:top_k]

# Global singleton
medcpt_retriever = MedCPTRetriever()
