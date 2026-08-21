import time
import logging
from typing import Optional, List
from .api.schemas import (
    SearchRequest,
    SearchResponse,
    BiomedicalConcept,
    PubMedArticle,
    PipelineMetrics,
    AlignmentTier,
    ScopeDecision
)
from .services.query_parser import QueryParser
from .services.pubmed import PubMedClient
from .services.medcpt_retriever import medcpt_retriever
from .services.reranker import medcpt_reranker
from .services.evidence_extractor import EvidenceExtractor
from .services.generator import EvidenceSynthesizer
from .config import settings

logger = logging.getLogger(__name__)

class MedScopePipeline:
    """
    End-to-End Biomedical GenAI Research Pipeline:
    1. Query understanding, semantic scope gate & MeSH expansion
    2. NCBI PubMed API search & Full XML retrieval
    3. Structured clinical evidence extraction
    4. MedCPT Bi-Encoder dense semantic filtering (dynamically sized)
    5. MedCPT Cross-Encoder neural reranking with explainability & alignment tiers
    6. Evidence sufficiency validation & Grounded SLM RAG synthesis
    7. Verification of PMIDs without hallucination
    """

    def __init__(self):
        self.pubmed_client = PubMedClient()

    async def execute(self, req: SearchRequest) -> SearchResponse:
        t_start = time.time()
        metrics = PipelineMetrics()

        # Step 1: Semantic Intent Scope Gate & Concept Parsing
        t0 = time.time()
        concepts: BiomedicalConcept = QueryParser.parse_query(req.query)
        metrics.query_parsing_ms = round((time.time() - t0) * 1000, 2)
        logger.info(f"Scope Gate Decision for '{req.query}': {concepts.scope_decision} (is_biomedical={concepts.is_biomedical})")

        # CRITICAL PIPELINE SAFETY INVARIANT:
        # IF scope != ScopeDecision.MEDICAL: DO NOT RETRIEVE, DO NOT RERANK, DO NOT SYNTHESIZE
        if concepts.scope_decision != ScopeDecision.MEDICAL:
            metrics.total_ms = round((time.time() - t_start) * 1000, 2)
            
            if concepts.scope_decision == ScopeDecision.UNCERTAIN:
                rejection_msg = (
                    f"❌ **Out of Scope (Ambiguous Query)**\n\n"
                    f"MedScope could not confidently determine a biomedical or health-related intent for **\"{req.query}\"**.\n\n"
                    f"MedScope is a domain-restricted research system that only handles medical, biomedical, and clinical research questions.\n\n"
                    f"**Suggested Next Steps:**\n"
                    f"- Please enter a specific clinical question (e.g. *\"Does creatine supplementation affect kidney function in healthy adults?\"*)\n"
                    f"- Ask about disease mechanisms, pharmacology, medical trials, or human health outcomes."
                )
                rejection_reason = "Query intent is ambiguous or lacks sufficient biomedical context."
            else:
                rejection_msg = (
                    f"❌ **Out of Scope**\n\n"
                    f"MedScope only handles medical, biomedical, and clinical research questions. The inquiry **\"{req.query}\"** is outside the supported health and life-sciences domain.\n\n"
                    f"**Suggested Next Steps:**\n"
                    f"- Ask a clinical or life-sciences question (e.g. *\"What are the cardiovascular effects of SGLT2 inhibitors?\"*)\n"
                    f"- Ask about therapies, symptoms, drug mechanisms, clinical trials, or human biology."
                )
                rejection_reason = "Query is outside biomedical research domain."

            return SearchResponse(
                query=req.query,
                concepts=concepts,
                summary_markdown=rejection_msg,
                articles=[],
                citations=[],
                metrics=metrics,
                is_biomedical_scope=False,
                scope_decision=concepts.scope_decision,
                scope_rejection_reason=rejection_reason,
                evidence_sufficiency="INSUFFICIENT"
            )

        # Step 2: Dynamic Candidate Sizing & PubMed Search (Executed ONLY for ScopeDecision.MEDICAL)
        t0 = time.time()
        target_n = req.top_k_rerank  # User requested Top-N papers (e.g. 10, 20, 30, 50)
        pubmed_fetch_count = min(max(target_n * 2, req.max_results), 100)

        search_query = concepts.expanded_boolean_query
        if req.min_year:
            search_query += f' AND ("{req.min_year}"[Date - Publication] : "3000"[Date - Publication])'

        pmids = await self.pubmed_client.search_pmids(search_query, max_results=pubmed_fetch_count)
        raw_articles = await self.pubmed_client.fetch_articles_by_pmids(pmids)
        metrics.pubmed_fetch_ms = round((time.time() - t0) * 1000, 2)
        metrics.candidate_count = len(raw_articles)
        logger.info(f"Fetched {len(raw_articles)} candidate articles from PubMed in {metrics.pubmed_fetch_ms}ms")

        if not raw_articles:
            metrics.total_ms = round((time.time() - t_start) * 1000, 2)
            return SearchResponse(
                query=req.query,
                concepts=concepts,
                summary_markdown=f"### No PubMed Publications Found\n\nNo peer-reviewed articles matched the clinical query **\"{req.query}\"** in NCBI PubMed. Try using broader medical synonyms or adjusting date filters.",
                articles=[],
                citations=[],
                metrics=metrics,
                is_biomedical_scope=True,
                evidence_sufficiency="INSUFFICIENT"
            )

        # Step 3: Structured Clinical Evidence Extraction
        t0 = time.time()
        articles_with_evidence = EvidenceExtractor.process_all(raw_articles, query=req.query)

        # Apply study type filters if requested
        if req.study_type_filter:
            filtered = [
                a for a in articles_with_evidence
                if any(f.lower() in a.study_design.lower() for f in req.study_type_filter)
            ]
            if filtered:
                articles_with_evidence = filtered

        metrics.evidence_extraction_ms = round((time.time() - t0) * 1000, 2)

        # Step 4: MedCPT Bi-Encoder Semantic Filtering (Dynamically scaled)
        t0 = time.time()
        bi_pool_size = min(max(int(target_n * 1.4), target_n), len(articles_with_evidence))
        bi_filtered_articles = medcpt_retriever.rank_articles(
            query=req.query,
            articles=articles_with_evidence,
            top_k=bi_pool_size
        )
        metrics.medcpt_embed_ms = round((time.time() - t0) * 1000, 2)
        metrics.bi_filtered_count = len(bi_filtered_articles)

        # Step 5: MedCPT Cross-Encoder Neural Reranking (Up to user's Top-N)
        t0 = time.time()
        reranked_articles = medcpt_reranker.rerank(
            query=req.query,
            articles=bi_filtered_articles,
            top_k=target_n
        )
        metrics.medcpt_rerank_ms = round((time.time() - t0) * 1000, 2)
        metrics.reranked_count = len(reranked_articles)
        metrics.device_used = medcpt_reranker.device

        # Step 6: Evidence Sufficiency Evaluation & Grounded Synthesis
        t0 = time.time()
        
        # Evaluate sufficiency
        top_score = reranked_articles[0].cross_encoder_score if reranked_articles else 0.0
        top_logit = reranked_articles[0].raw_cross_encoder_logit if reranked_articles else -5.0
        has_direct = any(a.alignment_tier == AlignmentTier.DIRECT.value for a in reranked_articles)
        
        if top_score < 0.35 or top_logit < -1.0:
            evidence_sufficiency = "INSUFFICIENT"
        elif has_direct:
            evidence_sufficiency = "SUFFICIENT"
        else:
            evidence_sufficiency = "PARTIAL"

        if evidence_sufficiency == "INSUFFICIENT":
            logger.info("Evidence sufficiency check failed: Low cross-encoder match across candidates.")
            metrics.synthesis_ms = round((time.time() - t0) * 1000, 2)
            metrics.llm_provider_used = "evidence_sufficiency_gate"
            metrics.total_ms = round((time.time() - t_start) * 1000, 2)

            insufficient_msg = (
                f"### Insufficient Evidence Found\n\n"
                f"While PubMed returned {len(raw_articles)} candidate publications mentioning related keywords, MedCPT neural cross-encoder evaluation indicates that **none of the retrieved studies directly address or provide conclusive empirical data** for the specific inquiry **\"{req.query}\"** (top neural relevance score: {round(top_score * 100)}%).\n\n"
                f"**Clinical Rigor Safeguard:**\n"
                f"To prevent medical hallucination, MedScope does not force a speculative synthesis when peer-reviewed literature is insufficient. You can review the {len(reranked_articles)} candidate articles below in the **Reranked Literature** tab to inspect why they were scored as weak/contextual matches."
            )
            # Create citation details for candidate inspection
            citations = EvidenceSynthesizer._extract_and_verify_citations(insufficient_msg, reranked_articles)

            return SearchResponse(
                query=req.query,
                concepts=concepts,
                summary_markdown=insufficient_msg,
                articles=reranked_articles,
                citations=citations,
                metrics=metrics,
                is_biomedical_scope=True,
                evidence_sufficiency=evidence_sufficiency
            )

        # Synthesize grounded report from validated evidence
        summary_markdown, citations = await EvidenceSynthesizer.synthesize(
            query=req.query,
            concepts=concepts,
            articles=reranked_articles
        )
        metrics.synthesis_ms = round((time.time() - t0) * 1000, 2)
        metrics.llm_provider_used = settings.LLM_PROVIDER
        metrics.total_ms = round((time.time() - t_start) * 1000, 2)

        return SearchResponse(
            query=req.query,
            concepts=concepts,
            summary_markdown=summary_markdown,
            articles=reranked_articles,
            citations=citations,
            metrics=metrics,
            is_biomedical_scope=True,
            evidence_sufficiency=evidence_sufficiency
        )

# Pipeline Singleton
pipeline = MedScopePipeline()
