import unittest
import numpy as np
from backend.app.services.reranker import compute_display_relevance_score, MedCPTReranker
from backend.app.api.schemas import PubMedArticle

class TestMedCPTDisplayRelevanceScore(unittest.TestCase):

    def test_ranking_order_preservation(self):
        """1. Mathematically verify raw-logit ranking order is 100% preserved after display transformation."""
        raw_logits = np.array([15.4, 10.1, 6.2, 0.3, -4.4, -6.2])
        scores = compute_display_relevance_score(raw_logits, center_logit=2.0, temperature=4.0)

        # Argsort descending on raw logits vs display relevance scores
        raw_order = np.argsort(-raw_logits)
        score_order = np.argsort(-scores)

        self.assertTrue(np.array_equal(raw_order, score_order), "Display relevance score order must match raw logits order exactly")

    def test_different_logits_produce_different_scores(self):
        """2. Verify distinct logits produce distinct, calibrated scores across the full spectrum."""
        raw_logits = np.array([14.0, 10.0, 6.0, 2.0, -2.0, -6.0])
        scores = compute_display_relevance_score(raw_logits, center_logit=2.0, temperature=4.0)

        self.assertEqual(len(set(scores)), len(raw_logits), "Each distinct logit must yield a distinct display score")
        # Monotonicity check
        for i in range(len(scores) - 1):
            self.assertTrue(scores[i] > scores[i+1], f"Score at index {i} ({scores[i]}) must be > index {i+1} ({scores[i+1]})")

    def test_prevents_100_percent_saturation(self):
        """3. Verify strong positive logits do NOT collapse to 100%."""
        high_positive_logits = np.array([15.4, 12.1, 10.1, 8.5])
        scores = compute_display_relevance_score(high_positive_logits, center_logit=2.0, temperature=4.0)

        percentages = [round(score * 100) for score in scores]
        self.assertFalse(all(p == 100 for p in percentages), "High positive logits must not all collapse to 100%")
        self.assertTrue(all(p < 100 for p in percentages), "Display percentage should remain strictly below 100%")
        # For +15.4, expect around 96-97%
        self.assertTrue(94 <= percentages[0] <= 98)
        # Distinct spread
        self.assertTrue(percentages[0] > percentages[1] > percentages[2] > percentages[3])

    def test_weak_and_negative_logits_visibly_lower(self):
        """4. Verify weak/unrelated papers (negative logits) receive visibly lower scores, not artificially inflated."""
        weak_logits = np.array([15.0, 8.0, 1.0, -4.0, -8.0])
        scores = compute_display_relevance_score(weak_logits, center_logit=2.0, temperature=4.0)
        percentages = [round(s * 100) for s in scores]

        # High logit (+15.0): ~96%
        self.assertTrue(percentages[0] >= 90)
        # Moderate logit (+8.0): ~82%
        self.assertTrue(75 <= percentages[1] <= 88)
        # Low logit (+1.0): ~44%
        self.assertTrue(35 <= percentages[2] <= 50)
        # Weak logit (-4.0): ~18%
        self.assertTrue(10 <= percentages[3] <= 25)
        # Negative logit (-8.0): ~8%
        self.assertTrue(percentages[4] <= 15)

    def test_score_bounds_and_stability(self):
        """5. Verify all scores remain strictly within (0.0, 1.0) under extreme inputs."""
        extreme_logits = np.array([1000.0, -500.0, 0.0, 42.0])
        scores = compute_display_relevance_score(extreme_logits, center_logit=2.0, temperature=4.0)

        self.assertTrue(np.all(scores > 0.0), "Scores must be strictly > 0.0")
        self.assertTrue(np.all(scores < 1.0), "Scores must be strictly < 1.0")
        self.assertFalse(np.isnan(scores).any(), "No NaN values allowed")

    def test_empty_and_single_input(self):
        """Edge cases: Empty list and single element."""
        self.assertEqual(len(compute_display_relevance_score(np.array([]))), 0)
        single = compute_display_relevance_score(np.array([10.0]))
        self.assertEqual(len(single), 1)
        self.assertTrue(0.80 <= single[0] <= 0.95)

    def test_reranker_preserves_raw_logits(self):
        """6. Verify MedCPTReranker attaches raw_cross_encoder_logit and calibrated cross_encoder_score."""
        articles = [
            PubMedArticle(pmid="101", title="Study A", abstract="High match text", bi_encoder_score=0.9),
            PubMedArticle(pmid="102", title="Study B", abstract="Medium match text", bi_encoder_score=0.7),
            PubMedArticle(pmid="103", title="Study C", abstract="Low match text", bi_encoder_score=0.4),
        ]

        reranker = MedCPTReranker()
        reranked = reranker.rerank(query="Cardiovascular outcome", articles=articles, top_k=3)

        self.assertEqual(len(reranked), 3)
        for art in reranked:
            self.assertIsNotNone(art.raw_cross_encoder_logit)
            self.assertIsInstance(art.raw_cross_encoder_logit, float)
            self.assertIsInstance(art.cross_encoder_score, float)
            self.assertTrue(0.0 < art.cross_encoder_score < 1.0)

        scores = [a.cross_encoder_score for a in reranked]
        self.assertEqual(scores, sorted(scores, reverse=True))

if __name__ == "__main__":
    unittest.main()
