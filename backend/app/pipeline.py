import time
import logging
from typing import Optional, List
from .api.schemas import (
    SearchRequest,
    SearchResponse,
    BiomedicalConcept,
    PubMedArticle,
    PipelineMetrics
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
    1. Query understanding & MeSH expansion
    2. NCBI PubMed API search & XML retrieval
    3. Structured clinical evidence extraction
    4. MedCPT Bi-Encoder dense semantic filtering
    5. MedCPT Cross-Encoder neural reranking
    6. Local SLM citation-grounded evidence synthesis
    7. Preservation and verification of PMIDs
    """

    def __init__(self):
        self.pubmed_client = PubMedClient()

    async def execute(self, req: SearchRequest) -> SearchResponse:
        t_start = time.time()
        metrics = PipelineMetrics()

        # Step 1: Query Concept & MeSH Expansion
        t0 = time.time()
        concepts: BiomedicalConcept = QueryParser.parse_query(req.query)
        metrics.query_parsing_ms = round((time.time() - t0) * 1000, 2)
        logger.info(f"Query parsed in {metrics.query_parsing_ms}ms: {concepts.expanded_boolean_query}")

        # Step 2: PubMed E-Utilities Search & Full XML Fetch
        t0 = time.time()
        search_query = concepts.expanded_boolean_query
        if req.min_year:
            search_query += f' AND ("{req.min_year}"[Date - Publication] : "3000"[Date - Publication])'

        pmids = await self.pubmed_client.search_pmids(search_query, max_results=req.max_results)
        raw_articles = await self.pubmed_client.fetch_articles_by_pmids(pmids)
        metrics.pubmed_fetch_ms = round((time.time() - t0) * 1000, 2)
        metrics.candidate_count = len(raw_articles)
        logger.info(f"Fetched {len(raw_articles)} articles from PubMed in {metrics.pubmed_fetch_ms}ms")

        if not raw_articles:
            metrics.total_ms = round((time.time() - t_start) * 1000, 2)
            return SearchResponse(
                query=req.query,
                concepts=concepts,
                summary_markdown=f"### No Literature Found\n\nNo PubMed publications matched the clinical query **\"{req.query}\"**. Try broader terms or check the spelling.",
                articles=[],
                citations=[],
                metrics=metrics
            )

        # Step 3: Structured Evidence Extraction
        t0 = time.time()
        articles_with_evidence = EvidenceExtractor.process_all(raw_articles)

        # Apply study type filters if requested
        if req.study_type_filter:
            filtered = [
                a for a in articles_with_evidence
                if any(f.lower() in a.study_design.lower() for f in req.study_type_filter)
            ]
            if filtered:
                articles_with_evidence = filtered

        metrics.evidence_extraction_ms = round((time.time() - t0) * 1000, 2)

        # Step 4: MedCPT Bi-Encoder Semantic Filtering
        t0 = time.time()
        bi_filtered_articles = medcpt_retriever.rank_articles(
            query=req.query,
            articles=articles_with_evidence,
            top_k=min(18, len(articles_with_evidence))
        )
        metrics.medcpt_embed_ms = round((time.time() - t0) * 1000, 2)
        metrics.bi_filtered_count = len(bi_filtered_articles)

        # Step 5: MedCPT Cross-Encoder Neural Reranking
        t0 = time.time()
        reranked_articles = medcpt_reranker.rerank(
            query=req.query,
            articles=bi_filtered_articles,
            top_k=req.top_k_rerank
        )
        metrics.medcpt_rerank_ms = round((time.time() - t0) * 1000, 2)
        metrics.reranked_count = len(reranked_articles)
        metrics.device_used = medcpt_reranker.device

        # Step 6: Grounded SLM Synthesis & Citation Verification
        t0 = time.time()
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
            metrics=metrics
        )

# Pipeline Singleton
pipeline = MedScopePipeline()
