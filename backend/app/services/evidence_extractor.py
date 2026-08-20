import re
from typing import List, Tuple
from ..api.schemas import PubMedArticle

class EvidenceExtractor:
    """
    Extracts structured clinical evidence attributes from PubMed articles:
    study design, sample size, primary endpoints, key findings, and evidence strength level.
    """

    @classmethod
    def process_article(cls, article: PubMedArticle) -> PubMedArticle:
        full_text = f"{article.title} {article.abstract}".lower()
        pub_types = [pt.lower() for pt in article.pub_types]

        # 1. Classify Study Design & Evidence Strength
        study_design, evidence_strength = cls._classify_study_design(full_text, pub_types)
        article.study_design = study_design
        article.evidence_strength = evidence_strength

        # 2. Extract Sample Size
        article.sample_size = cls._extract_sample_size(full_text, article.abstract)

        # 3. Extract Primary Endpoints
        article.endpoints = cls._extract_endpoints(full_text, article.abstract)

        # 4. Extract Key Findings Summary
        article.key_findings = cls._extract_key_findings(article)

        return article

    @classmethod
    def _classify_study_design(cls, text: str, pub_types: List[str]) -> Tuple[str, str]:
        if any("systematic review" in pt or "meta-analysis" in pt for pt in pub_types) or "systematic review" in text or "meta-analysis" in text:
            return "Systematic Review / Meta-Analysis", "High"
        
        if any("randomized controlled trial" in pt for pt in pub_types) or "randomized controlled trial" in text or "double-blind" in text or "placebo-controlled" in text or "rct" in text:
            return "Randomized Controlled Trial (RCT)", "High"
            
        if "phase 3" in text or "phase iii" in text:
            return "Phase III Clinical Trial", "High"
            
        if "phase 2" in text or "phase ii" in text or "phase 1" in text or "phase i" in text:
            return "Phase I/II Clinical Trial", "Moderate"
            
        if any("clinical trial" in pt for pt in pub_types) or "clinical trial" in text:
            return "Clinical Trial", "Moderate"
            
        if "cohort study" in text or "prospective cohort" in text or "longitudinal" in text:
            return "Prospective Cohort Study", "Moderate"
            
        if "case-control" in text or "retrospective" in text or "observational" in text:
            return "Retrospective / Observational Study", "Moderate"
            
        if "in vitro" in text or "mouse model" in text or "murine" in text or "animal model" in text or "preclinical" in text:
            return "Preclinical / In Vitro Study", "Preliminary"
            
        if any("review" in pt for pt in pub_types) or "review" in text:
            return "Narrative Review", "Moderate"
            
        return "Clinical / Observational Study", "Moderate"

    @classmethod
    def _extract_sample_size(cls, text_lower: str, raw_abstract: str) -> str:
        patterns = [
            r'\b(?:total of|enrolled|included|analyzed|randomized)\s+([0-9,]+)\s+(?:patients|participants|subjects|individuals|cases)',
            r'\bn\s*=\s*([0-9,]+)\b',
            r'\(([0-9,]+)\s+(?:patients|participants|subjects|cases)\)',
            r'\bcohort of\s+([0-9,]+)\b'
        ]
        
        for pat in patterns:
            match = re.search(pat, raw_abstract, re.IGNORECASE)
            if match:
                num_str = match.group(1).replace(",", "")
                try:
                    num = int(num_str)
                    if 5 <= num <= 2000000:  # Sensible range for human studies
                        return f"n = {num:,}"
                except ValueError:
                    pass
        return "Not specified"

    @classmethod
    def _extract_endpoints(cls, text_lower: str, raw_abstract: str) -> List[str]:
        candidate_endpoints = [
            ("Overall Survival (OS)", ["overall survival", "os"]),
            ("Progression-Free Survival (PFS)", ["progression-free survival", "pfs"]),
            ("Cardiovascular Death / MACE", ["cardiovascular death", "mace", "major adverse cardiovascular"]),
            ("All-Cause Mortality", ["all-cause mortality", "mortality rate"]),
            ("HbA1c Reduction", ["hba1c", "glycemic control"]),
            ("eGFR / Renal Slope", ["egfr", "kidney disease progression", "renal outcomes"]),
            ("Fibrosis Stage / Resolution", ["fibrosis stage", "nash resolution", "fibrosis improvement"]),
            ("Adverse Events / Tolerability", ["adverse events", "safety profile", "discontinuation", "tolerability"]),
            ("Objective Response Rate (ORR)", ["objective response rate", "orr", "tumor response"]),
            ("Hospitalization Reduction", ["hospitalization for heart failure", "hospital admission"])
        ]
        
        found = []
        for name, keywords in candidate_endpoints:
            if any(kw in text_lower for kw in keywords):
                found.append(name)
                if len(found) >= 3:
                    break
        return found if found else ["Efficacy & Safety Outcomes"]

    @classmethod
    def _extract_key_findings(cls, article: PubMedArticle) -> str:
        # Check if structured conclusions exist
        if article.abstract_structured:
            for key in ["CONCLUSIONS", "CONCLUSION", "RESULTS", "FINDINGS"]:
                if key in article.abstract_structured:
                    text = article.abstract_structured[key].strip()
                    # Return first 2 sentences
                    sentences = re.split(r'(?<=[.!?])\s+', text)
                    return " ".join(sentences[:2])

        # Otherwise extract last 2 sentences of the abstract
        sentences = re.split(r'(?<=[.!?])\s+', article.abstract.strip())
        if len(sentences) >= 2:
            return " ".join(sentences[-2:])
        elif sentences:
            return sentences[0]
        return "Key findings documented in full abstract."

    @classmethod
    def process_all(cls, articles: List[PubMedArticle]) -> List[PubMedArticle]:
        return [cls.process_article(art) for art in articles]
