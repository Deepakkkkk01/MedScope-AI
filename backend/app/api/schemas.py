from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any

class SearchRequest(BaseModel):
    query: str = Field(..., description="Natural language biomedical or clinical question", min_length=3)
    max_results: int = Field(default=30, ge=5, le=100, description="Max PubMed papers to fetch")
    top_k_rerank: int = Field(default=8, ge=3, le=20, description="Top papers to feed into SLM synthesis")
    study_type_filter: Optional[List[str]] = Field(default=None, description="Optional filters (e.g. RCT, Meta-Analysis, Review)")
    min_year: Optional[int] = Field(default=None, description="Minimum publication year")

class BiomedicalConcept(BaseModel):
    raw_query: str
    disease_conditions: List[str] = []
    interventions: List[str] = []
    outcomes: List[str] = []
    mesh_terms: List[str] = []
    expanded_boolean_query: str

class PubMedArticle(BaseModel):
    pmid: str
    title: str
    abstract: str
    abstract_structured: Dict[str, str] = {}
    authors: List[str] = []
    journal: str = ""
    pub_date: str = ""
    pub_year: Optional[int] = None
    doi: Optional[str] = None
    mesh_terms: List[str] = []
    pub_types: List[str] = []
    url: str = ""

    # Retrieval and Reranking metrics
    bi_encoder_score: Optional[float] = None
    raw_cross_encoder_logit: Optional[float] = Field(default=None, description="Raw uncalibrated MedCPT Cross-Encoder logit")
    cross_encoder_score: Optional[float] = Field(default=None, description="Calibrated display relevance score in [0.0, 1.0] (NOT a probability)")

    # Structured evidence extraction
    study_design: str = "Observational / Clinical Study"
    sample_size: Optional[str] = None
    endpoints: List[str] = []
    key_findings: Optional[str] = None
    evidence_strength: str = "Moderate"  # High, Moderate, Preliminary, Low

class CitationDetail(BaseModel):
    pmid: str
    title: str
    authors_short: str
    journal: str
    year: Optional[int] = None
    doi: Optional[str] = None
    url: str
    study_design: str
    evidence_snippet: str
    raw_cross_encoder_logit: Optional[float] = None
    cross_encoder_score: Optional[float] = None

class PipelineMetrics(BaseModel):
    query_parsing_ms: float = 0.0
    pubmed_fetch_ms: float = 0.0
    medcpt_embed_ms: float = 0.0
    medcpt_rerank_ms: float = 0.0
    evidence_extraction_ms: float = 0.0
    synthesis_ms: float = 0.0
    total_ms: float = 0.0
    candidate_count: int = 0
    bi_filtered_count: int = 0
    reranked_count: int = 0
    device_used: str = "cpu"
    llm_provider_used: str = "fallback"

class SearchResponse(BaseModel):
    query: str
    concepts: BiomedicalConcept
    summary_markdown: str
    articles: List[PubMedArticle]
    citations: List[CitationDetail]
    metrics: PipelineMetrics

class HealthStatus(BaseModel):
    status: str
    version: str
    cuda_available: bool
    device_name: Optional[str] = None
    medcpt_status: str
    llm_provider: str
    llm_status: str
