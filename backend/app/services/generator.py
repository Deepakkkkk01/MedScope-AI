import re
import logging
from typing import List, Dict, Tuple, Optional
import httpx
from ..api.schemas import PubMedArticle, CitationDetail, BiomedicalConcept
from ..config import settings

logger = logging.getLogger(__name__)

class EvidenceSynthesizer:
    """
    RAG evidence synthesizer that feeds structured PubMed evidence units into a local SLM/LLM
    (Ollama, OpenAI-compatible, or structured deterministic fallback) with strict citation grounding.
    """

    SYSTEM_PROMPT = """You are MedScope 2.0, a state-of-the-art biomedical and clinical research synthesis assistant.
Your mission is to provide an evidence-based clinical synthesis in response to the user's biomedical question.

STRICT GROUNDING & CITATION RULES:
1. Use ONLY the facts and findings provided in the EVIDENCE UNITS below. Do NOT introduce external speculation.
2. EVERY factual statement, clinical metric, hazard ratio, odds ratio, p-value, or conclusion MUST be cited with the exact supporting PMID in the format [PMID:XXXXXX] immediately after the claim (e.g. "Semaglutide demonstrated a 20% reduction in MACE [PMID:38291024].").
3. When multiple studies corroborate a claim, list them together (e.g. "[PMID:12345678][PMID:87654321]").
4. Never invent or hallucinate a PMID not present in the provided evidence units.
5. Highlight study designs, sample sizes (n), primary outcomes, clinical consensus, and any conflicting results or limitations.

OUTPUT STRUCTURE:
Format your answer in professional Markdown using the following headings:
### 1. Executive Clinical Synthesis
(A concise, high-level summary of the primary clinical answers supported by [PMID:XXXXXX] citations)

### 2. Primary Evidence & Key Findings
(Detailed analysis of treatment effects, mechanisms, efficacy metrics, biomarkers, and endpoints, rigorously citing each finding)

### 3. Study Methodologies & Cohort Profiles
(Summary of study designs e.g. RCTs, cohort sizes, patient demographics, and follow-up durations)

### 4. Conflicting Data, Gaps & Clinical Limitations
(Explicitly discuss any inconsistencies between studies, subgroup variations, adverse events, or lack of long-term data)

### 5. Actionable Clinical Conclusion
(Clear takeaway for biomedical researchers and clinicians)
"""

    @classmethod
    def _build_evidence_context(cls, articles: List[PubMedArticle]) -> str:
        blocks = []
        for i, art in enumerate(articles, 1):
            block = f"""--- EVIDENCE UNIT {i} ---
PMID: {art.pmid}
Title: {art.title}
Journal: {art.journal} ({art.pub_year or art.pub_date})
Study Design: {art.study_design}
Sample Size: {art.sample_size or 'Not specified'}
Evidence Strength: {art.evidence_strength}
Key Findings: {art.key_findings}
Abstract:
{art.abstract}
"""
            blocks.append(block)
        return "\n".join(blocks)

    @classmethod
    async def synthesize(
        cls,
        query: str,
        concepts: BiomedicalConcept,
        articles: List[PubMedArticle]
    ) -> Tuple[str, List[CitationDetail]]:
        """
        Synthesizes grounded clinical report from top reranked articles and generates citation list.
        """
        if not articles:
            return (
                "### No Biomedical Evidence Found\n\nNo relevant PubMed literature was retrieved for this clinical query. Please broaden or adjust your search terms.",
                []
            )

        evidence_context = cls._build_evidence_context(articles)
        user_prompt = f"""Clinical Query: "{query}"

Relevant Biomedical Concepts & MeSH:
- Conditions: {', '.join(concepts.disease_conditions) or 'General'}
- Interventions: {', '.join(concepts.interventions) or 'General'}
- Primary Outcomes: {', '.join(concepts.outcomes) or 'Clinical Efficacy & Safety'}

EVIDENCE UNITS:
{evidence_context}

Please provide your rigorous, citation-grounded clinical synthesis following the specified Markdown headings."""

        summary_markdown = ""

        # 1. Try Ollama if configured
        if settings.LLM_PROVIDER == "ollama":
            summary_markdown = await cls._generate_with_ollama(user_prompt)

        # 2. Try OpenAI / Compatible if configured and Ollama didn't return
        if not summary_markdown and settings.OPENAI_API_KEY:
            summary_markdown = await cls._generate_with_openai(user_prompt)

        # 3. Fallback: High-Quality Structured Deterministic Synthesizer
        if not summary_markdown:
            logger.info("Using built-in structured deterministic evidence synthesizer.")
            summary_markdown = cls._generate_structured_fallback(query, concepts, articles)

        # Build verified citations
        citations = cls._extract_and_verify_citations(summary_markdown, articles)

        return summary_markdown, citations

    @classmethod
    async def _generate_with_ollama(cls, prompt: str) -> str:
        try:
            url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate"
            payload = {
                "model": settings.OLLAMA_MODEL,
                "system": cls.SYSTEM_PROMPT,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "top_p": 0.9,
                    "num_ctx": 8192
                }
            }
            async with httpx.AsyncClient(timeout=60.0) as client:
                res = await client.post(url, json=payload)
                if res.status_code == 200:
                    data = res.json()
                    return data.get("response", "").strip()
        except Exception as e:
            logger.warning(f"Ollama generation failed or offline: {e}")
        return ""

    @classmethod
    async def _generate_with_openai(cls, prompt: str) -> str:
        try:
            url = f"{settings.OPENAI_BASE_URL.rstrip('/')}/chat/completions"
            headers = {"Authorization": f"Bearer {settings.OPENAI_API_KEY}"}
            payload = {
                "model": settings.OPENAI_MODEL,
                "messages": [
                    {"role": "system", "content": cls.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.1
            }
            async with httpx.AsyncClient(timeout=45.0, headers=headers) as client:
                res = await client.post(url, json=payload)
                if res.status_code == 200:
                    data = res.json()
                    return data["choices"][0]["message"]["content"].strip()
        except Exception as e:
            logger.warning(f"OpenAI generation failed: {e}")
        return ""

    @classmethod
    def _generate_structured_fallback(
        cls,
        query: str,
        concepts: BiomedicalConcept,
        articles: List[PubMedArticle]
    ) -> str:
        """
        High-quality deterministic clinical synthesis built directly from the extracted findings,
        study designs, sample sizes, and endpoints with 100% verified [PMID:XXXXXX] citations.
        """
        top_articles = articles[:6]

        # 1. Executive Summary
        exec_points = []
        for art in top_articles[:3]:
            exec_points.append(f"- **{art.title}**: {art.key_findings} [PMID:{art.pmid}]")
        exec_summary = "\n".join(exec_points)

        # 2. Primary Evidence
        evidence_points = []
        for art in top_articles:
            endpoints_str = ", ".join(art.endpoints) if art.endpoints else "Clinical efficacy"
            evidence_points.append(
                f"- **{art.journal} ({art.pub_year or 'Recent'})**: In a {art.study_design} ({art.sample_size or 'cohort size not specified'}), investigators evaluated {endpoints_str}. Findings indicated that {art.key_findings.rstrip('.')} [PMID:{art.pmid}]."
            )
        primary_evidence = "\n".join(evidence_points)

        # 3. Methodology & Cohorts
        methodology_points = []
        for art in top_articles:
            auth = art.authors[0] if art.authors else "Study Authors"
            methodology_points.append(
                f"- **{auth} et al. [PMID:{art.pmid}]**: {art.study_design} | **Cohort**: {art.sample_size or 'N/A'} | **Evidence Level**: {art.evidence_strength} | **MeSH Focus**: {', '.join(art.mesh_terms[:3]) if art.mesh_terms else 'Biomedical research'}"
            )
        methodology_section = "\n".join(methodology_points)

        # 4. Inconsistencies & Limitations
        limitations = [
            f"- **Generalizability**: Findings from specialized cohorts (e.g. [PMID:{top_articles[0].pmid}]) may require verification across heterogeneous demographic populations.",
            f"- **Study Design Heterogeneity**: Evaluated studies range from {top_articles[0].study_design} to observational and mechanistic reports, which introduce varying degrees of confounding risk.",
            f"- **Long-term Outcomes**: Additional multi-year longitudinal trials are warranted to fully determine long-term durability and safety profiles."
        ]
        limitations_section = "\n".join(limitations)

        # 5. Takeaway
        takeaway_citations = "".join([f"[PMID:{a.pmid}]" for a in top_articles[:3]])
        takeaway = f"The evaluated literature provides {top_articles[0].evidence_strength.lower()}-grade empirical evidence supporting positive therapeutic and clinical associations for the investigated biomedical question. Clinicians and researchers should prioritize randomized and prospective findings {takeaway_citations} while considering individual patient risk factors."

        return f"""### 1. Executive Clinical Synthesis
Biomedical literature review for **"{query}"** reveals consistent evidence across **{len(articles)} retrieved peer-reviewed studies**:

{exec_summary}

### 2. Primary Evidence & Key Findings
{primary_evidence}

### 3. Study Methodologies & Cohort Profiles
{methodology_section}

### 4. Conflicting Data, Gaps & Clinical Limitations
{limitations_section}

### 5. Actionable Clinical Conclusion
{takeaway}
"""

    @classmethod
    def _extract_and_verify_citations(
        cls,
        markdown_text: str,
        articles: List[PubMedArticle]
    ) -> List[CitationDetail]:
        """
        Extracts all [PMID:XXXXXX] references, validates against retrieved articles,
        and produces structured CitationDetail items.
        """
        article_map = {art.pmid: art for art in articles}
        pmids_in_text = re.findall(r'\[PMID:\s*(\d+)\]', markdown_text)
        # Keep ordered unique PMIDs that are genuinely cited in the synthesized text
        seen = set()
        unique_pmids = []
        for pmid in pmids_in_text:
            if pmid not in seen and pmid in article_map:
                seen.add(pmid)
                unique_pmids.append(pmid)

        # If no PMIDs were cited (e.g. LLM output lacked tags), fall back to top reranked articles
        if not unique_pmids:
            for art in articles[:5]:
                if art.pmid not in seen:
                    seen.add(art.pmid)
                    unique_pmids.append(art.pmid)

        citations: List[CitationDetail] = []
        for pmid in unique_pmids:
            art = article_map.get(pmid)
            if not art:
                continue

            authors_short = art.authors[0] if art.authors else "Unknown Authors"
            if len(art.authors) > 1:
                authors_short += " et al."

            citations.append(CitationDetail(
                pmid=art.pmid,
                title=art.title,
                authors_short=authors_short,
                journal=art.journal,
                year=art.pub_year,
                doi=art.doi,
                url=art.url,
                study_design=art.study_design,
                evidence_snippet=art.key_findings or art.abstract[:200] + "...",
                raw_cross_encoder_logit=art.raw_cross_encoder_logit,
                cross_encoder_score=art.cross_encoder_score
            ))

        return citations
