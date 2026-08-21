import unittest
from unittest.mock import AsyncMock, patch
from backend.app.api.schemas import ScopeDecision, SearchRequest, SearchResponse
from backend.app.services.semantic_scope_gate import SemanticScopeGate
from backend.app.services.query_parser import QueryParser
from backend.app.pipeline import MedScopePipeline

class TestSemanticScopeGate(unittest.IsolatedAsyncioTestCase):
    """
    Comprehensive test suite for the Robust Semantic Medical Scope Gate.
    Verifies semantic intent categorization, polysemy/acronym collision prevention,
    ambiguity gating, and the hard pre-retrieval pipeline safety invariant.
    """

    # -------------------------------------------------------------
    # 1. POSITIVE MEDICAL DOMAIN (MUST ACCEPT -> ScopeDecision.MEDICAL)
    # -------------------------------------------------------------
    def test_positive_medical_and_biomedical_queries(self):
        medical_queries = [
            "Does creatine supplementation affect kidney function in healthy adults?",
            "What are the cardiovascular effects of SGLT2 inhibitors in heart failure?",
            "What is the clinical efficacy and safety of semaglutide in obesity?",
            "Does sleep deprivation affect episodic memory consolidation?",
            "What are the adverse effects and contraindications of metformin?",
            "Is aerobic exercise effective for reducing depressive symptoms in adolescents?",
            "Role of the gut microbiome in inflammatory bowel disease pathogenesis",
            "What is the amyloid plaque clearance rate of lecanemab in Alzheimer's disease?",
            "Mechanisms of CRISPR-Cas9 off-target mutations in somatic gene therapy",
            "Does high sodium intake increase arterial stiffness in normotensive adults?",
            "Pharmacokinetics and bioavailability of oral GLP-1 receptor agonists",
            "Comparative efficacy of JAK inhibitors versus anti-TNF biologics in ulcerative colitis",
            "How does pembrolizumab improve overall survival in non-small cell lung cancer?",
            "Pathophysiological mechanisms of hepatic fibrosis in NASH patients",
            "Impact of ketogenic diet on glycemic control in type 2 diabetes mellitus"
        ]

        for q in medical_queries:
            decision, confidence, reason = SemanticScopeGate.evaluate_scope(q)
            self.assertEqual(
                decision,
                ScopeDecision.MEDICAL,
                f"Valid medical query failed gate: '{q}'. Reason: {reason}"
            )
            self.assertGreaterEqual(confidence, 0.70)

    # -------------------------------------------------------------
    # 2. NEGATIVE NON-MEDICAL DOMAIN (MUST REJECT -> ScopeDecision.OUT_OF_DOMAIN)
    # -------------------------------------------------------------
    def test_negative_unrelated_queries(self):
        unrelated_queries = [
            "What is the capital of Australia?",
            "Who directed the movie Inception?",
            "How do I fix a flat tire on my mountain bicycle?",
            "What are the best tech stocks to buy in 2026?",
            "How to bake sourdough bread at home",
            "Explain the difference between TCP and UDP networking protocols",
            "Who won the 2022 FIFA World Cup in Qatar?",
            "Best tourist attractions in Kyoto during autumn",
            "What is the time complexity of merge sort?",
            "Write a resume cover letter for a marketing manager",
            "Where can I find cheap flight tickets to London?",
            "What is the population of Tokyo?"
        ]

        for q in unrelated_queries:
            decision, confidence, reason = SemanticScopeGate.evaluate_scope(q)
            self.assertEqual(
                decision,
                ScopeDecision.OUT_OF_DOMAIN,
                f"Unrelated query improperly accepted: '{q}'. Decision: {decision}"
            )

    # -------------------------------------------------------------
    # 3. ACRONYM & POLYSEMOUS ENTITY COLLISIONS (MUST REJECT -> ScopeDecision.OUT_OF_DOMAIN)
    # -------------------------------------------------------------
    def test_acronym_and_polysemy_collision_queries(self):
        collision_queries = [
            ("How to install GTA 5 on Windows 11", "GTA collision"),
            ("What is the battery cell life of iPhone 15 Pro", "Battery cell collision"),
            ("How to split cells and merge rows in Microsoft Excel", "Spreadsheet cell collision"),
            ("Write a Python script for binary search tree algorithm", "Python/tree collision"),
            ("Drug trafficking cartels and smuggling routes in South America", "Drug crime collision"),
            ("Heart of the city walking tour in Paris downtown", "Heart idiom collision"),
            ("How to remove a Trojan virus from my laptop without antivirus", "Computer virus collision"),
            ("Why did Apple stock drop after earnings call", "Apple brand collision"),
            ("Protein folding algorithm implemented in C++ on GitHub", "Algorithm code collision"),
            ("How many prisoners are kept in a solitary confinement cell", "Prison cell collision")
        ]

        for q, desc in collision_queries:
            decision, confidence, reason = SemanticScopeGate.evaluate_scope(q)
            self.assertEqual(
                decision,
                ScopeDecision.OUT_OF_DOMAIN,
                f"Polysemy collision '{desc}' ('{q}') was not rejected. Decision: {decision}, Reason: {reason}"
            )

    # -------------------------------------------------------------
    # 4. AMBIGUOUS / INCOMPLETE QUERIES (MUST REJECT -> ScopeDecision.UNCERTAIN)
    # -------------------------------------------------------------
    def test_ambiguous_and_fragmentary_queries(self):
        ambiguous_queries = [
            "apple",
            "running",
            "table 1",
            "test query",
            "driver model",
            "matrix",
            "hello there"
        ]

        for q in ambiguous_queries:
            decision, confidence, reason = SemanticScopeGate.evaluate_scope(q)
            self.assertIn(
                decision,
                [ScopeDecision.UNCERTAIN, ScopeDecision.OUT_OF_DOMAIN],
                f"Ambiguous query '{q}' should be rejected as UNCERTAIN or OUT_OF_DOMAIN. Got: {decision}"
            )

    # -------------------------------------------------------------
    # 5. HARD PRE-RETRIEVAL PIPELINE INVARIANT & MOCK TEST
    # -------------------------------------------------------------
    async def test_pipeline_pre_retrieval_invariant_out_of_domain_never_calls_pubmed(self):
        """
        Hard safety invariant: If a query is OUT_OF_DOMAIN or UNCERTAIN,
        the pipeline must NEVER call PubMed ESearch or EFetch.
        """
        pipeline = MedScopePipeline()

        # Mock the pubmed client search and fetch methods
        with patch.object(pipeline.pubmed_client, 'search_pmids', new_callable=AsyncMock) as mock_search, \
             patch.object(pipeline.pubmed_client, 'fetch_articles_by_pmids', new_callable=AsyncMock) as mock_fetch:

            # Out of domain query
            req_ood = SearchRequest(query="What is the capital of France?", max_results=30, top_k_rerank=10)
            res_ood = await pipeline.execute(req_ood)

            # Assertions
            self.assertFalse(res_ood.is_biomedical_scope)
            self.assertEqual(res_ood.scope_decision, ScopeDecision.OUT_OF_DOMAIN)
            self.assertEqual(len(res_ood.articles), 0)
            self.assertEqual(len(res_ood.citations), 0)
            self.assertIn("Out of Scope", res_ood.summary_markdown)

            # Proving PubMed was NEVER called
            mock_search.assert_not_called()
            mock_fetch.assert_not_called()

    async def test_pipeline_pre_retrieval_invariant_uncertain_never_calls_pubmed(self):
        """
        Hard safety invariant: Ambiguous/Uncertain queries must NEVER invoke PubMed.
        """
        pipeline = MedScopePipeline()

        with patch.object(pipeline.pubmed_client, 'search_pmids', new_callable=AsyncMock) as mock_search, \
             patch.object(pipeline.pubmed_client, 'fetch_articles_by_pmids', new_callable=AsyncMock) as mock_fetch:

            req_uncertain = SearchRequest(query="test query table 1", max_results=30, top_k_rerank=10)
            res_uncertain = await pipeline.execute(req_uncertain)

            self.assertFalse(res_uncertain.is_biomedical_scope)
            self.assertIn(res_uncertain.scope_decision, [ScopeDecision.UNCERTAIN, ScopeDecision.OUT_OF_DOMAIN])
            self.assertEqual(len(res_uncertain.articles), 0)

            # Proving PubMed was NEVER called
            mock_search.assert_not_called()
            mock_fetch.assert_not_called()

if __name__ == "__main__":
    unittest.main()
