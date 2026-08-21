import re
from typing import List, Tuple, Optional
from ..api.schemas import PubMedArticle

class EvidenceExtractor:
    """
    Extracts structured clinical evidence attributes from PubMed articles:
    study design, sample size, primary endpoints, key findings, quantitative metrics,
    and evidence strength level.
    """

    @classmethod
    def process_article(cls, article: PubMedArticle, query: Optional[str] = None) -> PubMedArticle:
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

        # 5. Extract Matched Concepts if query is provided
        if query:
            article.matched_concepts = cls._extract_matched_concepts(query, article)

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
        """
        Extracts verified clinical endpoints actually present in the abstract using strict
        word-boundary regexes. Never uses substring matching on short acronyms like 'os'.
        """
        # Strict endpoint definitions with compiled regex patterns (word boundaries enforced)
        candidate_endpoints = [
            # Renal & Nephrology
            ("eGFR / Renal Function", r'\b(?:egfr|estimated glomerular filtration|glomerular filtration rate|renal function|kidney function|renal clearance)\b'),
            ("Serum Creatinine", r'\b(?:serum creatinine|plasma creatinine|creatinine clearance|creatinine levels)\b'),
            ("Proteinuria / Albuminuria", r'\b(?:proteinuria|albuminuria|uacr|urine albumin)\b'),
            ("Renal Disease Progression", r'\b(?:end-stage renal disease|esrd|kidney disease progression|renal composite outcome)\b'),

            # Metabolic & Endocrine
            ("HbA1c / Glycemic Control", r'\b(?:hba1c|glycated hemoglobin|glycemic control|fasting plasma glucose|fasting blood glucose)\b'),
            ("Body Weight / BMI Reduction", r'\b(?:body weight reduction|weight loss|bmi reduction|body mass index reduction)\b'),
            ("Insulin Sensitivity / Resistance", r'\b(?:insulin sensitivity|insulin resistance|homa-ir)\b'),
            ("Lipid Profile / Cholesterol", r'\b(?:lipid profile|ldl-c|triglycerides|hdl-c|total cholesterol)\b'),

            # Cardiovascular
            ("Cardiovascular Death / MACE", r'\b(?:cardiovascular death|cv death|mace|major adverse cardiovascular|cardiovascular mortality)\b'),
            ("Heart Failure Hospitalization", r'\b(?:hospitalization for heart failure|heart failure hospitalization|hfh)\b'),
            ("Ejection Fraction / Cardiac Function", r'\b(?:ejection fraction|lvef|left ventricular ejection fraction)\b'),
            ("Blood Pressure Reduction", r'\b(?:blood pressure reduction|systolic blood pressure|diastolic blood pressure|sbp reduction)\b'),

            # Hepatology & NASH
            ("NASH / MASH Resolution", r'\b(?:nash resolution|mash resolution|resolution of steatohepatitis|steatohepatitis resolution)\b'),
            ("Liver Fibrosis Improvement", r'\b(?:fibrosis improvement|fibrosis stage|fibrosis regression|hepatic fibrosis)\b'),
            ("Liver Enzymes (ALT/AST)", r'\b(?:alanine aminotransferase|aspartate aminotransferase|alt levels|ast levels|liver enzymes)\b'),
            ("Hepatic Steatosis / Fat Fraction", r'\b(?:hepatic steatosis|liver fat fraction|mri-pdff|hepatic fat content)\b'),

            # Oncology (Strict word boundaries - NEVER match bare substring 'os')
            ("Overall Survival (OS)", r'\b(?:overall survival|os rate|median overall survival)\b'),
            ("Progression-Free Survival (PFS)", r'\b(?:progression-free survival|pfs rate|median pfs)\b'),
            ("Objective Response Rate (ORR)", r'\b(?:objective response rate|overall response rate|tumor response rate)\b'),
            ("Complete / Partial Response", r'\b(?:complete response|partial response|disease control rate)\b'),

            # Neurology & Neurodegenerative
            ("Cognitive Function / ADAS-Cog", r'\b(?:cognitive decline|adas-cog|cdr-sb|clinical dementia rating|mini-mental|mmse)\b'),
            ("Amyloid-Beta Clearance", r'\b(?:amyloid clearance|amyloid-beta|amyloid plaque|a\u03b2 burden)\b'),

            # Gastroenterology & IBD
            ("Endoscopic Remission", r'\b(?:endoscopic remission|mucosal healing|endoscopic improvement|mayo endoscopic score)\b'),
            ("Clinical Remission (IBD)", r'\b(?:clinical remission|cdai|crohn\'s disease activity index)\b'),

            # Musculoskeletal & Physical Performance
            ("Muscle Mass / Body Composition", r'\b(?:lean body mass|muscle mass|fat-free mass|muscle cross-sectional area)\b'),
            ("Muscle Strength & Power", r'\b(?:muscle strength|1rm|one-repetition maximum|maximal strength|isometric strength|peak power)\b'),
            ("Exercise Performance", r'\b(?:exercise capacity|vo2 max|anaerobic performance|endurance performance)\b'),

            # Safety & Tolerability
            ("Adverse Events / Tolerability", r'\b(?:treatment-emergent adverse events|adverse events|safety and tolerability|discontinuation rate|gastrointestinal adverse events)\b')
        ]

        found = []
        for name, pattern in candidate_endpoints:
            if re.search(pattern, text_lower, re.IGNORECASE):
                found.append(name)
                if len(found) >= 3:
                    break

        return found if found else ["Primary Investigated Outcomes"]

    @classmethod
    def _extract_key_findings(cls, article: PubMedArticle) -> str:
        # Check if structured conclusions exist
        if article.abstract_structured:
            for key in ["CONCLUSIONS", "CONCLUSION", "RESULTS", "FINDINGS"]:
                if key in article.abstract_structured:
                    text = article.abstract_structured[key].strip()
                    # Return first 2 sentences
                    sentences = re.split(r'(?<=[.!?])\s+', text)
                    clean_res = " ".join(sentences[:2])
                    if len(clean_res) > 20:
                        return clean_res

        # Otherwise extract last 2 sentences of the abstract
        sentences = re.split(r'(?<=[.!?])\s+', article.abstract.strip())
        if len(sentences) >= 2:
            return " ".join(sentences[-2:])
        elif sentences:
            return sentences[0]
        return "Study findings documented in full abstract."

    @classmethod
    def _extract_matched_concepts(cls, query: str, article: PubMedArticle) -> List[str]:
        query_words = [w.lower() for w in re.findall(r'\b[A-Za-z0-9\-_]{3,}\b', query)
                       if w.lower() not in {"what", "the", "and", "for", "with", "does", "how", "effect", "efficacy"}]
        article_text = f"{article.title} {article.abstract}".lower()
        matched = []
        for word in query_words:
            if word in article_text and word not in matched:
                matched.append(word)
        return matched[:5]

    @classmethod
    def process_all(cls, articles: List[PubMedArticle], query: Optional[str] = None) -> List[PubMedArticle]:
        return [cls.process_article(art, query=query) for art in articles]
