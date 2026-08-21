import unittest
import numpy as np
from backend.app.api.schemas import SearchRequest, PubMedArticle, AlignmentTier, BiomedicalConcept, ScopeDecision
from backend.app.services.query_parser import QueryParser
from backend.app.services.reranker import (
    compute_display_relevance_score,
    classify_relevance_tier,
    classify_alignment_tier,
    generate_ranking_rationale,
    MedCPTReranker
)
from backend.app.services.evidence_extractor import EvidenceExtractor
from backend.app.services.generator import EvidenceSynthesizer

class TestMedScopeSevenRequirements(unittest.TestCase):

    # -------------------------------------------------------------
    # 1. QUERY-EVIDENCE ALIGNMENT
    # -------------------------------------------------------------
    def test_alignment_tier_classification(self):
        """1. Verify alignment tier classification for direct, partial, weak, and mismatched evidence."""
        # Direct: High logit, high score
        tier_direct, reason_direct = classify_alignment_tier(0.92, 7.5, ["semaglutide", "nash"])
        self.assertEqual(tier_direct, AlignmentTier.DIRECT.value)
        self.assertIn("Directly addresses", reason_direct)

        # Partial: Moderate logit & score
        tier_partial, reason_partial = classify_alignment_tier(0.60, 2.0, ["liver disease"])
        self.assertEqual(tier_partial, AlignmentTier.PARTIAL.value)
        self.assertIn("Partially related", reason_partial)

        # Weak: Low logit & score
        tier_weak, reason_weak = classify_alignment_tier(0.35, -0.5, [])
        self.assertEqual(tier_weak, AlignmentTier.WEAK.value)
        self.assertIn("Weak", reason_weak)

        # Mismatched: Negative logit
        tier_mismatch, reason_mismatch = classify_alignment_tier(0.12, -4.5, [])
        self.assertEqual(tier_mismatch, AlignmentTier.MISMATCHED.value)
        self.assertIn("Insufficient query alignment", reason_mismatch)

    # -------------------------------------------------------------
    # 2. EXPLAIN WHY PAPERS ARE RANKED
    # -------------------------------------------------------------
    def test_ranking_rationale_generation(self):
        """2. Verify factual ranking rationale generation for top results."""
        art = PubMedArticle(
            pmid="12345678",
            title="Efficacy of Semaglutide in NASH Patients with Fibrosis",
            abstract="In a Phase 3 trial, semaglutide improved fibrosis stage.",
            study_design="Phase III Clinical Trial",
            sample_size="n = 1,200",
            raw_cross_encoder_logit=8.45,
            cross_encoder_score=0.92,
            matched_concepts=["semaglutide", "nash", "fibrosis"]
        )

        rationale = generate_ranking_rationale(
            query="What is the efficacy of semaglutide in NASH?",
            article=art,
            rank=1,
            total_candidates=25
        )

        self.assertIn("Ranked #1 of 25 candidates", rationale)
        self.assertIn("+8.45", rationale)
        self.assertIn("92% relevance", rationale)
        self.assertIn("semaglutide", rationale)
        self.assertIn("Phase III Clinical Trial", rationale)

    # -------------------------------------------------------------
    # 3. CONFIGURABLE PAPER COUNT
    # -------------------------------------------------------------
    def test_configurable_paper_count_bounds(self):
        """3. Verify SearchRequest allows top_k up to 50 without hardcoded limits."""
        req20 = SearchRequest(query="Heart failure SGLT2", top_k_rerank=20, max_results=50)
        self.assertEqual(req20.top_k_rerank, 20)

        req50 = SearchRequest(query="Heart failure SGLT2", top_k_rerank=50, max_results=100)
        self.assertEqual(req50.top_k_rerank, 50)

    # -------------------------------------------------------------
    # 4. STRICT BIOMEDICAL SCOPE & OUT-OF-DOMAIN PROTECTION
    # -------------------------------------------------------------
    def test_out_of_domain_scope_rejection(self):
        """4a. Verify out-of-domain queries are rejected before retrieval."""
        out_of_domain_queries = [
            "What is the capital of France?",
            "Write Python code to solve quicksort",
            "Who won the Super Bowl in 2024?",
            "What is the population of Tokyo?",
            "Tell me a joke about programming"
        ]

        for q in out_of_domain_queries:
            is_bio, reason, cat, decision = QueryParser.validate_biomedical_scope(q)
            self.assertFalse(is_bio, f"Query '{q}' should be marked out of domain")
            self.assertIsNotNone(reason)
            self.assertIn(decision, [ScopeDecision.OUT_OF_DOMAIN, ScopeDecision.UNCERTAIN])

    def test_valid_biomedical_scope_acceptance(self):
        """4b. Verify valid clinical and biomedical inquiries are accepted."""
        biomedical_queries = [
            "What is the efficacy of Semaglutide in NASH?",
            "How do SGLT2 inhibitors reduce cardiovascular mortality in HFpEF?",
            "Clinical outcomes of pembrolizumab in non-small cell lung cancer",
            "What is the amyloid clearance rate of lecanemab in Alzheimer's disease?",
            "Does creatine supplementation increase creatinine or cause renal dysfunction?"
        ]

        for q in biomedical_queries:
            is_bio, reason, cat, decision = QueryParser.validate_biomedical_scope(q)
            self.assertTrue(is_bio, f"Clinical query '{q}' should be accepted as biomedical")
            self.assertIsNone(reason)
            self.assertEqual(decision, ScopeDecision.MEDICAL)

    # -------------------------------------------------------------
    # 5. ERROR HANDLING & RESILIENCE & ENDPOINT EXTRACTION PRECISION
    # -------------------------------------------------------------
    def test_evidence_extraction_resilience(self):
        """5a. Verify extractor handles sparse or unstructured abstracts without crashing."""
        sparse_art = PubMedArticle(
            pmid="99999999",
            title="Short note on drug X",
            abstract="Study on drug X tolerability in human volunteers.",
            pub_types=["Letter"]
        )
        processed = EvidenceExtractor.process_article(sparse_art, query="drug X tolerability")
        self.assertEqual(processed.sample_size, "Not specified")
        self.assertIsNotNone(processed.key_findings)
        self.assertIsInstance(processed.endpoints, list)

    def test_endpoint_extraction_precision_no_irrelevant_labels(self):
        """5b. Verify non-oncology papers (e.g. Creatine and Kidney function) do NOT get 'Overall Survival'."""
        creatine_art = PubMedArticle(
            pmid="11111111",
            title="Effects of creatine supplementation on renal function and serum creatinine levels in athletes",
            abstract="In this double-blind trial, 50 athletes received creatine. Serum creatinine increased slightly without changes in egfr or renal clearance. No adverse events were observed."
        )
        processed = EvidenceExtractor.process_article(creatine_art, query="Effects of creatine on kidney function")
        
        # Must not contain Overall Survival (OS)
        self.assertNotIn("Overall Survival (OS)", processed.endpoints)
        self.assertNotIn("Progression-Free Survival (PFS)", processed.endpoints)
        
        # Must contain Serum Creatinine and eGFR / Renal Function
        self.assertTrue(any("Creatinine" in ep or "Renal" in ep for ep in processed.endpoints))

    # -------------------------------------------------------------
    # 6. SEMANTIC RELEVANCE SCORES & MATHEMATICAL MONOTONICITY
    # -------------------------------------------------------------
    def test_semantic_relevance_monotonicity_and_tiers(self):
        """6. Verify strictly monotonic scores and accurate semantic tier mapping."""
        raw_logits = np.array([12.0, 7.5, 3.2, 0.5, -3.0, -7.0])
        scores = compute_display_relevance_score(raw_logits, center_logit=2.0, temperature=4.0)

        # Strictly descending
        for i in range(len(scores) - 1):
            self.assertGreater(scores[i], scores[i + 1])

        # Verify tiers
        tier_high = classify_relevance_tier(scores[0], raw_logits[0])
        self.assertEqual(tier_high, "High Relevance (Direct Match)")

        tier_weak = classify_relevance_tier(scores[-1], raw_logits[-1])
        self.assertEqual(tier_weak, "Low / Weak Match")

    # -------------------------------------------------------------
    # 7. PRECISE FINAL ANSWER & STRICT CITATIONS & CONCISE FORMAT
    # -------------------------------------------------------------
    def test_citation_verification_no_false_attribution(self):
        """7a. Verify citations are strictly linked to PMIDs genuinely referenced."""
        articles = [
            PubMedArticle(pmid="30001", title="Study One", abstract="Results of study 1", raw_cross_encoder_logit=6.0, cross_encoder_score=0.85),
            PubMedArticle(pmid="30002", title="Study Two", abstract="Results of study 2", raw_cross_encoder_logit=5.0, cross_encoder_score=0.78),
            PubMedArticle(pmid="30003", title="Study Three", abstract="Results of study 3", raw_cross_encoder_logit=1.0, cross_encoder_score=0.45)
        ]

        synthesized_text = "**Direct Answer:**\nSemaglutide reduced fibrosis significantly [PMID:30001].\n\n**Key Points:**\n• Cardiac outcomes were stable [PMID:30002]."
        citations = EvidenceSynthesizer._extract_and_verify_citations(synthesized_text, articles)

        cited_pmids = [c.pmid for c in citations]
        self.assertIn("30001", cited_pmids)
        self.assertIn("30002", cited_pmids)
        self.assertNotIn("30003", cited_pmids)

    def test_concise_executive_synthesis_format(self):
        """7b. Verify structured fallback produces concise Direct Answer and Key Points."""
        concept = BiomedicalConcept(
            raw_query="Does creatine harm kidneys?",
            expanded_boolean_query="creatine AND kidney",
            disease_conditions=["renal function"],
            interventions=["creatine"],
            outcomes=["kidney function"],
            mesh_terms=["Creatine", "Kidney"],
            is_biomedical=True
        )
        articles = [
            PubMedArticle(
                pmid="28615996",
                title="Creatine Supplementation and Kidney Function",
                abstract="Creatine supplementation did not alter kidney function or renal filtration markers in healthy participants.",
                key_findings="Creatine supplementation did not alter kidney function or renal filtration markers in healthy participants.",
                study_design="Randomized Controlled Trial (RCT)",
                sample_size="n = 100",
                alignment_tier=AlignmentTier.DIRECT.value,
                cross_encoder_score=0.91,
                raw_cross_encoder_logit=7.2,
                endpoints=["eGFR / Renal Function", "Serum Creatinine"]
            )
        ]

        summary = EvidenceSynthesizer._generate_structured_fallback(
            query="Does creatine harm kidneys?",
            concepts=concept,
            articles=articles
        )

        self.assertIn("### Executive Clinical Synthesis", summary)
        self.assertIn("**Direct Answer:**", summary)
        self.assertIn("**Key Points:**", summary)
        self.assertIn("[PMID:28615996]", summary)
        # Ensure it is short and not bloated
        self.assertLess(len(summary.splitlines()), 20)

if __name__ == "__main__":
    unittest.main()

