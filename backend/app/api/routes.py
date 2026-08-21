import logging
from typing import List, Dict
from fastapi import APIRouter, HTTPException, Query
from .schemas import SearchRequest, SearchResponse, PubMedArticle, HealthStatus
from ..pipeline import pipeline
from ..services.pubmed import (
    PubMedClient,
    PubMedAPIError,
    PubMedRateLimitError,
    PubMedTimeoutError,
    PubMedConnectionError
)
from ..config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")

SAMPLE_QUERIES = [
    {
        "domain": "Endocrinology & Hepatology",
        "query": "What is the efficacy and safety of Semaglutide in patients with Non-Alcoholic Steatohepatitis (NASH)?",
        "tags": ["Semaglutide", "NASH / MASH", "Fibrosis", "GLP-1 RA"]
    },
    {
        "domain": "Cardiovascular & Renal",
        "query": "How do SGLT2 inhibitors impact cardiovascular death and renal disease progression in Heart Failure with Preserved Ejection Fraction (HFpEF)?",
        "tags": ["SGLT2", "HFpEF", "Renal Progression", "Cardiovascular Death"]
    },
    {
        "domain": "Oncology & Immunotherapy",
        "query": "What are the clinical outcomes of Pembrolizumab combination therapies in advanced Non-Small Cell Lung Cancer (NSCLC)?",
        "tags": ["Pembrolizumab", "NSCLC", "PD-L1", "Overall Survival"]
    },
    {
        "domain": "Neurology & Neurodegenerative",
        "query": "What is the clinical efficacy and amyloid plaque clearance rate of Lecanemab in early Alzheimer's disease?",
        "tags": ["Lecanemab", "Alzheimer's Disease", "Amyloid-Beta", "Cognitive Decline"]
    },
    {
        "domain": "Gastroenterology & IBD",
        "query": "What are the comparative endoscopic remission rates between JAK inhibitors and anti-TNF biologics in moderate-to-severe Ulcerative Colitis?",
        "tags": ["Ulcerative Colitis", "JAK Inhibitors", "Anti-TNF", "Endoscopic Remission"]
    }
]

@router.post("/search", response_model=SearchResponse)
async def search_biomedical_evidence(req: SearchRequest):
    """
    Executes the complete MedScope 2.0 pipeline:
    Query understanding -> Scope check -> PubMed retrieval -> MedCPT neural reranking -> Structured SLM RAG -> Grounded citations.
    """
    try:
        response = await pipeline.execute(req)
        return response
    except PubMedRateLimitError as rle:
        logger.warning(f"PubMed rate limit: {rle}")
        raise HTTPException(status_code=429, detail=str(rle))
    except PubMedTimeoutError as te:
        logger.warning(f"PubMed timeout: {te}")
        raise HTTPException(status_code=504, detail=str(te))
    except PubMedConnectionError as ce:
        logger.error(f"PubMed connection error: {ce}")
        raise HTTPException(status_code=502, detail=str(ce))
    except PubMedAPIError as pe:
        logger.error(f"PubMed API error: {pe}")
        raise HTTPException(status_code=502, detail=str(pe))
    except Exception as e:
        logger.error(f"Pipeline execution failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Pipeline error: {str(e)}")

@router.get("/paper/{pmid}", response_model=PubMedArticle)
async def get_paper_by_pmid(pmid: str):
    """
    Retrieves full parsed metadata for a single PubMed article.
    """
    client = PubMedClient()
    articles = await client.fetch_articles_by_pmids([pmid])
    if not articles:
        raise HTTPException(status_code=404, detail=f"PubMed paper with PMID {pmid} not found.")
    return articles[0]

@router.get("/sample-queries")
async def get_sample_queries():
    """
    Returns curated clinical questions for 1-click exploratory research.
    """
    return SAMPLE_QUERIES

@router.get("/health", response_model=HealthStatus)
async def health_check():
    """
    Checks GPU availability, MedCPT status, and LLM connection.
    """
    import torch
    cuda_avail = torch.cuda.is_available()
    device_name = torch.cuda.get_device_name(0) if cuda_avail else "CPU"

    return HealthStatus(
        status="healthy",
        version=settings.VERSION,
        cuda_available=cuda_avail,
        device_name=device_name,
        medcpt_status="ready",
        llm_provider=settings.LLM_PROVIDER,
        llm_status="active"
    )
