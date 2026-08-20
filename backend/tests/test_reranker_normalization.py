import unittest
import numpy as np
from backend.app.services.reranker import normalize_cross_encoder_scores, MedCPTReranker
from backend.app.api.schemas import PubMedArticle

class TestMedCPTScoreNormalization(unittest.TestCase):
    
    def test_ranking_order_preservation(self):
        """1. Verify raw-logit ranking order is strictly preserved after normalization."""
        raw_logits = np.array([14.2, 8.5, 3.1, -1.4, 11.0])
        normalized = normalize_cross_encoder_scores(raw_logits, min_bound=0.60, max_bound=0.98)
        
        # Argsort descending on raw logits vs normalized scores
        raw_order = np.argsort(-raw_logits)
        norm_order = np.argsort(-normalized)
        
        self.assertTrue(np.array_equal(raw_order, norm_order), "Normalized ranking order must match raw logits order exactly")

    def test_different_logits_produce_different_scores(self):
        """2. Verify distinct logits produce distinct, meaningful scores across the spectrum."""
        raw_logits = np.array([12.0, 9.5, 7.0, 4.5])
        normalized = normalize_cross_encoder_scores(raw_logits, min_bound=0.60, max_bound=0.98)
        
        # Check all scores are distinct
        self.assertEqual(len(set(normalized)), len(raw_logits), "Each distinct logit must yield a distinct score")
        # Highest gets 0.98, lowest gets 0.60
        self.assertAlmostEqual(normalized[0], 0.98, places=3)
        self.assertAlmostEqual(normalized[3], 0.60, places=3)
        # Intermediate are strictly monotonic
        self.assertTrue(normalized[0] > normalized[1] > normalized[2] > normalized[3])

    def test_prevents_100_percent_saturation(self):
        """3. Verify high positive logits no longer all collapse to 1.0 (100%)."""
        # Typical raw logits from MedCPT Cross-Encoder for top PubMed papers
        high_positive_logits = np.array([13.8, 12.1, 10.4, 8.9, 7.2])
        normalized = normalize_cross_encoder_scores(high_positive_logits, min_bound=0.60, max_bound=0.98)
        
        # Under old sigmoid, all of these were > 0.999 (rounding to 100%)
        # Under new normalization, they must have distinct percentage values
        percentages = [round(score * 100) for score in normalized]
        self.assertFalse(all(p == 100 for p in percentages), "Not all papers should be 100%")
        self.assertEqual(percentages[0], 98)
        self.assertEqual(percentages[-1], 60)
        self.assertTrue(percentages[0] > percentages[1] > percentages[2] > percentages[3] > percentages[4])

    def test_equal_logits_handling(self):
        """4. Verify equal-logit input is handled safely without division by zero."""
        equal_logits = np.array([8.5, 8.5, 8.5])
        normalized = normalize_cross_encoder_scores(equal_logits, min_bound=0.60, max_bound=0.98, default_score=0.85)
        
        self.assertEqual(len(normalized), 3)
        self.assertTrue(all(np.isclose(s, 0.85) for s in normalized))
        self.assertFalse(np.isnan(normalized).any(), "No NaN values allowed on equal logits")

    def test_score_bounds(self):
        """5. Verify all scores remain strictly within intended bounds [0.60, 0.98]."""
        extreme_logits = np.array([1000.0, -500.0, 0.0, 42.0])
        normalized = normalize_cross_encoder_scores(extreme_logits, min_bound=0.60, max_bound=0.98)
        
        self.assertTrue(np.all(normalized >= 0.60), "Scores must be >= min_bound")
        self.assertTrue(np.all(normalized <= 0.98), "Scores must be <= max_bound")

    def test_single_element_handling(self):
        """Edge case: Single paper candidate."""
        single_logit = np.array([10.5])
        normalized = normalize_cross_encoder_scores(single_logit, min_bound=0.60, max_bound=0.98)
        
        self.assertEqual(len(normalized), 1)
        self.assertAlmostEqual(normalized[0], 0.98)

    def test_empty_input_handling(self):
        """Edge case: Empty candidate list."""
        empty = np.array([])
        normalized = normalize_cross_encoder_scores(empty)
        self.assertEqual(len(normalized), 0)

    def test_reranker_api_compatibility(self):
        """6. Verify existing PubMedArticle schema and rerank method contract remains compatible."""
        articles = [
            PubMedArticle(pmid="101", title="Study A", abstract="High match text", bi_encoder_score=0.9),
            PubMedArticle(pmid="102", title="Study B", abstract="Medium match text", bi_encoder_score=0.7),
            PubMedArticle(pmid="103", title="Study C", abstract="Low match text", bi_encoder_score=0.4),
        ]
        
        reranker = MedCPTReranker()
        reranked = reranker.rerank(query="Cardiovascular outcome", articles=articles, top_k=3)
        
        self.assertEqual(len(reranked), 3)
        for art in reranked:
            self.assertIsInstance(art.cross_encoder_score, float)
            self.assertTrue(0.0 <= art.cross_encoder_score <= 1.0)
            
        # Verify descending order
        scores = [a.cross_encoder_score for a in reranked]
        self.assertEqual(scores, sorted(scores, reverse=True))

if __name__ == "__main__":
    unittest.main()
